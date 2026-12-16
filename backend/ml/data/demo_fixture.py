"""Create one local-only, no-result demo match from teams in existing history."""

from __future__ import annotations

import argparse
import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import async_session_factory
from app.models.equipo import Equipo
from app.models.partido import EstadoPartido, Partido
from app.models.prediccion import Predicción

logger = logging.getLogger(__name__)
HISTORIAL_MINIMO = 30
PARTIDOS_VALIDACION_MINIMOS = 3
APARICIONES_EQUIPO_MINIMAS = 5
VENTANA_DEMO = timedelta(hours=12)


@dataclass(frozen=True)
class DemoFixturePlan:
    match_id: UUID
    home: Equipo
    away: Equipo
    kickoff: datetime


def validar_historico(partidos: list[Partido]) -> list[Partido]:
    """Validate the same chronological training preconditions as the ML ensemble."""
    historicos = sorted(
        (
            match
            for match in partidos
            if match.estado == EstadoPartido.JUGADO
            and match.goles_local is not None
            and match.goles_visitante is not None
        ),
        key=lambda match: match.fecha_kickoff,
    )
    if len(historicos) < HISTORIAL_MINIMO:
        raise ValueError(
            f"Se requieren al menos {HISTORIAL_MINIMO} partidos jugados completos; "
            f"hay {len(historicos)}."
        )

    corte = max(1, int(len(historicos) * 0.8))
    entrenamiento, validacion = historicos[:corte], historicos[corte:]
    if len(validacion) < PARTIDOS_VALIDACION_MINIMOS:
        raise ValueError("El split cronológico requiere al menos 3 partidos de validación.")

    resultados = {_resultado_1x2(match) for match in entrenamiento}
    if resultados != {"local", "empate", "visitante"}:
        raise ValueError("El entrenamiento cronológico debe contener los tres resultados 1X2.")
    if len({_over_25(match) for match in entrenamiento}) < 2:
        raise ValueError("El entrenamiento requiere partidos Under y Over 2.5.")
    if len({_btts(match) for match in entrenamiento}) < 2:
        raise ValueError("El entrenamiento requiere ejemplos BTTS sí y no.")
    return entrenamiento


def seleccionar_equipos_demo(
    partidos_entrenamiento: list[Partido], equipos: list[Equipo]
) -> tuple[Equipo, Equipo]:
    """Choose a stable same-league pair represented at least five times in training."""
    ligas = {team.id: team.liga for team in equipos}
    apariciones: dict[UUID, int] = {}
    for match in partidos_entrenamiento:
        for team_id in (match.equipo_local_id, match.equipo_visitante_id):
            apariciones[team_id] = apariciones.get(team_id, 0) + 1

    elegibles = [
        team for team in equipos if apariciones.get(team.id, 0) >= APARICIONES_EQUIPO_MINIMAS
    ]
    elegibles.sort(key=lambda team: (-apariciones[team.id], team.nombre.casefold(), str(team.id)))
    for index, home in enumerate(elegibles):
        away = next(
            (team for team in elegibles[index + 1 :] if team.liga == home.liga),
            None,
        )
        if away is not None and ligas.get(home.id) == ligas.get(away.id):
            # Keep the home/away assignment deterministic, independent of database row order.
            if (home.nombre.casefold(), str(home.id)) <= (away.nombre.casefold(), str(away.id)):
                return home, away
            return away, home
    raise ValueError("No hay dos equipos de la misma liga con cinco partidos en entrenamiento.")


def planificar_fixture_demo(
    partidos: list[Partido], equipos: list[Equipo], *, ahora: datetime | None = None
) -> DemoFixturePlan:
    entrenamiento = validar_historico(partidos)
    home, away = seleccionar_equipos_demo(entrenamiento, equipos)
    kickoff = (ahora or datetime.now(UTC)).astimezone(UTC) + VENTANA_DEMO
    match_id = uuid5(
        NAMESPACE_URL,
        f"the-playbook-demo:{home.liga.value}:{home.id}:{away.id}",
    )
    return DemoFixturePlan(match_id=match_id, home=home, away=away, kickoff=kickoff)


def parsear_par(texto: str) -> tuple[str, str, float | None]:
    """`local:visitante[:horas]` -> (local, visitante, horas desde ahora o None)."""
    partes = texto.split(":")
    formato = f"Par inválido '{texto}': usa local:visitante[:horas]"
    if len(partes) not in (2, 3) or not partes[0].strip() or not partes[1].strip():
        raise ValueError(formato)
    horas: float | None = None
    if len(partes) == 3:
        try:
            horas = float(partes[2])
        except ValueError:
            raise ValueError(formato) from None
    return partes[0].strip(), partes[1].strip(), horas


def planificar_pares(
    equipos: list[Equipo],
    pares: list[tuple[str, str, float | None]],
    *,
    ahora: datetime | None = None,
) -> list[DemoFixturePlan]:
    """Plan de varios partidos de demo entre equipos que ya existen, de la misma liga.

    Sin horas explícitas, los kickoffs se escalonan: 12 h, 16 h, 20 h... desde ahora."""
    por_nombre = {team.nombre: team for team in equipos}
    base = (ahora or datetime.now(UTC)).astimezone(UTC)
    planes: list[DemoFixturePlan] = []
    for indice, (nombre_local, nombre_visita, horas) in enumerate(pares):
        for nombre in (nombre_local, nombre_visita):
            if nombre not in por_nombre:
                raise ValueError(f"Equipo '{nombre}' no existe en la base.")
        if nombre_local == nombre_visita:
            raise ValueError(f"'{nombre_local}' no puede jugar contra sí mismo.")
        home, away = por_nombre[nombre_local], por_nombre[nombre_visita]
        if home.liga != away.liga:
            raise ValueError(f"{nombre_local} y {nombre_visita} deben ser de la misma liga.")
        espera = horas if horas is not None else 12 + 4 * indice
        planes.append(
            DemoFixturePlan(
                match_id=uuid5(
                    NAMESPACE_URL,
                    f"the-playbook-demo:{home.liga.value}:{home.id}:{away.id}",
                ),
                home=home,
                away=away,
                kickoff=base + timedelta(hours=espera),
            )
        )
    return planes


async def cargar_datos_y_planificar(
    session: AsyncSession, *, ahora: datetime | None = None
) -> DemoFixturePlan:
    instante = ahora or datetime.now(UTC)
    historical_result = await session.execute(
        select(Partido)
        .where(
            Partido.estado == EstadoPartido.JUGADO,
            Partido.fecha_kickoff < instante,
            Partido.goles_local.is_not(None),
            Partido.goles_visitante.is_not(None),
        )
        .order_by(Partido.fecha_kickoff)
    )
    teams_result = await session.execute(select(Equipo).order_by(Equipo.nombre))
    return planificar_fixture_demo(
        list(historical_result.scalars()), list(teams_result.scalars()), ahora=instante
    )


async def crear_o_reutilizar_fixture(
    session: AsyncSession, plan: DemoFixturePlan, *, reprogramar: bool = False
) -> tuple[Partido, bool]:
    """Crea el partido de demo o reutiliza el existente (mismo UUID).

    Con `reprogramar=True` un fixture que ya tiene predicción vuelve a ser "próximo": se mueve su
    kickoff sin regenerar la predicción (los kickoffs de demo caducan y hay que refrescarlos)."""
    existing = await session.get(Partido, plan.match_id)
    if existing is not None:
        if existing.goles_local is not None or existing.goles_visitante is not None:
            raise ValueError("El UUID de demo existente tiene resultado; no se modificó.")
        prediction_result = await session.execute(
            select(Predicción.id).where(Predicción.partido_id == existing.id)
        )
        if prediction_result.scalar_one_or_none() is not None:
            if reprogramar:
                existing.fecha_kickoff = plan.kickoff
                existing.estado = EstadoPartido.PROGRAMADO
            return existing, False
        existing.fecha_kickoff = plan.kickoff
        existing.estado = EstadoPartido.PROGRAMADO
        return existing, False

    fixture = Partido(
        id=plan.match_id,
        liga=plan.home.liga,
        equipo_local_id=plan.home.id,
        equipo_visitante_id=plan.away.id,
        fecha_kickoff=plan.kickoff,
        estado=EstadoPartido.PROGRAMADO,
        goles_local=None,
        goles_visitante=None,
    )
    session.add(fixture)
    await session.flush()
    return fixture, True


def validar_base_local(database_url: str) -> None:
    host = make_url(database_url).host
    if host not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("Este comando solo escribe en una base local (localhost/127.0.0.1/::1).")


async def ejecutar_pares(*, aplicar: bool, pares: list[tuple[str, str, float | None]]) -> None:
    """Crea (o reprograma) varios partidos de demo entre equipos existentes."""
    settings = get_settings()
    validar_base_local(settings.database_url)
    async with async_session_factory() as session, session.begin():
        equipos = list((await session.execute(select(Equipo))).scalars())
        planes = planificar_pares(equipos, pares)
        for plan in planes:
            if not aplicar:
                logger.info(
                    "Preflight OK: %s vs %s, kickoff %s. Repite con --apply para guardar.",
                    plan.home.nombre,
                    plan.away.nombre,
                    plan.kickoff.isoformat(),
                )
                continue
            fixture, creado = await crear_o_reutilizar_fixture(session, plan, reprogramar=True)
            logger.info(
                "%s fixture demo %s vs %s, kickoff %s, id %s",
                "Creado" if creado else "Reprogramado",
                plan.home.nombre,
                plan.away.nombre,
                fixture.fecha_kickoff.isoformat(),
                fixture.id,
            )


async def ejecutar(*, aplicar: bool) -> None:
    settings = get_settings()
    validar_base_local(settings.database_url)
    async with async_session_factory() as session:
        if not aplicar:
            plan = await cargar_datos_y_planificar(session)
            await session.rollback()
            logger.info(
                "Preflight OK: %s vs %s (%s), kickoff %s, id %s. Repite con --apply para guardar.",
                plan.home.nombre,
                plan.away.nombre,
                plan.home.liga.value,
                plan.kickoff.isoformat(),
                plan.match_id,
            )
            return
        async with session.begin():
            plan = await cargar_datos_y_planificar(session)
            fixture, created = await crear_o_reutilizar_fixture(session, plan)
        logger.info(
            "%s fixture demo %s vs %s, kickoff %s, id %s",
            "Creado" if created else "Reutilizado",
            plan.home.nombre,
            plan.away.nombre,
            fixture.fecha_kickoff.isoformat(),
            fixture.id,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply", action="store_true", help="Persist the local demo fixture after preflight."
    )
    parser.add_argument(
        "--partido",
        action="append",
        default=[],
        metavar="LOCAL:VISITANTE[:HORAS]",
        help="Partido de demo entre dos equipos existentes de la misma liga (repetible). "
        "Sin esta opción se elige un par automáticamente.",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        if args.partido:
            pares = [parsear_par(texto) for texto in args.partido]
            asyncio.run(ejecutar_pares(aplicar=args.apply, pares=pares))
        else:
            asyncio.run(ejecutar(aplicar=args.apply))
    except ValueError as exc:
        parser.error(str(exc))


def _resultado_1x2(match: Partido) -> str:
    if match.goles_local > match.goles_visitante:
        return "local"
    if match.goles_local == match.goles_visitante:
        return "empate"
    return "visitante"


def _over_25(match: Partido) -> bool:
    return match.goles_local + match.goles_visitante > 2.5


def _btts(match: Partido) -> bool:
    return match.goles_local > 0 and match.goles_visitante > 0


if __name__ == "__main__":
    main()

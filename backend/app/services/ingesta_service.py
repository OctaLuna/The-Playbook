"""Ingesta de resultados y calendario reales de la temporada en curso (006).

Une dos fuentes por la clave `(liga, local, visitante)` dentro de la temporada:

- resultados (Football-Data): marcador y hora reales -> el partido pasa a `jugado`;
- calendario (openfootball): partidos futuros con fecha y hora -> `programado`.

Reglas (ver `specs/006-datos-reales-vigentes/data-model.md`): un partido jugado es
inmutable; repetir una carga no cambia nada; cada liga corre en su propia transacción y,
si su fuente falla o le faltan alias, no se escribe nada de esa liga.
Nunca lee cuotas (Art. V).
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import delete, select

from app.models.evaluacion_prediccion import EvaluaciónPredicción
from app.models.explicacion import Explicacion
from app.models.partido import EstadoPartido, Liga, Partido
from app.models.prediccion import Predicción
from ml.data.alias import resolver_alias
from ml.data.calendario import RegistroCalendario, parsear_calendario
from ml.data.cargar import AliasFaltantesError
from ml.data.loader import FilaPartidoInvalidaError, RegistroPartido, parsear_fila
from ml.data.persist import buscar_o_crear_equipo

if TYPE_CHECKING:
    from collections.abc import Callable

    from sqlalchemy.ext.asyncio import AsyncSession

_URL_RESULTADOS = "https://www.football-data.co.uk/mmz4281/{corta}/{codigo}.csv"
_URL_CALENDARIO = (
    "https://raw.githubusercontent.com/openfootball/{repo}/master/{temporada}/{archivo}"
)
_CODIGO_RESULTADOS = {
    Liga.PREMIER_LEAGUE: "E0",
    Liga.LALIGA: "SP1",
    Liga.SERIE_A: "I1",
    Liga.BUNDESLIGA: "D1",
    Liga.LIGUE_1: "F1",
}
# Ligue 1 no tiene fuente de calendario libre (RF-010).
_CALENDARIO = {
    Liga.PREMIER_LEAGUE: ("england", "1-premierleague.txt"),
    Liga.LALIGA: ("espana", "1-liga.txt"),
    Liga.SERIE_A: ("italy", "1-seriea.txt"),
    Liga.BUNDESLIGA: ("deutschland", "1-bundesliga.txt"),
}
_COLUMNAS_REQUERIDAS = {"Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"}


class FuenteInvalidaError(ValueError):
    """La fuente respondió, pero no con la forma esperada."""


@dataclass
class ResumenLiga:
    creados: int = 0
    actualizados: int = 0
    sin_cambios: int = 0
    predicciones_invalidadas: int = 0


def _anio_inicio(temporada: str) -> int:
    return int(temporada.split("-")[0])


def url_resultados(liga: Liga, temporada: str) -> str:
    corta = f"{temporada[2:4]}{temporada[-2:]}"
    return _URL_RESULTADOS.format(corta=corta, codigo=_CODIGO_RESULTADOS[liga])


def url_calendario(liga: Liga, temporada: str) -> str | None:
    if liga not in _CALENDARIO:
        return None
    repo, archivo = _CALENDARIO[liga]
    return _URL_CALENDARIO.format(repo=repo, temporada=temporada, archivo=archivo)


def _limites_temporada(temporada: str) -> tuple[datetime, datetime]:
    anio = _anio_inicio(temporada)
    return datetime(anio, 7, 1, tzinfo=UTC), datetime(anio + 1, 7, 1, tzinfo=UTC)


def _parsear_resultados(texto: str, liga: Liga) -> list[RegistroPartido]:
    lector = csv.DictReader(io.StringIO(texto.lstrip("﻿")))
    if not lector.fieldnames or not set(lector.fieldnames) >= _COLUMNAS_REQUERIDAS:
        raise FuenteInvalidaError("los resultados no traen las columnas esperadas")
    registros = []
    for fila in lector:
        try:
            registros.append(parsear_fila(fila, liga))
        except FilaPartidoInvalidaError:
            continue  # partido pospuesto o incompleto: aún no tiene marcador
    if not registros:
        raise FuenteInvalidaError("los resultados no traen ningún partido jugado")
    return registros


def _parsear_calendario_validado(
    texto: str, liga: Liga, temporada: str
) -> list[RegistroCalendario]:
    registros = parsear_calendario(texto, liga, _anio_inicio(temporada))
    if not registros:
        raise FuenteInvalidaError("el calendario no trae ningún partido")
    return registros


def _verificar_alias(
    liga: Liga,
    resultados: list[RegistroPartido],
    calendario: list[RegistroCalendario],
    tabla_alias: dict[tuple[str, str], str],
) -> None:
    nombres = {r.equipo_local_raw for r in (*resultados, *calendario)} | {
        r.equipo_visitante_raw for r in (*resultados, *calendario)
    }
    faltantes = sorted(n for n in nombres if (n, liga.value) not in tabla_alias)
    if faltantes:
        raise AliasFaltantesError(faltantes, liga.value)


async def _buscar_existente(
    session: AsyncSession, liga: Liga, local_id, visitante_id, temporada: str
) -> Partido | None:
    desde, hasta = _limites_temporada(temporada)
    resultado = await session.execute(
        select(Partido).where(
            Partido.liga == liga,
            Partido.equipo_local_id == local_id,
            Partido.equipo_visitante_id == visitante_id,
            Partido.fecha_kickoff >= desde,
            Partido.fecha_kickoff < hasta,
        )
    )
    return resultado.scalars().first()


async def aplicar_liga(
    session: AsyncSession,
    liga: Liga,
    temporada: str,
    resultados: list[RegistroPartido],
    calendario: list[RegistroCalendario],
    tabla_alias: dict[tuple[str, str], str],
) -> ResumenLiga:
    """Escribe calendario y resultados de una liga en `session` (sin comitear)."""
    _verificar_alias(liga, resultados, calendario, tabla_alias)
    resumen = ResumenLiga()

    async def equipos(local_raw: str, visitante_raw: str):
        local = await buscar_o_crear_equipo(
            session, resolver_alias(local_raw, liga.value, tabla_alias), liga
        )
        visitante = await buscar_o_crear_equipo(
            session, resolver_alias(visitante_raw, liga.value, tabla_alias), liga
        )
        return local, visitante

    # 1) Calendario: solo programa partidos; el marcador lo manda la fuente de resultados.
    for registro in calendario:
        if registro.goles_local is not None:
            continue
        local, visitante = await equipos(registro.equipo_local_raw, registro.equipo_visitante_raw)
        existente = await _buscar_existente(session, liga, local.id, visitante.id, temporada)
        if existente is None:
            session.add(
                Partido(
                    liga=liga,
                    equipo_local_id=local.id,
                    equipo_visitante_id=visitante.id,
                    fecha_kickoff=registro.fecha_kickoff,
                    estado=EstadoPartido.PROGRAMADO,
                )
            )
            await session.flush()
            resumen.creados += 1
        elif existente.estado == EstadoPartido.PROGRAMADO and _cambia_la_fecha(existente, registro):
            existente.fecha_kickoff = registro.fecha_kickoff
            resumen.actualizados += 1
        elif existente.estado == EstadoPartido.PROGRAMADO:
            resumen.sin_cambios += 1
        # Un jugado ya existente lo contabiliza el paso de resultados.

    # 2) Resultados: crean el jugado o convierten el programado; un jugado no se toca.
    for registro in resultados:
        local, visitante = await equipos(registro.equipo_local_raw, registro.equipo_visitante_raw)
        existente = await _buscar_existente(session, liga, local.id, visitante.id, temporada)
        if existente is None:
            session.add(
                Partido(
                    liga=liga,
                    equipo_local_id=local.id,
                    equipo_visitante_id=visitante.id,
                    fecha_kickoff=registro.fecha_kickoff,
                    estado=EstadoPartido.JUGADO,
                    goles_local=registro.goles_local,
                    goles_visitante=registro.goles_visitante,
                )
            )
            await session.flush()
            resumen.creados += 1
        elif existente.estado == EstadoPartido.JUGADO:
            resumen.sin_cambios += 1
        else:
            existente.estado = EstadoPartido.JUGADO
            existente.goles_local = registro.goles_local
            existente.goles_visitante = registro.goles_visitante
            existente.fecha_kickoff = registro.fecha_kickoff
            resumen.actualizados += 1
    resumen.predicciones_invalidadas = await _invalidar_predicciones_posteriores(
        session, liga, temporada
    )
    await session.flush()
    return resumen


async def _invalidar_predicciones_posteriores(
    session: AsyncSession, liga: Liga, temporada: str
) -> int:
    """Art. IV: una predicción en vivo generada después del kickoff real no puede contar.

    Pasa cuando un partido programado (p. ej. de demostración) se enlaza con el encuentro real
    ya jugado: conserva una predicción hecha cuando el resultado ya se conocía. Se borra junto
    con su explicación y su evaluación; las `backtest-*` están identificadas como
    reconstrucciones y se conservan.
    """
    desde, hasta = _limites_temporada(temporada)
    resultado = await session.execute(
        select(Predicción.id)
        .join(Partido, Partido.id == Predicción.partido_id)
        .where(
            Partido.liga == liga,
            Partido.estado == EstadoPartido.JUGADO,
            Partido.fecha_kickoff >= desde,
            Partido.fecha_kickoff < hasta,
            Predicción.generado_en > Partido.fecha_kickoff,
            ~Predicción.version_modelo.like("backtest-%"),
        )
    )
    ids = list(resultado.scalars())
    if ids:
        await session.execute(
            delete(EvaluaciónPredicción).where(EvaluaciónPredicción.prediccion_id.in_(ids))
        )
        await session.execute(delete(Explicacion).where(Explicacion.prediccion_id.in_(ids)))
        await session.execute(delete(Predicción).where(Predicción.id.in_(ids)))
    return len(ids)


def _cambia_la_fecha(existente: Partido, registro: RegistroCalendario) -> bool:
    """Una hora convencional no pisa una hora real del mismo día (RF-006)."""
    if existente.fecha_kickoff == registro.fecha_kickoff:
        return False
    if registro.hora_convencional:
        return existente.fecha_kickoff.date() != registro.fecha_kickoff.date()
    return True


async def ingerir_temporada(
    session_factory: Callable,
    temporada: str,
    descargar: Callable[[str], str],
    tabla_alias: dict[tuple[str, str], str],
    ligas: list[Liga] | None = None,
    *,
    solo_verificar: bool = False,
) -> dict[str, dict]:
    """Ingiere cada liga en su propia transacción y devuelve un reporte por liga.

    `descargar(url)` devuelve el texto o lanza la excepción de red; `session_factory()` es
    un gestor de contexto asíncrono que entrega una sesión. Si la fuente falla o faltan
    alias, no se abre ninguna sesión para esa liga.
    """
    reporte: dict[str, dict] = {}
    for liga in ligas or list(Liga):
        try:
            resultados = _parsear_resultados(descargar(url_resultados(liga, temporada)), liga)
            url_cal = url_calendario(liga, temporada)
            calendario = (
                _parsear_calendario_validado(descargar(url_cal), liga, temporada) if url_cal else []
            )
            _verificar_alias(liga, resultados, calendario, tabla_alias)
        except AliasFaltantesError as error:
            reporte[liga.value] = {
                "error": str(error),
                "alias_faltantes": error.nombres_faltantes,
            }
            continue
        except Exception as error:
            reporte[liga.value] = {"error": f"{type(error).__name__}: {error}"}
            continue

        if solo_verificar:
            reporte[liga.value] = {"verificada": True}
            continue
        async with session_factory() as session:
            resumen = await aplicar_liga(
                session, liga, temporada, resultados, calendario, tabla_alias
            )
            await session.commit()
        reporte[liga.value] = {
            "creados": resumen.creados,
            "actualizados": resumen.actualizados,
            "sin_cambios": resumen.sin_cambios,
            "predicciones_invalidadas": resumen.predicciones_invalidadas,
        }
    return reporte

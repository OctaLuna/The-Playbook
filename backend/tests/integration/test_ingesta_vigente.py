"""Reglas de unión de la ingesta sobre Postgres real (006, RF-003/004/007/012)."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.equipo import Equipo
from app.models.partido import EstadoPartido, Liga, Partido
from ml.data.calendario import RegistroCalendario
from ml.data.loader import RegistroPartido

pytestmark = pytest.mark.integration

_RAIZ = Path(__file__).parents[2]
_FIXTURES = _RAIZ / "tests" / "fixtures" / "ingesta"
_ALIAS_CSV = _RAIZ / "ml" / "data" / "equipo_alias.csv"
_LIGA = Liga.PREMIER_LEAGUE
_ALIAS = {
    ("Alpha FC", "premier_league"): "Alpha",
    ("Beta FC", "premier_league"): "Beta",
}
_TEMPORADA = "2026-27"
_SABADO = datetime(2026, 12, 19, 15, 0, tzinfo=UTC)


def _programado(kickoff: datetime = _SABADO, *, convencional: bool = False) -> RegistroCalendario:
    return RegistroCalendario(
        fecha_kickoff=kickoff,
        equipo_local_raw="Alpha FC",
        equipo_visitante_raw="Beta FC",
        goles_local=None,
        goles_visitante=None,
        hora_convencional=convencional,
    )


def _jugado(goles: tuple[int, int], kickoff: datetime = _SABADO) -> RegistroPartido:
    return RegistroPartido(
        fecha_kickoff=kickoff,
        equipo_local_raw="Alpha FC",
        equipo_visitante_raw="Beta FC",
        goles_local=goles[0],
        goles_visitante=goles[1],
    )


async def _aplicar(session: AsyncSession, resultados=(), calendario=()):
    from app.services.ingesta_service import aplicar_liga

    return await aplicar_liga(
        session, _LIGA, _TEMPORADA, list(resultados), list(calendario), _ALIAS
    )


async def _contar(session: AsyncSession) -> int:
    return await session.scalar(select(func.count()).select_from(Partido)) or 0


async def test_partido_programado_pasa_a_jugado_sin_duplicarse(db_session: AsyncSession) -> None:
    await _aplicar(db_session, calendario=[_programado()])
    antes = await _contar(db_session)

    resumen = await _aplicar(db_session, resultados=[_jugado((2, 1))])

    partido = (await db_session.execute(select(Partido))).scalar_one()
    assert await _contar(db_session) == antes == 1
    assert (partido.estado, partido.goles_local, partido.goles_visitante) == (
        EstadoPartido.JUGADO,
        2,
        1,
    )
    assert resumen.actualizados == 1
    assert resumen.creados == 0


async def test_repetir_la_carga_no_cambia_los_conteos(db_session: AsyncSession) -> None:
    primera = await _aplicar(db_session, [_jugado((2, 1))], [_programado()])
    segunda = await _aplicar(db_session, [_jugado((2, 1))], [_programado()])

    assert primera.creados == 1
    assert (segunda.creados, segunda.actualizados) == (0, 0)
    assert segunda.sin_cambios == 1
    assert await _contar(db_session) == 1
    assert await db_session.scalar(select(func.count()).select_from(Equipo)) == 2


async def test_partido_jugado_no_se_modifica_con_una_carga_posterior(
    db_session: AsyncSession,
) -> None:
    await _aplicar(db_session, resultados=[_jugado((2, 1))])

    otra_fecha = datetime(2026, 12, 20, 15, 0, tzinfo=UTC)
    resumen = await _aplicar(db_session, resultados=[_jugado((0, 0), otra_fecha)])

    partido = (await db_session.execute(select(Partido))).scalar_one()
    assert (partido.goles_local, partido.goles_visitante) == (2, 1)
    assert partido.fecha_kickoff == _SABADO
    assert resumen.sin_cambios == 1
    assert await _contar(db_session) == 1


async def test_cambio_de_fecha_de_un_programado_actualiza_el_mismo_partido(
    db_session: AsyncSession,
) -> None:
    await _aplicar(db_session, calendario=[_programado()])
    nueva = datetime(2026, 12, 21, 20, 0, tzinfo=UTC)

    resumen = await _aplicar(db_session, calendario=[_programado(nueva)])

    partido = (await db_session.execute(select(Partido))).scalar_one()
    assert partido.fecha_kickoff == nueva
    assert resumen.actualizados == 1
    assert await _contar(db_session) == 1


async def test_hora_convencional_no_pisa_una_hora_real_del_mismo_dia(
    db_session: AsyncSession,
) -> None:
    await _aplicar(db_session, calendario=[_programado(_SABADO)])

    mismo_dia_convencional = datetime(2026, 12, 19, 14, 0, tzinfo=UTC)
    await _aplicar(db_session, calendario=[_programado(mismo_dia_convencional, convencional=True)])

    partido = (await db_session.execute(select(Partido))).scalar_one()
    assert partido.fecha_kickoff == _SABADO


async def test_un_partido_de_demostracion_programado_se_reconoce_y_no_se_duplica(
    db_session: AsyncSession,
) -> None:
    local = Equipo(nombre="Alpha", liga=_LIGA)
    visitante = Equipo(nombre="Beta", liga=_LIGA)
    db_session.add_all([local, visitante])
    await db_session.flush()
    demo = Partido(
        liga=_LIGA,
        equipo_local_id=local.id,
        equipo_visitante_id=visitante.id,
        fecha_kickoff=datetime(2026, 12, 16, 12, tzinfo=UTC),
        estado=EstadoPartido.PROGRAMADO,
    )
    db_session.add(demo)
    await db_session.flush()

    await _aplicar(db_session, calendario=[_programado()])

    partidos = list((await db_session.execute(select(Partido))).scalars())
    assert [p.id for p in partidos] == [demo.id]
    assert partidos[0].fecha_kickoff == _SABADO


async def test_el_mismo_cruce_de_otra_temporada_no_bloquea_el_de_esta(
    db_session: AsyncSession,
) -> None:
    local = Equipo(nombre="Alpha", liga=_LIGA)
    visitante = Equipo(nombre="Beta", liga=_LIGA)
    db_session.add_all([local, visitante])
    await db_session.flush()
    db_session.add(
        Partido(
            liga=_LIGA,
            equipo_local_id=local.id,
            equipo_visitante_id=visitante.id,
            fecha_kickoff=datetime(2025, 12, 20, 15, tzinfo=UTC),
            estado=EstadoPartido.JUGADO,
            goles_local=1,
            goles_visitante=1,
        )
    )
    await db_session.flush()

    resumen = await _aplicar(db_session, calendario=[_programado()])

    assert resumen.creados == 1
    assert await _contar(db_session) == 2


async def test_calendario_con_marcador_no_crea_un_jugado_por_su_cuenta(
    db_session: AsyncSession,
) -> None:
    """Los resultados son la fuente de verdad del marcador; el calendario solo programa."""
    con_marcador = RegistroCalendario(
        fecha_kickoff=_SABADO,
        equipo_local_raw="Alpha FC",
        equipo_visitante_raw="Beta FC",
        goles_local=3,
        goles_visitante=3,
        hora_convencional=False,
    )

    resumen = await _aplicar(db_session, calendario=[con_marcador])

    assert resumen.creados == 0
    assert await _contar(db_session) == 0


async def test_liga_sin_calendario_carga_resultados_sin_error(db_session: AsyncSession) -> None:
    from app.services.ingesta_service import ingerir_temporada

    csv = (_FIXTURES / "resultados_ligue_1.csv").read_text(encoding="utf-8")
    consultadas: list[str] = []

    def descargar(url: str) -> str:
        consultadas.append(url)
        return csv

    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def sesion():
        yield db_session

    from ml.data.alias import cargar_tabla_alias

    tabla = cargar_tabla_alias(_ALIAS_CSV)
    reporte = await ingerir_temporada(sesion, "2026-27", descargar, tabla, ligas=[Liga.LIGUE_1])

    assert "error" not in reporte["ligue_1"]
    assert reporte["ligue_1"]["creados"] > 0
    assert len(consultadas) == 1, "Ligue 1 solo consulta resultados"


# --- Integridad temporal (Art. IV): una predicción en vivo no puede ser posterior al partido ---


async def _partido_programado_con_prediccion(
    session: AsyncSession, generada: datetime, version: str = "ensemble-2026-12-14-abc"
):
    from app.models.explicacion import Explicacion
    from app.models.prediccion import NivelConfianza, Predicción

    local = Equipo(nombre="Alpha", liga=_LIGA)
    visitante = Equipo(nombre="Beta", liga=_LIGA)
    session.add_all([local, visitante])
    await session.flush()
    partido = Partido(
        liga=_LIGA,
        equipo_local_id=local.id,
        equipo_visitante_id=visitante.id,
        fecha_kickoff=datetime(2026, 12, 20, 12, tzinfo=UTC),
        estado=EstadoPartido.PROGRAMADO,
    )
    session.add(partido)
    await session.flush()
    prediccion = Predicción(
        partido_id=partido.id,
        prob_local=0.5,
        prob_empate=0.25,
        prob_visitante=0.25,
        prob_over_2_5=0.5,
        prob_btts_si=0.5,
        xg_local=1.5,
        xg_visitante=1.0,
        nivel_confianza=NivelConfianza.BAJA,
        head_to_head_disponible=False,
        top_shap_features={},
        version_modelo=version,
        generado_en=generada,
    )
    session.add(prediccion)
    await session.flush()
    session.add(Explicacion(prediccion_id=prediccion.id, texto="explicación"))
    await session.flush()
    return partido


async def _predicciones_y_explicaciones(session: AsyncSession) -> tuple[int, int]:
    from app.models.explicacion import Explicacion
    from app.models.prediccion import Predicción

    predicciones = await session.scalar(select(func.count()).select_from(Predicción))
    explicaciones = await session.scalar(select(func.count()).select_from(Explicacion))
    return predicciones or 0, explicaciones or 0


async def test_prediccion_en_vivo_posterior_al_partido_real_se_invalida_al_pasar_a_jugado(
    db_session: AsyncSession,
) -> None:
    """Un partido de demostración enlazado con un encuentro real ya jugado conserva su
    predicción del 14/12: generada después del kickoff real, no puede contar."""
    await _partido_programado_con_prediccion(
        db_session, generada=datetime(2026, 12, 14, 10, tzinfo=UTC)
    )
    real = datetime(2026, 10, 10, 15, tzinfo=UTC)

    resumen = await _aplicar(db_session, resultados=[_jugado((2, 1), real)])

    assert await _predicciones_y_explicaciones(db_session) == (0, 0)
    assert resumen.predicciones_invalidadas == 1


async def test_prediccion_en_vivo_anterior_al_kickoff_real_se_conserva(
    db_session: AsyncSession,
) -> None:
    await _partido_programado_con_prediccion(
        db_session, generada=datetime(2026, 12, 18, 10, tzinfo=UTC)
    )
    real = datetime(2026, 12, 20, 12, tzinfo=UTC)

    resumen = await _aplicar(db_session, resultados=[_jugado((2, 1), real)])

    assert await _predicciones_y_explicaciones(db_session) == (1, 1)
    assert resumen.predicciones_invalidadas == 0


async def test_prediccion_backtest_posterior_se_conserva_porque_esta_identificada(
    db_session: AsyncSession,
) -> None:
    await _partido_programado_con_prediccion(
        db_session,
        generada=datetime(2026, 12, 14, 10, tzinfo=UTC),
        version="backtest-2026-10-05-abc",
    )
    real = datetime(2026, 10, 10, 15, tzinfo=UTC)

    await _aplicar(db_session, resultados=[_jugado((2, 1), real)])

    assert await _predicciones_y_explicaciones(db_session) == (1, 1)


async def test_una_ingesta_posterior_barre_las_predicciones_invalidas_ya_existentes(
    db_session: AsyncSession,
) -> None:
    """Las cinco predicciones que ya están en producción se corrigen en la siguiente carga."""
    partido = await _partido_programado_con_prediccion(
        db_session, generada=datetime(2026, 12, 14, 10, tzinfo=UTC)
    )
    partido.estado = EstadoPartido.JUGADO
    partido.goles_local, partido.goles_visitante = 2, 1
    partido.fecha_kickoff = datetime(2026, 10, 10, 15, tzinfo=UTC)
    await db_session.flush()

    await _aplicar(db_session, resultados=[_jugado((2, 1), partido.fecha_kickoff)])

    assert await _predicciones_y_explicaciones(db_session) == (0, 0)

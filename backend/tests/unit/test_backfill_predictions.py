"""Backfill de predicciones sobre partidos ya jugados (003 T023).

El worker de 001 solo predice partidos que arrancan en las próximas 24 h, así que
un histórico recién cargado nunca entra al track record. El backfill simula el
pasado sin fuga temporal: cada semana se predice con un modelo entrenado solo con
partidos anteriores a esa semana, y la versión se marca `backtest-` para que el
panel nunca la confunda con una predicción hecha en vivo.
"""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.models.partido import EstadoPartido, Liga, Partido


def _p(kickoff: datetime) -> SimpleNamespace:
    return SimpleNamespace(id=uuid4(), fecha_kickoff=kickoff)


def test_agrupa_por_semana_iso_en_orden_cronologico() -> None:
    from workers.tasks.backfill_predictions import agrupar_por_semana

    lunes = datetime(2026, 5, 4, 15, tzinfo=UTC)
    domingo = lunes + timedelta(days=6)
    lunes_siguiente = lunes + timedelta(days=7)
    partidos = [_p(lunes_siguiente), _p(domingo), _p(lunes)]

    grupos = agrupar_por_semana(partidos)

    assert [[p.fecha_kickoff for p in g] for g in grupos] == [
        [lunes, domingo],
        [lunes_siguiente],
    ]


def test_la_version_backtest_reemplaza_el_prefijo_y_la_fecha_de_entrenamiento() -> None:
    from workers.tasks.backfill_predictions import version_backtest

    corte = datetime(2026, 5, 4, 15, tzinfo=UTC)

    assert (
        version_backtest("ensemble-2026-11-25-01e3dc6f4c86", corte)
        == "backtest-2026-05-04-01e3dc6f4c86"
    )


def _prediccion_falsa(version: str = "ensemble-2026-11-25-abc123def456") -> dict:
    return {
        "prob_local": 0.5,
        "prob_empate": 0.25,
        "prob_visitante": 0.25,
        "prob_over_2_5": 0.6,
        "prob_btts_si": 0.55,
        "xg_local": 1.7,
        "xg_visitante": 1.1,
        "top_shap_features": {"forma_local": 0.3},
        "version_modelo": version,
    }


@pytest.mark.integration
async def test_backfill_predice_cada_semana_solo_con_partidos_anteriores(
    db_session, monkeypatch
) -> None:
    from sqlalchemy import select

    from app.models.equipo import Equipo
    from app.models.prediccion import Predicción
    from workers.tasks import backfill_predictions as task

    home = Equipo(nombre=f"home-{uuid4()}", liga=Liga.PREMIER_LEAGUE)
    away = Equipo(nombre=f"away-{uuid4()}", liga=Liga.PREMIER_LEAGUE)
    db_session.add_all([home, away])
    await db_session.flush()

    base = datetime(2026, 5, 4, 15, tzinfo=UTC)  # lunes

    def jugado(kickoff: datetime) -> Partido:
        return Partido(
            liga=Liga.PREMIER_LEAGUE,
            equipo_local_id=home.id,
            equipo_visitante_id=away.id,
            fecha_kickoff=kickoff,
            estado=EstadoPartido.JUGADO,
            goles_local=1,
            goles_visitante=0,
        )

    previo = jugado(base - timedelta(days=30))
    semana_1 = jugado(base + timedelta(days=2))
    semana_2 = jugado(base + timedelta(days=9))
    db_session.add_all([previo, semana_1, semana_2])
    await db_session.flush()

    vistos: list[tuple[set, set]] = []

    def entrenar_falso(partidos_historicos, partidos_objetivo):
        vistos.append(({p.id for p in partidos_historicos}, {p.id for p in partidos_objetivo}))
        return {p.id: _prediccion_falsa() for p in partidos_objetivo}

    monkeypatch.setattr(task, "entrenar_y_predecir", entrenar_falso)

    guardadas = await task.backfill_predicciones(
        db_session, desde=base, hasta=base + timedelta(days=14)
    )

    assert guardadas == 2
    # Sin fuga temporal: cada semana entrena solo con lo jugado antes de ella.
    assert vistos[0] == ({previo.id}, {semana_1.id})
    assert vistos[1] == ({previo.id, semana_1.id}, {semana_2.id})
    filas = (await db_session.execute(select(Predicción))).scalars().all()
    assert {f.partido_id for f in filas} == {semana_1.id, semana_2.id}
    assert all(f.version_modelo.startswith("backtest-") for f in filas)


@pytest.mark.integration
async def test_backfill_no_toca_predicciones_existentes_ni_el_estado_de_los_equipos(
    db_session, monkeypatch
) -> None:
    from sqlalchemy import select

    from app.models.equipo import Equipo
    from app.models.prediccion import NivelConfianza, Predicción
    from workers.tasks import backfill_predictions as task

    home = Equipo(nombre=f"home-{uuid4()}", liga=Liga.PREMIER_LEAGUE)
    away = Equipo(nombre=f"away-{uuid4()}", liga=Liga.PREMIER_LEAGUE)
    home.tiene_historial_suficiente = True
    away.tiene_historial_suficiente = True
    db_session.add_all([home, away])
    await db_session.flush()

    kickoff = datetime(2026, 5, 6, 15, tzinfo=UTC)
    partido = Partido(
        liga=Liga.PREMIER_LEAGUE,
        equipo_local_id=home.id,
        equipo_visitante_id=away.id,
        fecha_kickoff=kickoff,
        estado=EstadoPartido.JUGADO,
        goles_local=2,
        goles_visitante=2,
    )
    db_session.add(partido)
    await db_session.flush()
    original = Predicción(
        partido_id=partido.id,
        prob_local=0.4,
        prob_empate=0.3,
        prob_visitante=0.3,
        prob_over_2_5=0.5,
        prob_btts_si=0.5,
        xg_local=1.2,
        xg_visitante=1.0,
        nivel_confianza=NivelConfianza.BAJA,
        head_to_head_disponible=False,
        top_shap_features={},
        version_modelo="original-v1",
        generado_en=kickoff - timedelta(hours=3),
    )
    db_session.add(original)
    await db_session.flush()

    monkeypatch.setattr(task, "entrenar_y_predecir", lambda *_: pytest.fail("must not retrain"))

    guardadas = await task.backfill_predicciones(
        db_session, desde=kickoff - timedelta(days=1), hasta=kickoff + timedelta(days=1)
    )

    assert guardadas == 0
    filas = (await db_session.execute(select(Predicción))).scalars().all()
    assert [f.version_modelo for f in filas] == ["original-v1"]
    assert home.tiene_historial_suficiente is True
    assert away.tiene_historial_suficiente is True

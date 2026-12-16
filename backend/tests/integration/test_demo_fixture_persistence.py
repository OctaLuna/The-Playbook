from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.equipo import Equipo
from app.models.partido import EstadoPartido, Liga, Partido
from ml.data.demo_fixture import (
    DemoFixturePlan,
    crear_o_reutilizar_fixture,
    planificar_fixture_demo,
)

pytestmark = pytest.mark.integration


async def test_demo_fixture_is_programmed_without_result_and_reuses_its_id(
    db_session: AsyncSession,
) -> None:
    teams = [
        Equipo(
            nombre=f"Demo team {index}-{datetime.now(UTC).timestamp()}", liga=Liga.PREMIER_LEAGUE
        )
        for index in range(4)
    ]
    db_session.add_all(teams)
    await db_session.flush()
    scores = [(2, 0), (0, 0), (0, 1), (3, 2), (1, 2)]
    start = datetime(2025, 1, 1, tzinfo=UTC)
    history = [
        Partido(
            liga=Liga.PREMIER_LEAGUE,
            equipo_local_id=teams[index % 4].id,
            equipo_visitante_id=teams[(index + 1) % 4].id,
            fecha_kickoff=start + timedelta(days=index),
            estado=EstadoPartido.JUGADO,
            goles_local=scores[index % len(scores)][0],
            goles_visitante=scores[index % len(scores)][1],
        )
        for index in range(40)
    ]
    db_session.add_all(history)
    await db_session.flush()
    now = datetime(2026, 10, 26, 12, tzinfo=UTC)
    plan = planificar_fixture_demo(history, teams, ahora=now)

    fixture, created = await crear_o_reutilizar_fixture(db_session, plan)
    again, created_again = await crear_o_reutilizar_fixture(db_session, plan)
    count = await db_session.scalar(
        select(func.count()).select_from(Partido).where(Partido.id == plan.match_id)
    )

    assert created is True
    assert created_again is False
    assert fixture.id == again.id == plan.match_id
    assert fixture.estado == EstadoPartido.PROGRAMADO
    assert fixture.fecha_kickoff == now + timedelta(hours=12)
    assert fixture.goles_local is None
    assert fixture.goles_visitante is None
    assert count == 1


async def test_reprogramar_mueve_el_kickoff_aunque_el_fixture_ya_tenga_prediccion(
    db_session: AsyncSession,
) -> None:
    """Día de la defensa: el fixture ya predicho debe volver a ser 'próximo' sin regenerarlo."""
    from app.models.prediccion import NivelConfianza, Predicción

    sufijo = datetime.now(UTC).timestamp()
    local = Equipo(nombre=f"Reprog local {sufijo}", liga=Liga.PREMIER_LEAGUE)
    visita = Equipo(nombre=f"Reprog visita {sufijo}", liga=Liga.PREMIER_LEAGUE)
    db_session.add_all([local, visita])
    await db_session.flush()
    ayer = datetime(2026, 10, 25, 12, tzinfo=UTC)
    partido = Partido(
        liga=Liga.PREMIER_LEAGUE,
        equipo_local_id=local.id,
        equipo_visitante_id=visita.id,
        fecha_kickoff=ayer,
        estado=EstadoPartido.PROGRAMADO,
    )
    db_session.add(partido)
    await db_session.flush()
    db_session.add(
        Predicción(
            partido_id=partido.id,
            prob_local=0.4,
            prob_empate=0.3,
            prob_visitante=0.3,
            prob_over_2_5=0.5,
            prob_btts_si=0.5,
            xg_local=1.2,
            xg_visitante=1.1,
            nivel_confianza=NivelConfianza.BAJA,
            head_to_head_disponible=False,
            top_shap_features={"forma_local": 0.1},
            version_modelo="test-model-v1",
            generado_en=ayer,
        )
    )
    await db_session.flush()
    hoy = datetime(2026, 10, 26, 12, tzinfo=UTC)
    plan = DemoFixturePlan(
        match_id=partido.id, home=local, away=visita, kickoff=hoy + timedelta(hours=10)
    )

    sin_reprogramar, _ = await crear_o_reutilizar_fixture(db_session, plan)
    assert sin_reprogramar.fecha_kickoff == ayer  # comportamiento previo, no cambia

    reprogramado, creado = await crear_o_reutilizar_fixture(db_session, plan, reprogramar=True)

    assert creado is False
    assert reprogramado.fecha_kickoff == hoy + timedelta(hours=10)
    assert reprogramado.estado == EstadoPartido.PROGRAMADO

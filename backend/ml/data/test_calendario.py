"""Contrato de `ml.data.calendario` — parser del calendario de la temporada (006, RF-002/RF-006).

Formato de la fuente: `▪ Matchday N`, línea de fecha (`Sat Aug 15 2026`, sin año en las
siguientes) y línea de partido (`19:30  Local  v  Visitante  [m-n (m-n)]`). La hora es la
local del país de la liga; si falta, se usa 15:00 local (RF-006).

Fase Red (Artículo III): `ml.data.calendario` todavía no existe.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.models.partido import Liga

pytestmark = pytest.mark.unit

_FIXTURES = Path(__file__).parents[2] / "tests" / "fixtures" / "ingesta"

_MUESTRA = """\
= Spain Primera División 2026/27

▪ Matchday 1
  Sat Aug 15 2026
    19:30  Deportivo Alavés        v Getafe CF                3-0 (0-0)
  Sun Aug 16
    17:00  Real Betis Balompié     v Valencia CF
  Mon Aug 17
           RC Deportivo La Coruña  v Elche CF

▪ Matchday 20
  Sun Jan 10
    21:00  Athletic Club           v Sevilla FC
"""


def test_parsea_partido_jugado_con_hora_local_convertida_a_utc() -> None:
    from ml.data.calendario import parsear_calendario

    registros = parsear_calendario(_MUESTRA, Liga.LALIGA, anio_inicio=2026)

    primero = registros[0]
    assert primero.equipo_local_raw == "Deportivo Alavés"
    assert primero.equipo_visitante_raw == "Getafe CF"
    assert (primero.goles_local, primero.goles_visitante) == (3, 0)
    # 15/08/2026 19:30 Europe/Madrid (CEST, UTC+2) == 17:30 UTC.
    assert primero.fecha_kickoff == datetime(2026, 8, 15, 17, 30, tzinfo=UTC)
    assert primero.hora_convencional is False


def test_partido_sin_marcador_queda_programado_sin_goles() -> None:
    from ml.data.calendario import parsear_calendario

    segundo = parsear_calendario(_MUESTRA, Liga.LALIGA, anio_inicio=2026)[1]

    assert (segundo.goles_local, segundo.goles_visitante) == (None, None)
    # La fecha sin año hereda el de la fecha anterior: 16/08/2026 17:00 CEST == 15:00 UTC.
    assert segundo.fecha_kickoff == datetime(2026, 8, 16, 15, 0, tzinfo=UTC)


def test_partido_sin_hora_usa_15_00_locales_y_lo_marca() -> None:
    from ml.data.calendario import parsear_calendario

    tercero = parsear_calendario(_MUESTRA, Liga.LALIGA, anio_inicio=2026)[2]

    assert tercero.equipo_local_raw == "RC Deportivo La Coruña"
    assert tercero.hora_convencional is True
    # 17/08/2026 15:00 Europe/Madrid (CEST) == 13:00 UTC.
    assert tercero.fecha_kickoff == datetime(2026, 8, 17, 13, 0, tzinfo=UTC)


def test_los_meses_de_enero_a_junio_pertenecen_al_anio_siguiente() -> None:
    from ml.data.calendario import parsear_calendario

    ultimo = parsear_calendario(_MUESTRA, Liga.LALIGA, anio_inicio=2026)[-1]

    # 10/01/2027 21:00 Europe/Madrid (CET, UTC+1) == 20:00 UTC.
    assert ultimo.fecha_kickoff == datetime(2027, 1, 10, 20, 0, tzinfo=UTC)


def test_ignora_encabezados_y_lineas_vacias() -> None:
    from ml.data.calendario import parsear_calendario

    assert len(parsear_calendario(_MUESTRA, Liga.LALIGA, anio_inicio=2026)) == 4


@pytest.mark.parametrize(
    ("liga", "archivo"),
    [
        (Liga.PREMIER_LEAGUE, "calendario_premier_league.txt"),
        (Liga.LALIGA, "calendario_laliga.txt"),
        (Liga.SERIE_A, "calendario_serie_a.txt"),
        (Liga.BUNDESLIGA, "calendario_bundesliga.txt"),
    ],
)
def test_parsea_todos_los_partidos_de_la_temporada_real(liga: Liga, archivo: str) -> None:
    from ml.data.calendario import parsear_calendario

    texto = (_FIXTURES / archivo).read_text(encoding="utf-8")
    esperados = sum(1 for linea in texto.splitlines() if " v " in linea)

    registros = parsear_calendario(texto, liga, anio_inicio=2026)

    assert len(registros) == esperados
    assert all(r.fecha_kickoff.tzinfo is not None for r in registros)
    claves = {(r.equipo_local_raw, r.equipo_visitante_raw) for r in registros}
    assert len(claves) == len(registros), (
        "una pareja local-visitante se juega una vez por temporada"
    )

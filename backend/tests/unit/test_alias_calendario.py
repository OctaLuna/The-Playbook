"""Cobertura de alias de las fuentes reales de 2026/27 (006, RF-005).

Toda cadena de equipo que traen las muestras de resultados y de calendario debe resolver a
un alias de `equipo_alias.csv`; si no, la ingesta real abortaría esa liga.
"""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from app.models.partido import Liga
from ml.data.alias import cargar_tabla_alias

pytestmark = pytest.mark.unit

_RAIZ = Path(__file__).parents[2]
_FIXTURES = _RAIZ / "tests" / "fixtures" / "ingesta"
_TABLA = cargar_tabla_alias(_RAIZ / "ml" / "data" / "equipo_alias.csv")


def _nombres_resultados(liga: Liga) -> set[str]:
    ruta = _FIXTURES / f"resultados_{liga.value}.csv"
    with ruta.open(encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    return {f["HomeTeam"] for f in filas} | {f["AwayTeam"] for f in filas}


def _nombres_calendario(liga: Liga) -> set[str]:
    from ml.data.calendario import parsear_calendario

    texto = (_FIXTURES / f"calendario_{liga.value}.txt").read_text(encoding="utf-8")
    registros = parsear_calendario(texto, liga, anio_inicio=2026)
    return {r.equipo_local_raw for r in registros} | {r.equipo_visitante_raw for r in registros}


@pytest.mark.parametrize("liga", list(Liga))
def test_todo_nombre_de_resultados_tiene_alias(liga: Liga) -> None:
    faltantes = sorted(n for n in _nombres_resultados(liga) if (n, liga.value) not in _TABLA)
    assert faltantes == []


@pytest.mark.parametrize("liga", [Liga.PREMIER_LEAGUE, Liga.LALIGA, Liga.SERIE_A, Liga.BUNDESLIGA])
def test_todo_nombre_del_calendario_tiene_alias(liga: Liga) -> None:
    faltantes = sorted(n for n in _nombres_calendario(liga) if (n, liga.value) not in _TABLA)
    assert faltantes == []

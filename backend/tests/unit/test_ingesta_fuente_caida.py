"""Fuente caída o inválida: no se escribe nada de esa liga y las demás siguen (006, RF-009/010)."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.models.partido import Liga

_FIXTURES = Path(__file__).parents[1] / "fixtures" / "ingesta"
_ALIAS = {
    ("Alpha FC", "premier_league"): "Alpha",
    ("Beta FC", "premier_league"): "Beta",
}


_CALENDARIO_MINIMO = "  Sat Aug 15 2026\n    15:00  Alpha FC  v Beta FC\n"


def _sesion_prohibida():
    raise AssertionError("no debía abrirse una sesión de base de datos")


def _descargar_con_fallo(url: str) -> str:
    raise TimeoutError(f"sin respuesta de {url}")


async def test_fuente_caida_se_reporta_y_no_toca_la_base() -> None:
    from app.services.ingesta_service import ingerir_temporada

    reporte = await ingerir_temporada(
        _sesion_prohibida, "2026-27", _descargar_con_fallo, _ALIAS, ligas=[Liga.PREMIER_LEAGUE]
    )

    assert "error" in reporte["premier_league"]
    assert "sin respuesta" in reporte["premier_league"]["error"]


@pytest.mark.parametrize("contenido", ["", "<html>mantenimiento</html>", "Div,Date,Time\n"])
async def test_contenido_sin_la_forma_esperada_se_trata_como_fuente_caida(
    contenido: str,
) -> None:
    from app.services.ingesta_service import ingerir_temporada

    reporte = await ingerir_temporada(
        _sesion_prohibida, "2026-27", lambda _url: contenido, _ALIAS, ligas=[Liga.PREMIER_LEAGUE]
    )

    assert "error" in reporte["premier_league"]


async def test_alias_faltante_reporta_todos_los_nombres_y_no_toca_la_base() -> None:
    from app.services.ingesta_service import ingerir_temporada

    csv = (
        "Div,Date,Time,HomeTeam,AwayTeam,FTHG,FTAG\n"
        "E0,15/08/2026,15:00,Alpha FC,Gamma FC,1,0\n"
        "E0,15/08/2026,17:30,Delta FC,Beta FC,0,0\n"
    )

    reporte = await ingerir_temporada(
        _sesion_prohibida,
        "2026-27",
        lambda url: csv if "football-data" in url else _CALENDARIO_MINIMO,
        _ALIAS,
        ligas=[Liga.PREMIER_LEAGUE],
    )

    assert sorted(reporte["premier_league"]["alias_faltantes"]) == ["Delta FC", "Gamma FC"]
    assert "error" in reporte["premier_league"]


async def test_urls_de_las_fuentes_siguen_el_contrato() -> None:
    from app.services.ingesta_service import url_calendario, url_resultados

    assert url_resultados(Liga.LALIGA, "2026-27") == (
        "https://www.football-data.co.uk/mmz4281/2627/SP1.csv"
    )
    assert url_calendario(Liga.LALIGA, "2026-27") == (
        "https://raw.githubusercontent.com/openfootball/espana/master/2026-27/1-liga.txt"
    )
    assert url_calendario(Liga.LIGUE_1, "2026-27") is None

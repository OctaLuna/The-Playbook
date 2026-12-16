"""Ingesta manual de resultados y calendario reales (006, contrato `ingesta.md` §3).

Desde `backend/`, con Postgres arriba:

    python -m ml.data.ingesta --temporada 2026-27
    python -m ml.data.ingesta --temporada 2026-27 --liga premier_league
    python -m ml.data.ingesta --temporada 2026-27 --solo-verificar

Sale con 0 si todas las ligas se procesaron y con 1 si alguna falló o tiene alias faltantes.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import urllib.request
from pathlib import Path

from app.db.session import async_session_factory
from app.models.partido import Liga
from app.services.ingesta_service import ingerir_temporada
from ml.data.alias import cargar_tabla_alias

RUTA_ALIAS = Path(__file__).parent / "equipo_alias.csv"
TIEMPO_MAXIMO_SEGUNDOS = 20
_USER_AGENT = "the-playbook-ingesta/1.0"


def descargar_texto(url: str) -> str:
    """Descarga `url` como texto UTF-8; lanza si el estado no es 200 o se agota el tiempo."""
    if not url.startswith("https://"):
        raise ValueError(f"solo se permiten fuentes https: {url}")
    peticion = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})  # noqa: S310
    with urllib.request.urlopen(peticion, timeout=TIEMPO_MAXIMO_SEGUNDOS) as respuesta:  # noqa: S310
        if respuesta.status != 200:
            raise OSError(f"estado HTTP {respuesta.status} en {url}")
        return respuesta.read().decode("utf-8-sig")


async def ejecutar(
    temporada: str, ligas: list[Liga] | None = None, *, solo_verificar: bool = False
) -> dict[str, dict]:
    tabla = cargar_tabla_alias(RUTA_ALIAS)
    return await ingerir_temporada(
        async_session_factory,
        temporada,
        descargar_texto,
        tabla,
        ligas,
        solo_verificar=solo_verificar,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--temporada", required=True, help="p. ej. 2026-27")
    parser.add_argument("--liga", choices=[liga.value for liga in Liga])
    parser.add_argument("--solo-verificar", action="store_true")
    args = parser.parse_args(argv)

    ligas = [Liga(args.liga)] if args.liga else None
    reporte = asyncio.run(ejecutar(args.temporada, ligas, solo_verificar=args.solo_verificar))
    print(json.dumps(reporte, ensure_ascii=False, indent=2))  # noqa: T201 - salida del comando
    return 1 if any("error" in datos for datos in reporte.values()) else 0


if __name__ == "__main__":
    sys.exit(main())

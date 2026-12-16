"""Base de datos aislada para la suite de pruebas (Art. IX, deuda P2 #12).

Los tests usan Postgres real, pero en una base propia (`<base>_test`), nunca la del sistema.
"""

import asyncio
import os
import subprocess
import sys
from pathlib import Path

import asyncpg
from sqlalchemy.engine import make_url

SUFIJO = "_test"
BACKEND = Path(__file__).resolve().parents[1]


def derivar_url_de_test(database_url: str, override: str | None = None) -> str:
    """URL de la base de tests. Rechaza cualquier base cuyo nombre no termine en `_test`."""
    url = make_url(override or database_url)
    if not override and not (url.database or "").endswith(SUFIJO):
        url = url.set(database=f"{url.database}{SUFIJO}")
    if not (url.database or "").endswith(SUFIJO):
        raise ValueError(f"La base de tests debe terminar en '{SUFIJO}', no '{url.database}'")
    return url.render_as_string(hide_password=False)


async def _crear_si_no_existe(url) -> None:
    conn = await asyncpg.connect(
        user=url.username,
        password=url.password,
        host=url.host,
        port=url.port,
        database="postgres",
    )
    try:
        existe = await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", url.database)
        if existe is None:
            await conn.execute(f'CREATE DATABASE "{url.database}"')
    finally:
        await conn.close()


def preparar_base_de_test(test_url: str) -> None:
    """Crea la base de tests si no existe y aplica las migraciones (idempotente)."""
    asyncio.run(_crear_si_no_existe(make_url(test_url)))
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "heads"],
        cwd=BACKEND,
        env={**os.environ, "DATABASE_URL": test_url},
        check=True,
        capture_output=True,
    )

"""Comprobación de salud de las dependencias (RF-012 de specs/005-despliegue).

Cada dependencia se consulta por separado y con un tiempo máximo, para que una caída no
cuelgue la respuesta. El resultado solo dice `ok` o `error`: nunca devuelve el mensaje de la
excepción, que podría traer cadenas de conexión (contrato en contracts/operacion.md).
"""

from __future__ import annotations

import asyncio

from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings

TIEMPO_MAXIMO_SEGUNDOS = 2.0


async def _ping_cache() -> None:
    cliente = Redis.from_url(get_settings().redis_url)
    try:
        await cliente.ping()
    finally:
        await cliente.aclose()


async def _ping_database(session: AsyncSession) -> None:
    await session.execute(text("SELECT 1"))


async def _estado(comprobacion) -> str:  # type: ignore[no-untyped-def]
    try:
        await asyncio.wait_for(comprobacion(), timeout=TIEMPO_MAXIMO_SEGUNDOS)
    except Exception:
        return "error"
    return "ok"


async def comprobar_dependencias(session: AsyncSession) -> dict[str, str]:
    base, cache = await asyncio.gather(
        _estado(lambda: _ping_database(session)),
        _estado(_ping_cache),
    )
    return {
        "status": "ok" if base == cache == "ok" else "degraded",
        "database": base,
        "cache": cache,
    }

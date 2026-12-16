from collections.abc import AsyncIterator

import pytest
from httpx import AsyncClient

from app.db.session import get_session
from app.main import app

# Marca que simula un detalle interno sensible (cadena de conexión, host, etc.).
DETALLE_INTERNO = "DETALLE-INTERNO-NO-DEBE-SALIR"


@pytest.mark.contract
async def test_health_returns_200_with_database_and_cache_ok(client: AsyncClient) -> None:
    """RF-012: con base y caché respondiendo, /health lo informa por separado."""
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok", "cache": "ok"}


@pytest.mark.contract
async def test_health_returns_503_when_cache_fails(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RF-012: si la caché no responde, 503 e identifica cuál falló."""

    from app.services import health_service  # aún no existe en la fase Red

    async def cache_caida() -> None:
        raise ConnectionError(DETALLE_INTERNO)

    monkeypatch.setattr(health_service, "_ping_cache", cache_caida)

    response = await client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "database": "ok", "cache": "error"}
    assert DETALLE_INTERNO not in response.text


class _SesionRota:
    async def execute(self, *_args: object, **_kwargs: object) -> None:
        raise ConnectionError(DETALLE_INTERNO)


@pytest.mark.contract
async def test_health_returns_503_when_database_fails(client: AsyncClient) -> None:
    """RF-012: si la base no responde, 503 e identifica cuál falló."""

    async def sesion_rota() -> AsyncIterator[_SesionRota]:
        yield _SesionRota()

    app.dependency_overrides[get_session] = sesion_rota

    response = await client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "database": "error", "cache": "ok"}
    assert DETALLE_INTERNO not in response.text

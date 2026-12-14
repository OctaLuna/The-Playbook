import os
from collections.abc import AsyncIterator

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from tests.db_aislada import derivar_url_de_test, preparar_base_de_test

# Aislamiento (Art. IX, P2 #12): ANTES de que `app.db.session` cree el engine, la suite se
# redirige a `<base>_test` (o a TEST_DATABASE_URL). Así los tests nunca ven ni tocan los datos
# reales del sistema. Se hace al importar el conftest porque el engine es de módulo.
_URL_TEST = derivar_url_de_test(get_settings().database_url, os.environ.get("TEST_DATABASE_URL"))
os.environ["DATABASE_URL"] = _URL_TEST
get_settings.cache_clear()
preparar_base_de_test(_URL_TEST)

from app.db.session import engine  # noqa: E402


@pytest_asyncio.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    """Sesión ligada a una única conexión con una transacción externa que nunca se
    comitea. Un `commit()` del código de la app usa un SAVEPOINT interno
    (`join_transaction_mode="create_savepoint"`), así que el rollback final deshace todo
    lo que pasó en el test, incluidos esos commits — Art. IX: Postgres real, sin mocks,
    aislado por test.

    Vive en la raíz de `backend/` (no en `tests/conftest.py`) porque tanto
    `backend/tests/` como `backend/ml/` (p. ej. `ml/data/test_persist.py`) necesitan
    Postgres real — una sola definición, Artículo VIII."""
    async with engine.connect() as connection:
        await connection.begin()
        session = AsyncSession(
            bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
        )
        try:
            yield session
        finally:
            await session.close()
            await connection.rollback()

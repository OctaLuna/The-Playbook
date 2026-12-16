"""RF-005: sin una variable obligatoria, el backend no arranca y el error la nombra.

Caracteriza un comportamiento que ya existe (pydantic-settings); nace en verde a propósito
y evita que alguien le ponga un valor por defecto "cómodo" a un campo obligatorio.
"""

import pytest
from pydantic import ValidationError

from app.core.config import Settings

OBLIGATORIAS = {
    "DATABASE_URL": "postgresql+asyncpg://u:p@h/db",
    "REDIS_URL": "redis://h:6379/0",
    "BEDROCK_MODEL_ID": "modelo-de-prueba",
}


@pytest.mark.parametrize("faltante", sorted(OBLIGATORIAS))
def test_settings_falla_nombrando_la_variable_faltante(
    monkeypatch: pytest.MonkeyPatch, faltante: str
) -> None:
    for nombre, valor in OBLIGATORIAS.items():
        monkeypatch.setenv(nombre, valor)
    monkeypatch.delenv(faltante)

    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None)

    assert faltante.lower() in str(error.value).lower()

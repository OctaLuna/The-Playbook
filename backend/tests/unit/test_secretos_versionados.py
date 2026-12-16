"""RF-006: el repositorio es público; ninguna credencial puede estar versionada."""

import re
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[3]
EJEMPLO_PRODUCCION = RAIZ / ".env.production.example"

# Los patrones se arman por partes para que este archivo no se detecte a sí mismo.
_CLAVE_ACCESO_AWS = re.compile("AK" + "IA" + r"[0-9A-Z]{16}")
_LLAVE_PRIVADA = re.compile("-----BEGIN " + r"(?:RSA |OPENSSH |EC |DSA )?" + "PRIVATE KEY-----")
_NOMBRE_SECRETO = re.compile(r"PASSWORD|SECRET|TOKEN|_KEY(?!_ID)|ACCESS_KEY", re.IGNORECASE)


def _archivos_versionados() -> list[Path]:
    # Comando fijo de git, sin entrada externa.
    salida = subprocess.run(
        ["git", "ls-files", "-z"],  # noqa: S607
        cwd=RAIZ,
        capture_output=True,
        check=True,
    ).stdout.decode("utf-8")
    return [RAIZ / ruta for ruta in salida.split("\0") if ruta]


def test_ningun_archivo_versionado_contiene_credenciales() -> None:
    hallazgos: list[str] = []
    for archivo in _archivos_versionados():
        if archivo.name == "uv.lock" or archivo.suffix in {".png", ".jpg", ".ico", ".pdf", ".db"}:
            continue
        try:
            texto = archivo.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if _CLAVE_ACCESO_AWS.search(texto) or _LLAVE_PRIVADA.search(texto):
            hallazgos.append(str(archivo.relative_to(RAIZ)))

    assert not hallazgos, f"Credenciales versionadas en: {hallazgos}"


def test_ejemplo_de_produccion_lista_nombres_sin_valores_secretos() -> None:
    assert EJEMPLO_PRODUCCION.exists(), "Falta .env.production.example"

    secretos_con_valor: list[str] = []
    for linea in EJEMPLO_PRODUCCION.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        nombre, valor = linea.split("=", 1)
        if _NOMBRE_SECRETO.search(nombre) and valor.strip():
            secretos_con_valor.append(nombre)

    assert not secretos_con_valor, f"Secretos con valor en el ejemplo: {secretos_con_valor}"


@pytest.mark.parametrize("ruta", [".env", "backend/.env", "frontend/.env.local"])
def test_el_env_real_sigue_ignorado_por_git(ruta: str) -> None:
    resultado = subprocess.run(  # noqa: S603
        ["git", "check-ignore", "-q", ruta],  # noqa: S607
        cwd=RAIZ,
        capture_output=True,
    )
    assert resultado.returncode == 0, f"`{ruta}` debe estar en .gitignore"


@pytest.mark.parametrize("nombre", [".env", "backend/.env"])
def test_ningun_env_real_esta_versionado(nombre: str) -> None:
    versionados = {str(a.relative_to(RAIZ)).replace("\\", "/") for a in _archivos_versionados()}
    assert nombre not in versionados

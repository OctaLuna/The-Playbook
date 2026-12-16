"""Guardianes estáticos del despliegue (specs/005-despliegue, RF-002/004/007/008/010).

Leen los archivos de infraestructura sin levantar nada: son rápidos y fallan en CI si alguien
publica un puerto de más o junta los procesos pesados con el de HTTP.
"""

from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[3]
COMPOSE = RAIZ / "infra" / "docker-compose.prod.yml"
DOCKERFILE_FRONTEND = RAIZ / "frontend" / "Dockerfile"

SERVICIOS_CON_ESTADO = ["postgres", "redis", "api", "worker", "beat", "frontend", "caddy"]


@pytest.fixture(scope="module")
def servicios() -> dict[str, dict]:
    assert COMPOSE.exists(), f"Falta {COMPOSE.relative_to(RAIZ)}"
    return yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))["services"]


def _comando(servicio: dict) -> str:
    comando = servicio.get("command", "")
    return comando if isinstance(comando, str) else " ".join(comando)


def test_postgres_y_redis_no_publican_puertos(servicios: dict[str, dict]) -> None:
    """RF-004: la base y la caché solo se alcanzan por la red interna."""
    for nombre in ("postgres", "redis"):
        assert "ports" not in servicios[nombre], f"{nombre} no debe declarar `ports`"


def test_solo_el_proxy_publica_80_y_443(servicios: dict[str, dict]) -> None:
    """RF-004: desde Internet solo entra la puerta web."""
    publicados = {
        nombre: servicio["ports"] for nombre, servicio in servicios.items() if "ports" in servicio
    }
    assert set(publicados) == {"caddy"}
    puertos = {str(p).split(":")[0].split("/")[0] for p in publicados["caddy"]}
    assert puertos == {"80", "443"}


def test_api_worker_y_beat_son_procesos_distintos(servicios: dict[str, dict]) -> None:
    """RF-010 / Art. VI: nada pesado corre en el proceso que atiende HTTP."""
    api, worker, beat = (_comando(servicios[n]) for n in ("api", "worker", "beat"))

    assert "uvicorn" in api
    assert "celery" in worker and "worker" in worker
    assert "celery" in beat and "beat" in beat
    assert len({api, worker, beat}) == 3
    for prohibido in ("celery", "train", "reindex"):
        assert prohibido not in api, f"`api` no debe ejecutar `{prohibido}`"


def test_servicios_con_estado_se_reinician_solos(servicios: dict[str, dict]) -> None:
    """RF-007: tras reiniciar la máquina, todo vuelve sin intervención manual."""
    for nombre in SERVICIOS_CON_ESTADO:
        assert servicios[nombre].get("restart") == "unless-stopped", nombre


def test_api_espera_a_que_las_migraciones_terminen_bien(servicios: dict[str, dict]) -> None:
    """RF-008: las migraciones se aplican antes de atender tráfico."""
    assert "alembic" in _comando(servicios["migrate"]) and "upgrade" in _comando(
        servicios["migrate"]
    )
    dependencias = servicios["api"]["depends_on"]
    assert dependencias["migrate"]["condition"] == "service_completed_successfully"


def test_frontend_fija_demo_apagado_y_recibe_la_url_como_argumento() -> None:
    """RF-002: la instalación en línea nunca muestra datos de ejemplo."""
    assert DOCKERFILE_FRONTEND.exists(), "Falta frontend/Dockerfile"
    texto = DOCKERFILE_FRONTEND.read_text(encoding="utf-8")

    assert "ARG NEXT_PUBLIC_API_URL" in texto
    assert "NEXT_PUBLIC_DEMO_MODE=false" in texto

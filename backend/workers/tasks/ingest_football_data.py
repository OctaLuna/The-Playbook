"""Tarea periódica: resultados y calendario reales de la temporada en curso (006, RF-008)."""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime

from celery import shared_task

from app.core.config import get_settings
from ml.data.ingesta import ejecutar

logger = logging.getLogger(__name__)


@shared_task(name="workers.tasks.ingest_football_data.ingest_football_data")
def ingest_football_data() -> dict:
    """Ingiere todas las ligas; el fallo de una fuente se reporta y se reintenta en el
    siguiente ciclo sin tocar los datos existentes (RF-009)."""
    temporada = get_settings().temporada_actual
    reporte = asyncio.run(ejecutar(temporada))
    for liga, datos in reporte.items():
        if "error" in datos:
            logger.warning("Ingesta de %s omitida: %s", liga, datos["error"])
    return {"temporada": temporada, "ligas": reporte, "checked_at": datetime.now(UTC).isoformat()}

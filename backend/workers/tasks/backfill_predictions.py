"""Backfill de predicciones sobre partidos ya jugados (003 T023).

El worker de 001 (`generate_predictions`) solo predice partidos que arrancan en las
próximas 24 h, así que un histórico recién cargado nunca llega al track record. Este
módulo reconstruye esas predicciones **sin fuga temporal**: agrupa los partidos por
semana ISO y, para cada semana, entrena el ensamble solo con partidos jugados antes
del primer kickoff de esa semana. Las features de XGBoost ya usan solo partidos
estrictamente anteriores a cada kickoff (`ml.features.build`).

Honestidad (review final del Sprint 8: "no sustituir datos reales por fixtures sin
identificarlos"): la versión se guarda como `backtest-<fecha de corte>-<hash>` y
`generado_en` es el momento real en que corrió el backfill, no una fecha inventada
antes del partido. Así el panel de track record muestra que son predicciones
reconstruidas y, por RF-010 de 003, no las presenta como una serie continua con las
predicciones hechas en vivo.

Uso, desde `backend/`, con Postgres arriba y el histórico ya cargado:

    python -m workers.tasks.backfill_predictions 2026-04-01 2026-06-01

Después corre el job del track record para evaluar y agregar lo nuevo.
"""

from __future__ import annotations

import asyncio
import logging
import sys
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import select

from app.db.session import async_session_factory
from app.models.partido import EstadoPartido, Partido
from app.models.prediccion import Predicción
from ml.ensemble.generate import entrenar_y_predecir
from workers.tasks.generate_predictions import persistir_predicciones

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


def agrupar_por_semana(partidos: Sequence[Partido]) -> list[list[Partido]]:
    """Agrupa por semana ISO (lunes a domingo), en orden cronológico."""
    grupos: dict[tuple[int, int], list[Partido]] = {}
    for partido in sorted(partidos, key=lambda p: p.fecha_kickoff):
        anio, semana, _ = partido.fecha_kickoff.isocalendar()
        grupos.setdefault((anio, semana), []).append(partido)
    return [grupos[clave] for clave in sorted(grupos)]


def version_backtest(version_modelo: str, corte: datetime) -> str:
    """`ensemble-<hoy>-<hash>` → `backtest-<fecha de corte>-<hash>`."""
    digest = version_modelo.rsplit("-", 1)[-1]
    return f"backtest-{corte.date().isoformat()}-{digest}"


async def backfill_predicciones(
    session: AsyncSession,
    *,
    desde: datetime,
    hasta: datetime,
    ahora: datetime | None = None,
) -> int:
    """Predice los partidos jugados en `[desde, hasta)` que todavía no tienen predicción."""
    instante = ahora or datetime.now(UTC)
    objetivo = await session.execute(
        select(Partido)
        .outerjoin(Predicción, Predicción.partido_id == Partido.id)
        .where(
            Partido.estado == EstadoPartido.JUGADO,
            Partido.goles_local.is_not(None),
            Partido.goles_visitante.is_not(None),
            Partido.fecha_kickoff >= desde,
            Partido.fecha_kickoff < hasta,
            Predicción.id.is_(None),
        )
        .order_by(Partido.fecha_kickoff)
    )
    partidos_objetivo = list(objetivo.scalars())
    if not partidos_objetivo:
        return 0

    jugados_result = await session.execute(
        select(Partido)
        .where(
            Partido.estado == EstadoPartido.JUGADO,
            Partido.goles_local.is_not(None),
            Partido.goles_visitante.is_not(None),
            Partido.fecha_kickoff < hasta,
        )
        .order_by(Partido.fecha_kickoff)
    )
    jugados = list(jugados_result.scalars())

    guardadas = 0
    for grupo in agrupar_por_semana(partidos_objetivo):
        corte = min(p.fecha_kickoff for p in grupo)
        historicos = [p for p in jugados if p.fecha_kickoff < corte]
        predicciones = entrenar_y_predecir(historicos, grupo)
        for resultado in predicciones.values():
            resultado["version_modelo"] = version_backtest(resultado["version_modelo"], corte)
        guardadas += await persistir_predicciones(
            session,
            grupo,
            historicos,
            predicciones,
            generado_en=instante,
            actualizar_historial_equipos=False,
        )
        logger.info("Semana del %s: %d predicciones.", corte.date(), len(predicciones))
    return guardadas


async def main(desde: datetime, hasta: datetime) -> int:
    async with async_session_factory() as session, session.begin():
        guardadas = await backfill_predicciones(session, desde=desde, hasta=hasta)
    logger.info("Backfill terminado: %d predicciones nuevas.", guardadas)
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if len(sys.argv) != 3:
        logger.error("Uso: python -m workers.tasks.backfill_predictions <desde AAAA-MM-DD> <hasta>")
        sys.exit(2)
    desde_arg = datetime.fromisoformat(sys.argv[1]).replace(tzinfo=UTC)
    hasta_arg = datetime.fromisoformat(sys.argv[2]).replace(tzinfo=UTC)
    sys.exit(asyncio.run(main(desde_arg, hasta_arg)))

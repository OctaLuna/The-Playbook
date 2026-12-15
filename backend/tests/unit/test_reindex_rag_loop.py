"""reindex_rag debe usar un solo event loop: el engine async se ata al primero."""

import asyncio

from workers.tasks import reindex_rag as modulo


def test_reindex_usa_un_solo_event_loop(monkeypatch):
    loops: list[asyncio.AbstractEventLoop] = []

    async def hay_partidos(now=None):
        loops.append(asyncio.get_running_loop())
        return True

    async def ingestar():
        loops.append(asyncio.get_running_loop())
        return 3

    monkeypatch.setattr(modulo, "upcoming_match_exists", hay_partidos)
    monkeypatch.setattr(modulo, "ingest_news_once", ingestar)

    resultado = modulo.reindex_rag()

    assert resultado == {"updated": 3, "status": "reindexed"}
    assert len(loops) == 2
    assert loops[0] is loops[1]


def test_reindex_sin_partidos_no_ingesta(monkeypatch):
    async def sin_partidos(now=None):
        return False

    async def ingestar():
        raise AssertionError("no debe ingestar sin partidos próximos")

    monkeypatch.setattr(modulo, "upcoming_match_exists", sin_partidos)
    monkeypatch.setattr(modulo, "ingest_news_once", ingestar)

    assert modulo.reindex_rag() == {"updated": 0, "status": "no_upcoming_matches"}

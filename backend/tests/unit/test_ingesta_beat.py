"""La ingesta está registrada y planificada cada 6 horas (006, RF-008)."""

from celery.schedules import crontab


def test_la_tarea_de_ingesta_esta_registrada_y_planificada() -> None:
    from workers.celery_app import celery_app

    assert "workers.tasks.ingest_football_data" in celery_app.conf.imports
    entrada = celery_app.conf.beat_schedule["ingest-football-data-every-six-hours"]
    assert entrada["task"] == "workers.tasks.ingest_football_data.ingest_football_data"
    assert entrada["schedule"] == crontab(minute=5, hour="*/6")


def test_la_temporada_en_curso_es_configuracion() -> None:
    from app.core.config import Settings

    assert Settings.model_fields["temporada_actual"].default == "2026-27"

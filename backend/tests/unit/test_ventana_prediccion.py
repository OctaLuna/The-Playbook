"""La ventana de predicción cubre la semana siguiente (006, RF-011)."""

from datetime import UTC, datetime, timedelta

from workers.tasks.generate_predictions import VENTANA_PREDICCION, dentro_ventana_prediccion


def test_la_ventana_es_de_siete_dias() -> None:
    assert timedelta(days=7) == VENTANA_PREDICCION


def test_un_partido_a_seis_dias_entra_y_a_ocho_no() -> None:
    ahora = datetime(2026, 12, 15, 12, tzinfo=UTC)

    assert dentro_ventana_prediccion(ahora + timedelta(days=6), ahora) is True
    assert dentro_ventana_prediccion(ahora + timedelta(days=8), ahora) is False

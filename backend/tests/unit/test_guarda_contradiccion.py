"""Guarda anti-contradicción de las explicaciones (Art. VI: no afirmar lo que el modelo no afirma).

Regresión del 14/12/2026: la guarda descartaba textos que solo *describían* las probabilidades
("36,3 % victoria local, 28 % empate…") por contener la frase "victoria local", y el usuario
terminaba viendo siempre la plantilla genérica.
"""

from types import SimpleNamespace

import pytest

from app.services.explanations_service import _contains_prediction_contradiction

PREDICCION = SimpleNamespace(
    prob_local=0.3629,
    prob_empate=0.2804,
    prob_visitante=0.3568,
    prob_over_2_5=0.5125,
    prob_btts_si=0.5439,
)


@pytest.mark.parametrize(
    "texto",
    [
        # Texto real de Bedrock (Arsenal-Man City), descartado 4 de 4 veces antes del arreglo.
        "El modelo asigna probabilidades equilibradas: **36,3 % victoria local (Arsenal), "
        "28,0 % empate y 35,7 % victoria visitante (Manchester City)**, un partido parejo.",
        "Probabilidades: victoria local (≈36,3 %), empate (≈28 %) y victoria visitante (≈35,7 %).",
        "La victoria local tiene un 36 % y la victoria visitante un 36 %.",
    ],
)
def test_no_descarta_un_texto_que_solo_describe_las_probabilidades(texto: str) -> None:
    assert _contains_prediction_contradiction(texto, PREDICCION) is False


@pytest.mark.parametrize(
    "texto",
    [
        "La visita ganará seguro.",
        "Se espera una victoria local clara en este partido.",
        "El partido terminará en empate.",
        # La frase aparece lejos de cualquier porcentaje, en otra oración.
        "Las probabilidades son 36 % local y 28 % empate. Habrá una victoria visitante.",
    ],
)
def test_sigue_bloqueando_las_afirmaciones_de_resultado(texto: str) -> None:
    assert _contains_prediction_contradiction(texto, PREDICCION) is True


def test_sigue_bloqueando_un_porcentaje_que_no_coincide() -> None:
    assert _contains_prediction_contradiction("Hay un 90 % de victoria local.", PREDICCION) is True

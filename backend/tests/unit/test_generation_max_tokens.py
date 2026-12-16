"""Las explicaciones no se cortan a mitad de frase: el límite de salida es holgado."""

from rag.generation import client


class _FalsoBedrock:
    def __init__(self) -> None:
        self.config: dict = {}

    def converse(self, **kwargs):
        self.config = kwargs["inferenceConfig"]
        return {"output": {"message": {"content": [{"text": " texto "}]}}}


def test_el_limite_de_salida_permite_explicaciones_completas(monkeypatch) -> None:
    falso = _FalsoBedrock()
    monkeypatch.setattr(client, "_bedrock_client", lambda: falso)

    assert client._generate_text_sync("prompt") == "texto"
    assert falso.config["maxTokens"] >= 1200

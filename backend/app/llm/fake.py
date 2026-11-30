import json


class FakeProvider:
    """Provedor para testes: resposta fixa, sem rede. Guarda a última chamada."""

    RESPOSTA_PADRAO = json.dumps(
        {"acao": "abster_e_encaminhar", "resposta": "resposta de teste", "citacoes": []},
        ensure_ascii=False,
    )

    def __init__(self, resposta: str | None = None):
        self.resposta = resposta if resposta is not None else self.RESPOSTA_PADRAO
        self.last_call: dict[str, str] | None = None
        self.ultimo_modelo: str | None = None

    def generate_json(self, system: str, user: str) -> str:
        self.last_call = {"system": system, "user": user}
        self.ultimo_modelo = "fake"
        return self.resposta

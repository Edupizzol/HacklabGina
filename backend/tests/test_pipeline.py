from datetime import date

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.config import Settings
from app.llm import FakeProvider
from app.pipeline import responder

Q01 = "Posso pedir resgate antes de 30 dias?"
JSON_Q01 = (
    '{"acao":"responder","resposta":"Não. O pedido só pode ser feito a partir de 30 dias corridos.",'
    '"citacoes":[{"doc":"regulamento-v2.md","versao":"2.0","item":"7.2"}]}'
)
CAMPOS = {
    "id_resposta",
    "acao",
    "resposta",
    "citacoes",
    "data_referencia",
    "encaminhado",
    "protocolo",
    "codigo_acesso",
    "motivo_verificador",
    "modelo",
}


def test_pipeline_enriquece_a_citacao():
    r = responder(Q01, date(2026, 10, 28), FakeProvider(JSON_Q01))
    assert set(r) == CAMPOS
    assert r["acao"] == "responder" and r["encaminhado"] is False and r["motivo_verificador"] is None
    assert r["data_referencia"] == "2026-10-28" and r["modelo"] == "fake"
    (c,) = r["citacoes"]
    assert (c["doc"], c["versao"], c["item"], c["titulo"]) == ("regulamento-v2.md", "2.0", "7.2", "Resgate")
    assert c["documento"] == "Regulamento da Estrutura Horizonte — FICTÍCIO"
    assert "30 dias corridos" in c["trecho"]


def test_pipeline_bloqueia_citacao_inventada():
    inventada = JSON_Q01.replace('"7.2"', '"7.3"')
    r = responder(Q01, date(2026, 10, 28), FakeProvider(inventada))
    assert r["acao"] == "abster_e_encaminhar" and r["encaminhado"] is True
    assert r["citacoes"] == [] and r["motivo_verificador"].startswith("citação não recuperada")
    assert r["resposta"].startswith("Não consegui confirmar")


def test_pipeline_data_padrao_vem_da_configuracao(monkeypatch):
    import app.pipeline as pipeline

    monkeypatch.setattr(pipeline, "get_settings", lambda: Settings(data_referencia_padrao="2026-09-15"))
    r = responder("Qual o prazo mínimo para solicitar resgate?", None, FakeProvider("não é json"))
    assert r["data_referencia"] == "2026-09-15"
    assert r["motivo_verificador"].startswith("erro do LLM")


def test_data_padrao_sem_configuracao_e_hoje(monkeypatch):
    import app.pipeline as pipeline

    monkeypatch.setattr(pipeline, "get_settings", lambda: Settings())
    assert pipeline.data_padrao() == pipeline.hoje_em_sao_paulo()


@pytest.fixture
def cliente(monkeypatch):
    monkeypatch.setattr(main, "get_settings", lambda: Settings(llm_provider="fake"))
    monkeypatch.setattr(main, "create_provider", lambda settings: FakeProvider(JSON_Q01))
    return TestClient(main.app)


def test_endpoint_200_com_o_contrato_completo(cliente):
    r = cliente.post("/api/perguntar", json={"pergunta": f"  {Q01}  ", "data_referencia": "2026-10-28"})
    assert r.status_code == 200
    corpo = r.json()
    assert set(corpo) == CAMPOS
    assert corpo["acao"] == "responder" and corpo["data_referencia"] == "2026-10-28"
    assert set(corpo["citacoes"][0]) == {"doc", "versao", "item", "titulo", "documento", "trecho", "mudanca"}


@pytest.mark.parametrize(
    "corpo,trecho",
    [
        ({"pergunta": ""}, "Escreva uma pergunta"),
        ({"pergunta": "   \n "}, "Escreva uma pergunta"),
        ({"pergunta": "a" * 501}, "no máximo 500"),
        ({"pergunta": "ok", "data_referencia": "28/10/2026"}, "Data de referência inválida"),
        ({"pergunta": "ok", "data_referencia": "2026-02-30"}, "Data de referência inválida"),
        ({"pergunta": "ok", "data_referencia": "20261028"}, "Data de referência inválida"),
        ({}, "Requisição inválida"),
        ({"pergunta": 123}, "Requisição inválida"),
    ],
)
def test_endpoint_422_com_mensagem_em_portugues(cliente, corpo, trecho):
    r = cliente.post("/api/perguntar", json=corpo)
    assert r.status_code == 422
    assert trecho in r.json()["detail"]


def test_endpoint_aceita_exatamente_500_caracteres(cliente):
    assert cliente.post("/api/perguntar", json={"pergunta": "a" * 500}).status_code == 200


def test_endpoint_erro_de_configuracao_vira_503_sem_detalhes(monkeypatch):
    def quebra(settings):
        raise ValueError("Falta a variável GROQ_API_KEY (necessária para LLM_PROVIDER=groq).")

    monkeypatch.setattr(main, "get_settings", lambda: Settings(llm_provider="groq"))
    monkeypatch.setattr(main, "create_provider", quebra)
    r = TestClient(main.app).post("/api/perguntar", json={"pergunta": Q01})
    assert r.status_code == 503
    assert r.json() == {"detail": "A Lina está indisponível no momento. Tente de novo em instantes."}
    assert "GROQ" not in r.text


def test_endpoint_cria_um_provedor_por_requisicao(monkeypatch):
    criados = []

    def fabrica(settings):
        criados.append(FakeProvider(JSON_Q01))
        return criados[-1]

    monkeypatch.setattr(main, "get_settings", lambda: Settings(llm_provider="fake"))
    monkeypatch.setattr(main, "create_provider", fabrica)
    c = TestClient(main.app)
    c.post("/api/perguntar", json={"pergunta": Q01, "data_referencia": "2026-10-28"})
    c.post("/api/perguntar", json={"pergunta": Q01, "data_referencia": "2026-10-28"})
    assert len(criados) == 2 and criados[0] is not criados[1]


def test_cliente_nao_escolhe_a_base(cliente):
    r = cliente.post("/api/perguntar", json={"pergunta": Q01, "data_referencia": "2026-10-28", "base": "adversarial"})
    assert r.status_code == 200  # campo desconhecido é ignorado; a base é sempre a oficial


def test_recuperar_acrescenta_a_prioridade_documental_no_fim():
    from app.corpus import carregar_corpus
    from app.pipeline import recuperar

    cp = carregar_corpus("conflito-com-prioridade")
    res = recuperar(cp, "Comprei há 35 dias. Já posso pedir resgate?", date(2026, 10, 28))
    ids = [(r.item.arquivo, r.item.item_id) for r in res]
    assert ids[-1] == ("regulamento-v2.md", "9.1") and res[-1].score == 0.0
    assert ids.count(("regulamento-v2.md", "9.1")) == 1


def test_recuperar_nao_duplica_a_governanca_quando_a_busca_ja_trouxe():
    from app.corpus import carregar_corpus
    from app.pipeline import recuperar

    res = recuperar(carregar_corpus("oficial"), "O regulamento prevalece sobre a FAQ? Qual a prioridade documental?", date(2026, 10, 28))
    ids = [(r.item.arquivo, r.item.item_id) for r in res]
    assert ids.count(("regulamento-v2.md", "9.1")) == 1


def test_recuperar_em_setembro_nao_traz_o_9_1():
    from app.corpus import carregar_corpus
    from app.pipeline import recuperar

    res = recuperar(carregar_corpus("oficial"), "Comprei há 35 dias. Já posso pedir resgate?", date(2026, 9, 15))
    assert all(r.item.item_id != "9.1" for r in res)  # a v1 não tem o 9.1


def test_pipeline_envia_o_9_1_ao_llm_e_ao_verificador():
    fake = FakeProvider(JSON_Q01.replace('"7.2"', '"9.1"'))
    r = responder(Q01, date(2026, 10, 28), fake)
    assert 'item="9.1"' in fake.last_call["user"]
    assert r["acao"] == "responder" or r["motivo_verificador"]  # a citação 9.1 é aceita como recuperada
    assert r["motivo_verificador"] != "citação não recuperada: regulamento-v2.md v2.0 item 9.1"

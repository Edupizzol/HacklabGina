from datetime import date

import pytest
from fastapi.testclient import TestClient

import app.historico as historico
import app.main as main
from app.ratelimit import LimitadorJanela


@pytest.fixture
def cliente():
    return TestClient(main.app)


@pytest.mark.parametrize(
    ("data_str", "estados_esperados"),
    [
        ("2026-09-15", ["vigente", "futura", "futura"]),
        ("2026-11-15", ["anterior", "vigente", "futura"]),
        ("2027-01-10", ["anterior", "anterior", "vigente"]),
    ],
)
def test_historico_7_2_nas_tres_datas(cliente, data_str, estados_esperados):
    r = cliente.get("/api/historico", params={"doc": "regulamento-v2.md", "item": "7.2", "data": data_str})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["familia"] == "regulamento"
    assert corpo["item"] == "7.2"
    assert corpo["titulo"] == "Resgate"

    versoes = corpo["versoes"]
    assert [v["doc"] for v in versoes] == ["regulamento-v1.md", "regulamento-v2.md", "regulamento-v3.md"]
    assert [v["versao"] for v in versoes] == ["1.0", "2.0", "3.0"]
    assert [v["inicio"] for v in versoes] == ["2026-01-01", "2026-10-01", "2027-01-01"]
    assert [v["fim"] for v in versoes] == ["2026-09-30", "2026-12-31", None]
    assert [v["estado"] for v in versoes] == estados_esperados
    assert [v["mudou_numero"] for v in versoes] == [False, True, True]
    assert "60 dias corridos" in versoes[0]["texto"]
    assert "30 dias corridos" in versoes[1]["texto"]
    assert "15 dias corridos" in versoes[2]["texto"]
    for v in versoes:
        assert set(v) == {"doc", "versao", "inicio", "fim", "titulo", "texto", "estado", "mudou_numero"}


def test_item_1_1_mudou_so_redacao_tem_mudou_numero_false(cliente):
    r = cliente.get("/api/historico", params={"doc": "regulamento-v2.md", "item": "1.1", "data": "2026-11-15"})
    assert r.status_code == 200
    versoes = r.json()["versoes"]
    assert len(versoes) == 3
    assert [v["mudou_numero"] for v in versoes] == [False, False, False]


def test_faq_4_2_mudou_numero_true_na_v2(cliente):
    r = cliente.get("/api/historico", params={"doc": "faq-v1.md", "item": "4.2", "data": "2026-11-15"})
    assert r.status_code == 200
    versoes = r.json()["versoes"]
    assert [v["versao"] for v in versoes] == ["1.0", "2.0"]
    assert [v["estado"] for v in versoes] == ["vigente", "futura"]
    assert [v["mudou_numero"] for v in versoes] == [False, True]


def test_item_com_uma_unica_versao(cliente):
    r = cliente.get("/api/historico", params={"doc": "taxas-v1.md", "item": "2.1", "data": "2026-11-15"})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["familia"] == "taxas"
    assert len(corpo["versoes"]) == 1
    assert corpo["versoes"][0]["doc"] == "taxas-v1.md"
    assert corpo["versoes"][0]["estado"] == "vigente"
    assert corpo["versoes"][0]["mudou_numero"] is False
    assert corpo["versoes"][0]["fim"] is None


def test_aceita_familia_como_doc(cliente):
    r = cliente.get("/api/historico", params={"doc": "regulamento", "item": "7.2", "data": "2026-11-15"})
    assert r.status_code == 200
    assert r.json()["familia"] == "regulamento"
    assert len(r.json()["versoes"]) == 3


def test_sem_data_usa_data_padrao(cliente, monkeypatch):
    monkeypatch.setattr(historico, "data_padrao", lambda: date(2027, 2, 1))
    r = cliente.get("/api/historico", params={"doc": "regulamento-v2.md", "item": "7.2"})
    assert r.status_code == 200
    assert [v["estado"] for v in r.json()["versoes"]] == ["anterior", "anterior", "vigente"]


@pytest.mark.parametrize("data_invalida", ["2026-02-30", "15/11/2026", "2026-11", "", "hoje"])
def test_data_invalida_da_422(cliente, data_invalida):
    r = cliente.get("/api/historico", params={"doc": "regulamento-v2.md", "item": "7.2", "data": data_invalida})
    assert r.status_code == 422


@pytest.mark.parametrize(
    ("doc", "item"),
    [
        ("inexistente-v1.md", "1.1"),
        ("regulamento-v9.md", "7.2"),
        ("regulamento-v2.md", "9.9"),
        ("regulamento-v2.md", "4.2"),
        ("../regulamento-v2.md", "7.2"),
        ("../../data/docs/regulamento-v2.md", "7.2"),
        ("perguntas-gabarito.json", "Q01"),
        ("../gabarito/perguntas-gabarito.json", "7.2"),
        ("gabarito", "7.2"),
        ("adversarial", "7.2"),
        ("../adversarial/docs/regulamento-v2.md", "7.2"),
        ("atendimento-v1.md", "5.1"),  # cenário conflito-sem-prioridade
        ("guia-assessor-v1.md", "6.1"),  # cenário conflito-sem-prioridade
        ("conflito-com-prioridade", "4.4"),
        ("faq-v1.md", "4.4"),  # item só existe no cenário de conflito, não no corpus oficial
        ("", "7.2"),
        ("regulamento-v2.md", ""),
    ],
)
def test_fora_do_corpus_oficial_da_404(cliente, doc, item):
    r = cliente.get("/api/historico", params={"doc": doc, "item": item, "data": "2026-11-15"})
    assert r.status_code == 404
    assert r.json() == {"detail": "Item não encontrado."}


def test_rate_limit_vale_para_historico(cliente, monkeypatch):
    monkeypatch.setattr(main, "limitador", LimitadorJanela(2))
    params = {"doc": "regulamento-v2.md", "item": "7.2", "data": "2026-11-15"}
    codigos = [cliente.get("/api/historico", params=params).status_code for _ in range(3)]
    assert codigos == [200, 200, 429]

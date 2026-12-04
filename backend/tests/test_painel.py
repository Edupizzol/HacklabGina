import json

import pytest
from fastapi.testclient import TestClient

import app.armazenamento as armazenamento
import app.main as main
import app.painel as painel
from app.armazenamento import Memoria
from app.config import Settings
from app.llm import FakeProvider
from app.ratelimit import LimitadorJanela

PAINEL = "painel-de-teste-123"
AUTH = {"Authorization": f"Bearer {PAINEL}"}
IP = "203.0.113.77"

ABSTENCAO = '{"acao":"abster_e_encaminhar","resposta":"A base não contém regras de imposto de renda.","citacoes":[]}'
RESPOSTA = (
    '{"acao":"responder","resposta":"A taxa fixa é de US$ 10 por aquisição.",'
    '"citacoes":[{"doc":"taxas-v1.md","versao":"1.0","item":"2.1"}]}'
)


@pytest.fixture
def cliente(monkeypatch):
    monkeypatch.setattr(main, "get_settings", lambda: Settings(llm_provider="fake"))
    monkeypatch.setattr(painel, "get_settings", lambda: Settings(painel_token=PAINEL))
    monkeypatch.setattr(main, "create_provider", lambda s: FakeProvider(ABSTENCAO))
    return TestClient(main.app)


def perguntar(cliente, pergunta="Quanto vou pagar de imposto de renda?", provider=None, **cab):
    if provider is not None:
        main.create_provider = lambda s: provider
    return cliente.post("/api/perguntar", json={"pergunta": pergunta, "data_referencia": "2026-10-28"}, headers=cab)


# --- abstenção cria item na fila; responder não -------------------------------------------------------------------
def test_abstencao_cria_item_pendente_e_devolve_o_protocolo(cliente):
    r = perguntar(cliente)
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["acao"] == "abster_e_encaminhar" and corpo["encaminhado"] is True
    assert corpo["protocolo"].startswith("L-") and len(corpo["protocolo"]) == 8
    fila = armazenamento.obter_armazenamento().listar_fila()
    assert len(fila) == 1
    item = fila[0]
    assert item["id"] == corpo["protocolo"] and item["status"] == "pendente"
    assert item["pergunta"] == "Quanto vou pagar de imposto de renda?" and item["data_referencia"] == "2026-10-28"
    assert item["criado_em"]


def test_resposta_com_fonte_nao_cria_item_e_nao_tem_protocolo(cliente):
    r = perguntar(cliente, "Qual a taxa fixa de uma aquisição?", provider=FakeProvider(RESPOSTA))
    assert r.json()["acao"] == "responder" and r.json()["protocolo"] is None
    assert armazenamento.obter_armazenamento().listar_fila() == []
    assert len(armazenamento.obter_armazenamento().listar_log(10)) == 1  # mas entra no log


def test_bloqueio_do_verificador_tambem_vira_encaminhamento_com_o_motivo(cliente):
    inventada = RESPOSTA.replace('"2.1"', '"9.9"')
    r = perguntar(cliente, "Qual a taxa fixa de uma aquisição?", provider=FakeProvider(inventada))
    assert r.json()["acao"] == "abster_e_encaminhar" and r.json()["protocolo"]
    (item,) = armazenamento.obter_armazenamento().listar_fila()
    assert item["motivo_verificador"].startswith("citação não recuperada")


# --- o log ---------------------------------------------------------------------------------------------------------
def test_log_tem_os_campos_pedidos_e_nenhum_ip_ou_chave(cliente):
    perguntar(cliente, "Qual a taxa fixa de uma aquisição?", provider=FakeProvider(RESPOSTA), **{"X-Forwarded-For": IP})
    (registro,) = armazenamento.obter_armazenamento().listar_log(10)
    assert set(registro) == {
        "id_resposta", "quando", "pergunta", "data_referencia", "trechos", "acao", "citacoes", "motivo_verificador",
        "modelo", "latencia_s", "protocolo", "cache",
    }
    assert registro["acao"] == "responder" and registro["data_referencia"] == "2026-10-28"
    assert registro["citacoes"] == [{"doc": "taxas-v1.md", "versao": "1.0", "item": "2.1"}]
    assert "taxas-v1.md 2.1" in registro["trechos"] and isinstance(registro["latencia_s"], float)
    assert registro["modelo"] == "fake" and registro["quando"].endswith("+00:00")
    texto = json.dumps(registro)
    assert IP not in texto and "ip" not in {k.lower() for k in registro}
    assert PAINEL not in texto


def test_pergunta_e_truncada_em_500_caracteres_no_log(monkeypatch):
    from datetime import date

    from app.pipeline import responder

    responder("a" * 800, date(2026, 10, 28), FakeProvider(ABSTENCAO))
    (registro,) = armazenamento.obter_armazenamento().listar_log(10)
    assert len(registro["pergunta"]) == 500


# --- falha do armazenamento não derruba a resposta -------------------------------------------------------------
def test_falha_do_armazenamento_nao_quebra_o_perguntar(cliente, monkeypatch, caplog):
    class Quebrado(Memoria):
        def registrar_resposta(self, registro):
            raise OSError("detalhe-interno-sigiloso")

        def criar_encaminhamento(self, registro):
            raise OSError("detalhe-interno-sigiloso")

    monkeypatch.setattr(armazenamento, "_instancia", Quebrado())
    r = perguntar(cliente)
    assert r.status_code == 200
    assert r.json()["acao"] == "abster_e_encaminhar" and r.json()["protocolo"] is None
    assert "detalhe-interno" not in r.text and "detalhe-interno" not in caplog.text


# --- autenticação do painel --------------------------------------------------------------------------------------
@pytest.mark.parametrize("caminho", ["/api/painel/fila", "/api/painel/log"])
def test_sem_token_ou_token_errado_da_401(cliente, caminho):
    assert cliente.get(caminho).status_code == 401
    assert cliente.get(caminho, headers={"Authorization": "Bearer errado"}).status_code == 401
    assert cliente.get(caminho, headers={"Authorization": PAINEL}).status_code == 401  # sem "Bearer "
    assert cliente.get(caminho, headers={"Authorization": "Bearer "}).status_code == 401
    # cabeçalho com bytes não ASCII: compare_digest em bytes não pode levantar erro (continua 401)
    assert cliente.get(caminho, headers={"Authorization": "Bearer ação-não-ascii".encode("utf-8")}).status_code == 401


def test_post_responder_tambem_exige_token(cliente):
    id = perguntar(cliente).json()["protocolo"]
    assert cliente.post(f"/api/painel/fila/{id}/responder", json={"nota": "x"}).status_code == 401
    assert armazenamento.obter_armazenamento().listar_fila()[0]["status"] == "pendente"


def test_sem_painel_token_configurado_da_503(monkeypatch):
    monkeypatch.setattr(painel, "get_settings", lambda: Settings(painel_token=None))
    c = TestClient(main.app)
    for caminho in ("/api/painel/fila", "/api/painel/log"):
        r = c.get(caminho, headers=AUTH)
        assert r.status_code == 503 and "PAINEL_TOKEN" in r.json()["detail"]


def test_token_certo_da_200(cliente):
    r = cliente.get("/api/painel/fila", headers=AUTH)
    assert r.status_code == 200 and r.json() == {"pendentes": [], "respondidos": []}
    r = cliente.get("/api/painel/log", headers=AUTH)
    assert r.status_code == 200 and r.json() == {"limite": 50, "registros": []}


# --- fila e log pelo painel -------------------------------------------------------------------------------------
def test_responder_encaminhamento_muda_o_status_e_guarda_a_nota(cliente):
    id = perguntar(cliente).json()["protocolo"]
    pend = cliente.get("/api/painel/fila", headers=AUTH).json()
    assert [i["id"] for i in pend["pendentes"]] == [id] and pend["respondidos"] == []
    r = cliente.post(f"/api/painel/fila/{id}/responder", json={"nota": "  Orientei a consultar um contador.  "}, headers=AUTH)
    assert r.status_code == 200
    assert r.json()["status"] == "respondido" and r.json()["nota"] == "Orientei a consultar um contador."
    depois = cliente.get("/api/painel/fila", headers=AUTH).json()
    assert depois["pendentes"] == [] and [i["id"] for i in depois["respondidos"]] == [id]
    assert depois["respondidos"][0]["nota"] == "Orientei a consultar um contador." and depois["respondidos"][0]["respondido_em"]


def test_responder_valida_a_nota_e_o_protocolo(cliente):
    id = perguntar(cliente).json()["protocolo"]
    url = f"/api/painel/fila/{id}/responder"
    assert cliente.post(url, json={"nota": "   "}, headers=AUTH).status_code == 422
    assert cliente.post(url, json={"nota": "x" * 1001}, headers=AUTH).status_code == 422
    assert cliente.post(url, json={}, headers=AUTH).status_code == 422
    assert cliente.post("/api/painel/fila/L-000000/responder", json={"nota": "ok"}, headers=AUTH).status_code == 404
    assert cliente.post(url, json={"nota": "ok"}, headers=AUTH).status_code == 200
    assert cliente.post(url, json={"nota": "de novo"}, headers=AUTH).status_code == 409  # já respondido
    assert cliente.get("/api/painel/fila", headers=AUTH).json()["respondidos"][0]["nota"] == "ok"


def test_log_do_painel_respeita_o_limite_e_o_maximo(cliente):
    for _ in range(3):
        perguntar(cliente)
    assert len(cliente.get("/api/painel/log?limite=2", headers=AUTH).json()["registros"]) == 2
    r = cliente.get("/api/painel/log?limite=9999", headers=AUTH).json()
    assert r["limite"] == 200 and len(r["registros"]) == 3
    assert cliente.get("/api/painel/log?limite=0", headers=AUTH).json()["limite"] == 1
    assert cliente.get("/api/painel/log", headers=AUTH).json()["limite"] == 50


def test_falha_do_armazenamento_no_painel_vira_503_sem_detalhes(cliente, monkeypatch):
    class Quebrado(Memoria):
        def listar_fila(self):
            raise OSError("detalhe-interno-sigiloso")

    monkeypatch.setattr(armazenamento, "_instancia", Quebrado())
    r = cliente.get("/api/painel/fila", headers=AUTH)
    assert r.status_code == 503 and "detalhe-interno" not in r.text


# --- rate limit também vale para /api/painel/* e a página é servida ----------------------------------------------
def test_rate_limit_vale_para_o_painel(cliente, monkeypatch):
    monkeypatch.setattr(main, "limitador", LimitadorJanela(3))
    codigos = [cliente.get("/api/painel/log", headers=AUTH).status_code for _ in range(4)]
    assert codigos == [200, 200, 200, 429]
    assert cliente.get("/api/painel/log", headers={"Authorization": "Bearer errado"}).status_code == 429  # e conta tentativas erradas


def test_pagina_do_painel_e_servida_sem_token(cliente):
    r = cliente.get("/painel")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    assert "Área da equipe" in r.text and 'name="robots"' in r.text
    for caminho in ("/painel.js", "/painel.css", "/painel.html"):
        assert cliente.get(caminho).status_code == 200

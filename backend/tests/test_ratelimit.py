import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.config import Settings
from app.llm import FakeProvider
from app.ratelimit import LimitadorJanela, ip_do_cliente

PERGUNTA = {"pergunta": "Posso pedir resgate com 20 dias?", "data_referencia": "2026-10-28"}
MSG = "Muitas perguntas em pouco tempo. Aguarde um minuto e tente de novo."


class Relogio:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


@pytest.fixture
def relogio():
    return Relogio()


@pytest.fixture
def cliente(monkeypatch, relogio):
    monkeypatch.setattr(main, "limitador", LimitadorJanela(10, 60, relogio))
    monkeypatch.setattr(main, "get_settings", lambda: Settings(llm_provider="fake"))
    monkeypatch.setattr(main, "create_provider", lambda s: FakeProvider())
    return TestClient(main.app)


def test_a_11a_requisicao_em_60s_recebe_429(cliente):
    for i in range(10):
        assert cliente.post("/api/perguntar", json=PERGUNTA).status_code == 200, i
    r = cliente.post("/api/perguntar", json=PERGUNTA)
    assert r.status_code == 429
    assert r.json() == {"detail": MSG}
    assert 1 <= int(r.headers["retry-after"]) <= 60


def test_ips_diferentes_tem_contadores_separados(cliente):
    for _ in range(10):
        cliente.post("/api/perguntar", json=PERGUNTA, headers={"X-Forwarded-For": "1.1.1.1"})
    assert cliente.post("/api/perguntar", json=PERGUNTA, headers={"X-Forwarded-For": "1.1.1.1"}).status_code == 429
    assert cliente.post("/api/perguntar", json=PERGUNTA, headers={"X-Forwarded-For": "2.2.2.2"}).status_code == 200


def test_usa_o_primeiro_endereco_do_forwarded_for(cliente):
    for _ in range(10):
        cliente.post("/api/perguntar", json=PERGUNTA, headers={"X-Forwarded-For": "9.9.9.9, 10.0.0.1"})
    assert cliente.post("/api/perguntar", json=PERGUNTA, headers={"X-Forwarded-For": "9.9.9.9, 10.0.0.7"}).status_code == 429


def test_health_a_raiz_e_o_frontend_nunca_sao_limitados(cliente):
    for _ in range(30):
        assert cliente.get("/health").status_code == 200
        assert cliente.get("/").status_code == 200
        assert cliente.get("/styles.css").status_code == 200
    # e o limite da API não foi gasto por eles
    assert cliente.post("/api/perguntar", json=PERGUNTA).status_code == 200


def test_depois_de_60s_volta_a_liberar(cliente, relogio):
    for _ in range(10):
        cliente.post("/api/perguntar", json=PERGUNTA)
    assert cliente.post("/api/perguntar", json=PERGUNTA).status_code == 429
    relogio.t += 59
    assert cliente.post("/api/perguntar", json=PERGUNTA).status_code == 429
    relogio.t += 2
    assert cliente.post("/api/perguntar", json=PERGUNTA).status_code == 200


def test_requisicoes_invalidas_tambem_contam(cliente):
    for _ in range(10):
        assert cliente.post("/api/perguntar", json={"pergunta": ""}).status_code == 422
    assert cliente.post("/api/perguntar", json=PERGUNTA).status_code == 429


def test_janela_deslizante_libera_aos_poucos():
    t = Relogio()
    lim = LimitadorJanela(2, 60, t)
    assert lim.verificar("a") == (True, 0)
    t.t += 30
    assert lim.verificar("a") == (True, 0)
    ok, espera = lim.verificar("a")
    assert not ok and espera == 30  # o 1º acesso sai da janela em 30 s
    t.t += 31
    assert lim.verificar("a") == (True, 0)


def test_limite_zero_desliga():
    lim = LimitadorJanela(0)
    assert all(lim.verificar("a")[0] for _ in range(100))


def test_nao_guarda_ips_sem_limite_de_memoria(monkeypatch):
    import app.ratelimit as rl

    monkeypatch.setattr(rl, "MAX_CHAVES", 50)
    lim = LimitadorJanela(5, 60, Relogio())
    for i in range(500):
        lim.verificar(f"ip-{i}")
    assert len(lim._acessos) <= 51


def test_ip_do_cliente():
    assert ip_do_cliente("3.3.3.3, 10.0.0.1", "127.0.0.1") == "3.3.3.3"
    assert ip_do_cliente("  4.4.4.4 ", "127.0.0.1") == "4.4.4.4"
    assert ip_do_cliente(None, "127.0.0.1") == "127.0.0.1"
    assert ip_do_cliente("", None) == "desconhecido"


def test_limitador_padrao_le_a_configuracao(monkeypatch):
    monkeypatch.setattr(main, "limitador", None)
    monkeypatch.setattr(main, "get_settings", lambda: Settings(rate_limit_per_minute=7))
    assert main.obter_limitador().limite == 7

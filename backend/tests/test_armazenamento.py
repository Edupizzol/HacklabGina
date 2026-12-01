import json
import logging
import re

import pytest

import app.armazenamento as armazenamento
from app.armazenamento import Memoria, RedisRest, obter_armazenamento, registrar_interacao
from app.config import Settings, load_settings

URL = "https://redis-falso.example.test"
TOKEN = "token-secreto-de-teste-123"


class Resposta:
    def __init__(self, dados):
        self._bytes = json.dumps(dados).encode("utf-8")

    def read(self):
        return self._bytes

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def chamadas(monkeypatch):
    """Substitui urllib.request.urlopen: guarda (url, cabeçalhos, corpo, timeout) e devolve respostas programadas."""
    registro = {"chamadas": [], "respostas": []}

    def falso(req, timeout=None):
        registro["chamadas"].append(
            {"url": req.full_url, "metodo": req.get_method(), "cabecalhos": {k.lower(): v for k, v in req.header_items()},
             "corpo": json.loads(req.data.decode("utf-8")), "timeout": timeout}
        )
        return Resposta(registro["respostas"].pop(0))

    monkeypatch.setattr(armazenamento.urllib.request, "urlopen", falso)
    return registro


# --- RedisRest monta as requisições certas ---------------------------------------------------------------------
def test_registrar_resposta_faz_lpush_e_ltrim_em_um_pipeline(chamadas):
    chamadas["respostas"].append([{"result": 1}, {"result": "OK"}])
    RedisRest(URL, TOKEN).registrar_resposta({"pergunta": "Olá, ação", "acao": "responder"})
    (c,) = chamadas["chamadas"]
    assert c["url"] == URL + "/pipeline" and c["metodo"] == "POST" and c["timeout"] == 3
    assert c["cabecalhos"]["authorization"] == f"Bearer {TOKEN}"
    assert c["cabecalhos"]["content-type"] == "application/json"
    (lpush, ltrim) = c["corpo"]
    assert lpush[:2] == ["LPUSH", "lina:local:log"] and json.loads(lpush[2]) == {"pergunta": "Olá, ação", "acao": "responder"}
    assert ltrim == ["LTRIM", "lina:local:log", "0", "499"]


def test_listar_log_faz_lrange(chamadas):
    chamadas["respostas"].append({"result": [json.dumps({"acao": "responder"}), json.dumps({"acao": "abster_e_encaminhar"})]})
    log = RedisRest(URL, TOKEN).listar_log(2)
    assert [r["acao"] for r in log] == ["responder", "abster_e_encaminhar"]
    c = chamadas["chamadas"][0]
    assert c["url"] == URL and c["corpo"] == ["LRANGE", "lina:local:log", "0", "1"]


def test_criar_encaminhamento_usa_hsetnx_com_id_curto_e_legivel(chamadas):
    chamadas["respostas"].append({"result": 1})
    id = RedisRest(URL, TOKEN).criar_encaminhamento({"pergunta": "Imposto?", "data_referencia": "2026-10-28"})
    assert re.fullmatch(r"L-[0-9a-f]{6}", id)
    comando = chamadas["chamadas"][0]["corpo"]
    assert comando[:3] == ["HSETNX", "lina:local:fila", id]
    item = json.loads(comando[3])
    assert item["id"] == id and item["status"] == "pendente" and item["pergunta"] == "Imposto?" and item["criado_em"]


def test_criar_encaminhamento_tenta_outro_id_se_o_primeiro_ja_existe(chamadas):
    chamadas["respostas"] += [{"result": 0}, {"result": 1}]
    id = RedisRest(URL, TOKEN).criar_encaminhamento({"pergunta": "x"})
    ids = [c["corpo"][2] for c in chamadas["chamadas"]]
    assert len(ids) == 2 and ids[0] != ids[1] and ids[1] == id


def test_listar_fila_le_o_hgetall_em_pares(chamadas):
    a, b = {"id": "L-aaaaaa", "status": "pendente"}, {"id": "L-bbbbbb", "status": "respondido"}
    chamadas["respostas"].append({"result": ["L-aaaaaa", json.dumps(a), "L-bbbbbb", json.dumps(b)]})
    assert RedisRest(URL, TOKEN).listar_fila() == [a, b]
    assert chamadas["chamadas"][0]["corpo"] == ["HGETALL", "lina:local:fila"]


def test_responder_encaminhamento_faz_hget_e_hset(chamadas):
    item = {"id": "L-aaaaaa", "status": "pendente", "pergunta": "x"}
    chamadas["respostas"] += [{"result": json.dumps(item)}, {"result": 0}]
    novo = RedisRest(URL, TOKEN).responder_encaminhamento("L-aaaaaa", "Orientei a procurar o contador.")
    assert novo["status"] == "respondido" and novo["nota"] == "Orientei a procurar o contador." and novo["respondido_em"]
    hget, hset = (c["corpo"] for c in chamadas["chamadas"])
    assert hget == ["HGET", "lina:local:fila", "L-aaaaaa"]
    assert hset[:3] == ["HSET", "lina:local:fila", "L-aaaaaa"] and json.loads(hset[3])["status"] == "respondido"


def test_responder_encaminhamento_inexistente_devolve_none(chamadas):
    chamadas["respostas"].append({"result": None})
    assert RedisRest(URL, TOKEN).responder_encaminhamento("L-000000", "nota") is None
    assert len(chamadas["chamadas"]) == 1  # não tenta gravar


def test_erro_do_redis_vira_excecao(chamadas):
    chamadas["respostas"].append({"error": "ERR algo"})
    with pytest.raises(RuntimeError):
        RedisRest(URL, TOKEN).listar_fila()


# --- escolha do armazenamento e configuração -------------------------------------------------------------------
def test_sem_redis_configurado_usa_memoria_com_aviso(monkeypatch, caplog):
    monkeypatch.setattr(armazenamento, "_instancia", None)
    monkeypatch.setattr(armazenamento, "get_settings", lambda: Settings())
    with caplog.at_level(logging.WARNING, logger="app.armazenamento"):
        assert isinstance(obter_armazenamento(), Memoria)
    assert "Redis não configurado" in caplog.text


def test_com_redis_configurado_usa_redisrest(monkeypatch):
    monkeypatch.setattr(armazenamento, "_instancia", None)
    monkeypatch.setattr(armazenamento, "get_settings", lambda: Settings(redis_rest_url=URL, redis_rest_token=TOKEN))
    assert isinstance(obter_armazenamento(), RedisRest)


@pytest.mark.parametrize(
    "variaveis",
    [
        {"KV_REST_API_URL": URL, "KV_REST_API_TOKEN": TOKEN},
        {"UPSTASH_REDIS_REST_URL": URL, "UPSTASH_REDIS_REST_TOKEN": TOKEN},
    ],
)
def test_configuracao_aceita_os_dois_conjuntos_de_variaveis(monkeypatch, variaveis):
    for nome in ("KV_REST_API_URL", "KV_REST_API_TOKEN", "UPSTASH_REDIS_REST_URL", "UPSTASH_REDIS_REST_TOKEN", "PAINEL_TOKEN"):
        monkeypatch.delenv(nome, raising=False)
    for nome, valor in variaveis.items():
        monkeypatch.setenv(nome, valor)
    monkeypatch.setenv("PAINEL_TOKEN", "painel-de-teste")
    s = load_settings()
    assert (s.redis_rest_url, s.redis_rest_token, s.painel_token) == (URL, TOKEN, "painel-de-teste")
    assert TOKEN not in repr(s) and "painel-de-teste" not in repr(s)  # repr nunca mostra segredo


# --- Memoria --------------------------------------------------------------------------------------------------
def test_memoria_log_limitado_e_mais_recente_primeiro():
    m = Memoria()
    for i in range(armazenamento.LIMITE_LOG + 20):
        m.registrar_resposta({"n": i})
    todos = m.listar_log(1000)
    assert len(todos) == armazenamento.LIMITE_LOG and todos[0]["n"] == armazenamento.LIMITE_LOG + 19
    assert [r["n"] for r in m.listar_log(2)] == [armazenamento.LIMITE_LOG + 19, armazenamento.LIMITE_LOG + 18]


def test_memoria_fila_cria_responde_e_nao_responde_inexistente():
    m = Memoria()
    id = m.criar_encaminhamento({"pergunta": "x"})
    assert re.fullmatch(r"L-[0-9a-f]{6}", id)
    assert [i["status"] for i in m.listar_fila()] == ["pendente"]
    item = m.responder_encaminhamento(id, "feito")
    assert item["status"] == "respondido" and item["nota"] == "feito"
    assert m.listar_fila()[0]["status"] == "respondido"
    assert m.responder_encaminhamento("L-000000", "x") is None


# --- registrar_interacao nunca levanta --------------------------------------------------------------------------
class Quebrado:
    def registrar_resposta(self, registro):
        raise OSError("detalhe-interno-sigiloso https://x.example/?t=segredo")

    def criar_encaminhamento(self, registro):
        raise OSError("detalhe-interno-sigiloso")

    def listar_log(self, limite):
        raise OSError("x")

    def listar_fila(self):
        raise OSError("x")

    def responder_encaminhamento(self, id, nota):
        raise OSError("x")


def test_falha_do_armazenamento_nao_levanta_e_so_avisa_o_tipo_do_erro(monkeypatch, caplog):
    monkeypatch.setattr(armazenamento, "_instancia", Quebrado())
    with caplog.at_level(logging.WARNING, logger="app.armazenamento"):
        assert registrar_interacao({"pergunta": "x"}, encaminhar=True) is None
        assert registrar_interacao({"pergunta": "x"}, encaminhar=False) is None
    assert "OSError" in caplog.text
    assert "detalhe-interno" not in caplog.text and "segredo" not in caplog.text


def test_se_so_a_fila_falha_o_log_ainda_e_gravado(monkeypatch):
    m = Memoria()

    class FilaQuebrada(Memoria):
        def criar_encaminhamento(self, registro):
            raise OSError("x")

    q = FilaQuebrada()
    monkeypatch.setattr(armazenamento, "_instancia", q)
    assert registrar_interacao({"pergunta": "x"}, encaminhar=True) is None
    assert [r["pergunta"] for r in q.listar_log(10)] == ["x"] and q.listar_log(10)[0]["protocolo"] is None


# --- as chaves do Redis levam o ambiente no prefixo ----------------------------------------------------------------
@pytest.mark.parametrize(
    "ambiente,prefixo",
    [("production", "lina:production:"), ("preview", "lina:preview:"), ("development", "lina:development:"), (None, "lina:local:")],
)
def test_chaves_do_redis_levam_o_ambiente_no_prefixo(monkeypatch, chamadas, ambiente, prefixo):
    if ambiente:
        monkeypatch.setenv("VERCEL_ENV", ambiente)
    r = RedisRest(URL, TOKEN)
    assert armazenamento.prefixo_do_ambiente() == prefixo
    chamadas["respostas"] += [[{"result": 1}, {"result": "OK"}], {"result": 1}, {"result": ["x", "{}"]}, {"result": None}]
    r.registrar_resposta({"a": 1})
    r.criar_encaminhamento({"pergunta": "x"})
    r.listar_fila()
    r.responder_encaminhamento("L-000000", "nota")
    (pipeline, hsetnx, hgetall, hget) = (c["corpo"] for c in chamadas["chamadas"])
    assert pipeline[0][1] == pipeline[1][1] == prefixo + "log"
    assert hsetnx[1] == hgetall[1] == hget[1] == prefixo + "fila"


def test_production_e_preview_nao_compartilham_chaves(monkeypatch):
    monkeypatch.setenv("VERCEL_ENV", "production")
    prod = RedisRest(URL, TOKEN)
    monkeypatch.setenv("VERCEL_ENV", "preview")
    prev = RedisRest(URL, TOKEN)
    assert {prod._chave_log, prod._chave_fila}.isdisjoint({prev._chave_log, prev._chave_fila})

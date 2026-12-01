import json
import re

import pytest
from fastapi.testclient import TestClient

import app.armazenamento as armazenamento
import app.main as main
import app.painel as painel
from app.armazenamento import Memoria, RedisRest, hash_codigo_acesso
from app.config import Settings
from app.llm import FakeProvider
from app.protocolo import MENSAGEM_NAO_ENCONTRADO
from app.ratelimit import LimitadorJanela
from app.seguranca import MENSAGEM_BLOQUEIO, MonitorSeguranca

PAINEL = "painel-de-teste-123"
AUTH = {"Authorization": f"Bearer {PAINEL}"}
URL_REDIS = "https://redis-falso.example.test"
TOKEN_REDIS = "token-redis-secreto-123"

ABSTENCAO = '{"acao":"abster_e_encaminhar","resposta":"A base não contém regras de imposto de renda.","citacoes":[]}'
RESPOSTA = (
    '{"acao":"responder","resposta":"A taxa fixa é de US$ 10 por aquisição.",'
    '"citacoes":[{"doc":"taxas-v1.md","versao":"1.0","item":"2.1"}]}'
)


class Relogio:
    def __init__(self, t: float = 1000.0):
        self.t = t

    def __call__(self) -> float:
        return self.t


class FakeUpstash:
    """Simula o backend REST da Upstash (HSETNX, HSET, HGET, HGETALL, LPUSH, LTRIM, LRANGE, SET, GET)."""

    def __init__(self) -> None:
        self.hashes: dict[str, dict[str, str]] = {}
        self.listas: dict[str, list[str]] = {}
        self.chaves: dict[str, str] = {}
        self.ttls: dict[str, int] = {}
        self.comandos: list[list[str]] = []

    def executar(self, cmd: list[str]):
        self.comandos.append(cmd)
        op = cmd[0].upper()
        if op == "HSETNX":
            _, chave, campo, valor = cmd
            h = self.hashes.setdefault(chave, {})
            if campo in h:
                return 0
            h[campo] = valor
            return 1
        if op == "HSET":
            _, chave, campo, valor = cmd
            self.hashes.setdefault(chave, {})[campo] = valor
            return 1
        if op == "HGET":
            _, chave, campo = cmd
            return self.hashes.get(chave, {}).get(campo)
        if op == "HGETALL":
            _, chave = cmd
            plano = []
            for k, v in self.hashes.get(chave, {}).items():
                plano.extend([k, v])
            return plano
        if op == "LPUSH":
            _, chave, valor = cmd
            self.listas.setdefault(chave, []).insert(0, valor)
            return len(self.listas[chave])
        if op == "LTRIM":
            _, chave, inicio, fim = cmd
            lst = self.listas.get(chave, [])
            self.listas[chave] = lst[int(inicio) : int(fim) + 1]
            return "OK"
        if op == "LRANGE":
            _, chave, inicio, fim = cmd
            return self.listas.get(chave, [])[int(inicio) : int(fim) + 1]
        if op == "SET":
            chave, valor = cmd[1], cmd[2]
            opcoes = [x.upper() for x in cmd[3:]]
            if "NX" in opcoes and chave in self.chaves:
                return None
            self.chaves[chave] = valor
            if "EX" in opcoes:
                idx = opcoes.index("EX")
                self.ttls[chave] = int(cmd[3 + idx + 1])
            return "OK"
        if op == "GET":
            return self.chaves.get(cmd[1])
        raise AssertionError(f"Comando Redis não simulado: {cmd}")


def instalar_redis_falso(monkeypatch) -> tuple[RedisRest, FakeUpstash]:
    servidor = FakeUpstash()

    class Resp:
        def __init__(self, dados):
            self._b = json.dumps(dados).encode("utf-8")

        def read(self):
            return self._b

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def urlopen_falso(req, timeout=None):
        corpo = json.loads(req.data.decode("utf-8"))
        if req.full_url.endswith("/pipeline"):
            return Resp([{"result": servidor.executar(c)} for c in corpo])
        return Resp({"result": servidor.executar(corpo)})

    monkeypatch.setattr(armazenamento.urllib.request, "urlopen", urlopen_falso)
    redis = RedisRest(URL_REDIS, TOKEN_REDIS)
    monkeypatch.setattr(armazenamento, "_instancia", redis)
    return redis, servidor


@pytest.fixture
def relogio():
    return Relogio()


@pytest.fixture
def cliente(monkeypatch, relogio):
    monkeypatch.setattr(main, "get_settings", lambda: Settings(llm_provider="fake"))
    monkeypatch.setattr(painel, "get_settings", lambda: Settings(painel_token=PAINEL))
    monkeypatch.setattr(main, "create_provider", lambda s: FakeProvider(ABSTENCAO))
    monkeypatch.setattr(main, "monitor_seguranca", MonitorSeguranca(5, 20, 300, 900, relogio))
    return TestClient(main.app)


def perguntar(cliente, pergunta="Quanto vou pagar de imposto de renda?", provider=None):
    if provider is not None:
        main.create_provider = lambda s: provider
    return cliente.post("/api/perguntar", json={"pergunta": pergunta, "data_referencia": "2026-10-28"})


# --- Ciclo completo e contrato da resposta ----------------------------------------------------------------------
@pytest.mark.parametrize("backend", ["memoria", "upstash"])
def test_ciclo_completo_protocolo_memoria_e_upstash(cliente, monkeypatch, backend):
    if backend == "upstash":
        instalar_redis_falso(monkeypatch)

    pergunta_secreta = "Minha pergunta particular sobre imposto de renda em 2026"
    r = perguntar(cliente, pergunta=pergunta_secreta)
    assert r.status_code == 200
    dados = r.json()
    assert dados["acao"] == "abster_e_encaminhar"
    assert re.fullmatch(r"[0-9a-f]{32}", dados["id_resposta"])
    protocolo = dados["protocolo"]
    codigo = dados["codigo_acesso"]
    assert re.fullmatch(r"L-[0-9a-f]{6}", protocolo)
    assert isinstance(codigo, str) and len(codigo) >= 10

    # No armazenamento fica só o hash SHA-256, nunca o código em claro
    arm = armazenamento.obter_armazenamento()
    bruto = arm.obter_encaminhamento(protocolo)
    assert bruto["codigo_hash"] == hash_codigo_acesso(codigo)
    assert codigo not in json.dumps(bruto)
    assert codigo not in json.dumps(arm.listar_log(10))

    # Consulta antes da resposta do humano: pendente, sem vazar pergunta nem trechos
    c1 = cliente.get(f"/api/protocolo/{protocolo}", headers={"X-Codigo-Acesso": codigo})
    assert c1.status_code == 200
    b1 = c1.json()
    assert set(b1) == {"protocolo", "status", "criado_em", "respondido_em", "resposta_humana"}
    assert b1["protocolo"] == protocolo
    assert b1["status"] == "pendente"
    assert b1["criado_em"] and b1["respondido_em"] is None and b1["resposta_humana"] is None
    assert pergunta_secreta not in c1.text and "imposto de renda" not in c1.text

    # Painel lista a fila e responde SEM expor codigo_hash
    fila = cliente.get("/api/painel/fila", headers=AUTH)
    assert fila.status_code == 200
    assert "codigo_hash" not in fila.text
    assert [i["id"] for i in fila.json()["pendentes"]] == [protocolo]

    resp_humana = cliente.post(
        f"/api/painel/fila/{protocolo}/responder",
        json={"nota": "Consulte um contador para regras de IR."},
        headers=AUTH,
    )
    assert resp_humana.status_code == 200
    assert "codigo_hash" not in resp_humana.json()

    fila_depois = cliente.get("/api/painel/fila", headers=AUTH)
    assert fila_depois.status_code == 200
    assert "codigo_hash" not in fila_depois.text

    # Consulta depois da resposta do humano: mostra status respondido e a nota, ainda sem vazar a pergunta
    c2 = cliente.get(f"/api/protocolo/{protocolo}", headers={"X-Codigo-Acesso": codigo})
    assert c2.status_code == 200
    b2 = c2.json()
    assert set(b2) == {"protocolo", "status", "criado_em", "respondido_em", "resposta_humana"}
    assert b2["protocolo"] == protocolo
    assert b2["status"] == "respondido"
    assert b2["criado_em"] == b1["criado_em"]
    assert b2["respondido_em"] is not None
    assert b2["resposta_humana"] == "Consulte um contador para regras de IR."
    assert pergunta_secreta not in c2.text


def test_responder_com_fonte_nao_emite_codigo_acesso_mas_emite_id_resposta(cliente):
    r = perguntar(cliente, "Qual a taxa fixa de uma aquisição?", provider=FakeProvider(RESPOSTA))
    assert r.status_code == 200
    corpo = r.json()
    assert re.fullmatch(r"[0-9a-f]{32}", corpo["id_resposta"])
    assert corpo["protocolo"] is None
    assert corpo["codigo_acesso"] is None


def test_falha_da_fila_nao_emite_codigo_acesso_nem_derruba_perguntar(cliente, monkeypatch):
    class FilaQuebrada(Memoria):
        def criar_encaminhamento(self, registro):
            raise OSError("erro-interno-secreto")

    monkeypatch.setattr(armazenamento, "_instancia", FilaQuebrada())
    r = perguntar(cliente)
    assert r.status_code == 200
    corpo = r.json()
    assert re.fullmatch(r"[0-9a-f]{32}", corpo["id_resposta"])
    assert corpo["protocolo"] is None
    assert corpo["codigo_acesso"] is None


# --- 404 uniforme para inexistente, código errado, código ausente e item antigo sem código ----------------------
def test_404_identico_para_inexistente_codigo_errado_ausente_e_item_antigo(cliente):
    dados = perguntar(cliente).json()
    protocolo = dados["protocolo"]

    # Item antigo gravado diretamente sem codigo_hash
    antigo = armazenamento.obter_armazenamento().criar_encaminhamento({"pergunta": "antiga"})

    r_inexistente = cliente.get("/api/protocolo/L-000000", headers={"X-Codigo-Acesso": "qualquer", "X-Forwarded-For": "10.0.0.1"})
    r_errado = cliente.get(f"/api/protocolo/{protocolo}", headers={"X-Codigo-Acesso": "codigo-errado", "X-Forwarded-For": "10.0.0.2"})
    r_ausente = cliente.get(f"/api/protocolo/{protocolo}", headers={"X-Forwarded-For": "10.0.0.3"})
    r_vazio = cliente.get(f"/api/protocolo/{protocolo}", headers={"X-Codigo-Acesso": "   ", "X-Forwarded-For": "10.0.0.4"})
    r_antigo = cliente.get(f"/api/protocolo/{antigo}", headers={"X-Codigo-Acesso": "qualquer", "X-Forwarded-For": "10.0.0.5"})

    esperado = {"detail": MENSAGEM_NAO_ENCONTRADO}
    for r in (r_inexistente, r_errado, r_ausente, r_vazio, r_antigo):
        assert r.status_code == 404
        assert r.json() == esperado


# --- Força bruta: 6 falhas seguidas dão 429 e registram forca_bruta + bloqueio_ip -------------------------------
def test_forca_bruta_na_consulta_bloqueia_na_sexta_falha(cliente, relogio):
    dados = perguntar(cliente).json()
    protocolo, codigo = dados["protocolo"], dados["codigo_acesso"]
    ip = "203.0.113.60"
    cab_errado = {"X-Codigo-Acesso": "palpite-errado-segredo", "X-Forwarded-For": ip}
    cab_certo = {"X-Codigo-Acesso": codigo, "X-Forwarded-For": ip}

    # Primeiras 5 falhas: 404
    for _ in range(5):
        r = cliente.get(f"/api/protocolo/{protocolo}", headers=cab_errado)
        assert r.status_code == 404 and r.json() == {"detail": MENSAGEM_NAO_ENCONTRADO}
    assert armazenamento.obter_armazenamento().listar_eventos_seguranca(20) == []

    # 6ª falha (> 5): 429 + eventos forca_bruta e bloqueio_ip
    r6 = cliente.get(f"/api/protocolo/{protocolo}", headers=cab_errado)
    assert r6.status_code == 429
    assert r6.json() == {"detail": MENSAGEM_BLOQUEIO}
    assert int(r6.headers["retry-after"]) == 900

    eventos = armazenamento.obter_armazenamento().listar_eventos_seguranca(20)
    assert [e["tipo"] for e in eventos] == ["bloqueio_ip", "forca_bruta"]
    assert "palpite-errado-segredo" not in json.dumps(eventos)

    # IP bloqueado recebe 429 mesmo acertando o código (e em outras rotas /api/*)
    assert cliente.get(f"/api/protocolo/{protocolo}", headers=cab_certo).status_code == 429
    assert cliente.get("/api/painel/fila", headers={**AUTH, "X-Forwarded-For": ip}).status_code == 429

    # Outro IP continua conseguindo consultar normalmente
    outro = cliente.get(f"/api/protocolo/{protocolo}", headers={"X-Codigo-Acesso": codigo, "X-Forwarded-For": "203.0.113.61"})
    assert outro.status_code == 200 and outro.json()["protocolo"] == protocolo

    # Depois do tempo de bloqueio, o IP volta a funcionar
    relogio.t += 901
    assert cliente.get(f"/api/protocolo/{protocolo}", headers=cab_certo).status_code == 200


def test_consulta_protocolo_respeita_rate_limit_e_trata_falha_armazenamento(cliente, monkeypatch):
    dados = perguntar(cliente).json()
    protocolo, codigo = dados["protocolo"], dados["codigo_acesso"]

    monkeypatch.setattr(main, "limitador", LimitadorJanela(2))
    assert cliente.get(f"/api/protocolo/{protocolo}", headers={"X-Codigo-Acesso": codigo}).status_code == 200
    assert cliente.get(f"/api/protocolo/{protocolo}", headers={"X-Codigo-Acesso": codigo}).status_code == 200
    assert cliente.get(f"/api/protocolo/{protocolo}", headers={"X-Codigo-Acesso": codigo}).status_code == 429

    monkeypatch.setattr(main, "limitador", LimitadorJanela(0))

    class Quebrado(Memoria):
        def obter_encaminhamento(self, id):
            raise OSError("segredo-interno-redis")

    monkeypatch.setattr(armazenamento, "_instancia", Quebrado())
    r = cliente.get(f"/api/protocolo/{protocolo}", headers={"X-Codigo-Acesso": codigo})
    assert r.status_code == 503 and "segredo-interno-redis" not in r.text

"""X8: rate limit e bloqueios globais no Redis da Upstash, com fallback para a memória.

O Redis é um fake em memória que imita a API REST da Upstash (POST na URL e em /pipeline), trocado no
`urllib.request.urlopen` do `armazenamento`: o caminho testado é o mesmo `RedisRest` da produção.
"""
import json
import logging
import socket

import pytest
from fastapi.testclient import TestClient

import app.armazenamento as armazenamento
import app.main as main
import app.painel as painel
import app.ratelimit as ratelimit
from app.armazenamento import RedisRest
from app.config import Settings, load_settings
from app.llm import FakeProvider
from app.ratelimit import (
    INTERVALO_AVISO_S,
    PAUSA_APOS_FALHA_S,
    ContadoresRedis,
    LimitadorJanela,
    criar_contadores_globais,
)
from app.seguranca import MENSAGEM_BLOQUEIO, MonitorSeguranca

URL = "https://redis-falso.example.test"
TOKEN = "token-redis-secreto-789"
PAINEL_TOKEN = "segredo-painel-x8-123"
PERGUNTA = {"pergunta": "Posso pedir resgate com 20 dias?", "data_referencia": "2026-10-28"}
PREFIXO = "lina:local:"


class Relogio:
    def __init__(self, t: float = 1_000_020.0):  # 1_000_020 // 60 = 16667 (início da janela em 1_000_020)
        self.t = t

    def __call__(self) -> float:
        return self.t


class UpstashFalso:
    """Redis em memória com os comandos usados (SET [EX] [NX], INCR, PTTL, DEL, GET), servido como a API REST."""

    def __init__(self, relogio: Relogio):
        self.relogio = relogio
        self.dados: dict[str, tuple[str, float | None]] = {}  # chave -> (valor, expira_em)
        self.chamadas: list[dict] = []
        self.falha: Exception | None = None

    def _vivo(self, chave):
        item = self.dados.get(chave)
        if item and item[1] is not None and item[1] <= self.relogio():
            del self.dados[chave]
            return None
        return item

    def executar(self, cmd: list[str]):
        op = cmd[0].upper()
        if op == "SET":
            chave, valor, resto = cmd[1], cmd[2], [c.upper() for c in cmd[3:]]
            if "NX" in resto and self._vivo(chave):
                return None
            expira = self.relogio() + int(cmd[3 + resto.index("EX") + 1]) if "EX" in resto else None
            self.dados[chave] = (valor, expira)
            return "OK"
        if op == "INCR":
            item = self._vivo(cmd[1])
            novo = int(item[0]) + 1 if item else 1
            self.dados[cmd[1]] = (str(novo), item[1] if item else None)
            return novo
        if op == "PTTL":
            item = self._vivo(cmd[1])
            if not item:
                return -2
            return -1 if item[1] is None else int((item[1] - self.relogio()) * 1000)
        if op == "DEL":
            return sum(1 for c in cmd[1:] if self.dados.pop(c, None) is not None)
        if op == "GET":
            item = self._vivo(cmd[1])
            return item[0] if item else None
        raise AssertionError(f"comando não suportado no fake: {op}")

    def urlopen(self, req, timeout=None):
        corpo = json.loads(req.data.decode("utf-8"))
        self.chamadas.append({"url": req.full_url, "corpo": corpo, "timeout": timeout})
        assert req.headers["Authorization"] == f"Bearer {TOKEN}"
        if self.falha is not None:
            raise self.falha
        if req.full_url.endswith("/pipeline"):
            dados = [{"result": self.executar(c)} for c in corpo]
        else:
            dados = {"result": self.executar(corpo)}
        return _Resp(dados)


class _Resp:
    def __init__(self, dados):
        self._b = json.dumps(dados).encode("utf-8")

    def read(self):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def relogio():
    return Relogio()


@pytest.fixture
def redis(monkeypatch, relogio):
    falso = UpstashFalso(relogio)
    monkeypatch.setattr(armazenamento.urllib.request, "urlopen", falso.urlopen)
    monkeypatch.delenv("VERCEL_ENV", raising=False)
    return falso


def contadores(relogio, relogio_local=None):
    """Uma "instância": cliente REST próprio, mesmo Redis."""
    return ContadoresRedis(RedisRest(URL, TOKEN, timeout=1.0), PREFIXO, relogio, relogio_local or relogio)


def instancia(relogio, limite=10, janela=60.0, **kw):
    monitor = MonitorSeguranca(5, 20, 300, 900, relogio, contadores=contadores(relogio, **kw))
    return monitor, LimitadorJanela(limite, janela, relogio)


# --- Limite compartilhado entre instâncias -------------------------------------------------------------------------
def test_duas_instancias_compartilham_o_rate_limit(redis, relogio):
    (m1, l1), (m2, l2) = instancia(relogio), instancia(relogio)
    for i in range(10):
        m, l = (m1, l1) if i % 2 else (m2, l2)
        assert m.verificar_api("1.1.1.1", l) == (False, 0, True, 0), i
    bloqueado, _, permitido, espera = m1.verificar_api("1.1.1.1", l1)
    assert not bloqueado and not permitido and espera == 60  # janela fixa: libera no início da próxima
    assert m2.verificar_api("1.1.1.1", l2)[2] is False
    assert m2.verificar_api("2.2.2.2", l2)[2] is True  # outro IP, outro contador
    # nenhuma instância contou na memória: tudo foi ao Redis
    assert l1._acessos == {} and l2._acessos == {}
    chave = f"{PREFIXO}rl:1.1.1.1:{int(relogio.t // 60)}"
    assert redis.dados[chave][0] == "12" and redis.dados[chave][1] == relogio.t + 60


def test_janela_fixa_libera_na_proxima_janela(redis, relogio):
    m, l = instancia(relogio, limite=2)
    assert m.verificar_api("a", l)[2] and m.verificar_api("a", l)[2]
    relogio.t += 30
    _, _, permitido, espera = m.verificar_api("a", l)
    assert not permitido and espera == 30
    relogio.t += 30
    assert m.verificar_api("a", l)[2] is True


def test_evento_de_rate_limit_sai_uma_vez_entre_instancias(redis, relogio):
    (m1, _), (m2, _) = instancia(relogio), instancia(relogio)
    assert m1.deve_registrar_rate_limit("1.1.1.1", 60) is True
    assert m2.deve_registrar_rate_limit("1.1.1.1", 60) is False
    relogio.t += 61
    assert m2.deve_registrar_rate_limit("1.1.1.1", 60) is True


# --- Força bruta, rajada de 404 e bloqueio --------------------------------------------------------------------------
def test_forca_bruta_somada_entre_instancias_e_bloqueio_global(redis, relogio):
    (m1, l1), (m2, _) = instancia(relogio), instancia(relogio)
    for i in range(5):
        assert (m1 if i % 2 else m2).registrar_401("6.6.6.6") == (False, 0, i + 1)
    bloqueou, espera, contagem = m1.registrar_401("6.6.6.6")  # 6ª falha, somando as duas instâncias
    assert (bloqueou, espera, contagem) == (True, 900, 6)
    assert f"{PREFIXO}401:6.6.6.6" not in redis.dados  # contador zerado ao bloquear
    assert m2.registrar_401("6.6.6.6") == (False, 0, 0)  # já bloqueado: sem novo evento
    assert m2.esta_bloqueado("6.6.6.6") == (True, 900)
    assert m2.verificar_api("6.6.6.6", l1)[:2] == (True, 900)


def test_bloqueio_criado_uma_vez_quando_duas_instancias_passam_do_limite(redis, relogio):
    (m1, _), (m2, _) = instancia(relogio), instancia(relogio)
    c1, c2 = m1.contadores, m2.contadores
    # as duas leem contagem > limite antes de alguém bloquear: só a que cria o bloqueio (SET NX) avisa
    redis.dados[f"{PREFIXO}404:7.7.7.7"] = ("20", relogio.t + 300)
    assert c1.registrar_falha("404", "7.7.7.7", 20, 300, 900)[0] is True
    redis.dados[f"{PREFIXO}404:7.7.7.7"] = ("20", relogio.t + 300)
    pttl_original = redis.executar

    def sem_bloqueio_no_pttl(cmd):  # simula a corrida: a 2ª leu o PTTL antes do SET NX da 1ª
        return -2 if cmd[0] == "PTTL" else pttl_original(cmd)

    redis.executar = sem_bloqueio_no_pttl
    assert c2.registrar_falha("404", "7.7.7.7", 20, 300, 900) == (False, 900, 21)


def test_rajada_de_404_e_o_bloqueio_expira(redis, relogio):
    m, l = instancia(relogio)
    for _ in range(20):
        assert m.registrar_404("8.8.8.8")[0] is False
    assert m.registrar_404("8.8.8.8")[:2] == (True, 900)
    relogio.t += 899
    assert m.esta_bloqueado("8.8.8.8") == (True, 1)
    relogio.t += 2
    assert m.esta_bloqueado("8.8.8.8") == (False, 0)
    assert m.verificar_api("8.8.8.8", l) == (False, 0, True, 0)
    assert m.registrar_404("8.8.8.8") == (False, 0, 1)  # contagem recomeça


def test_contador_de_falhas_usa_janela_fixa_a_partir_da_primeira(redis, relogio):
    m, _ = instancia(relogio)
    for _ in range(5):
        m.registrar_401("9.9.9.9")
    relogio.t += 301  # a janela de 300 s da 1ª falha passou: contador expira
    assert m.registrar_401("9.9.9.9") == (False, 0, 1)


# --- Uma ida ao Redis por requisição comum --------------------------------------------------------------------------
@pytest.fixture
def app_global(monkeypatch, redis, relogio):
    """App com o monitor ligado ao Redis fake (como em produção com KV_REST_API_*)."""
    monkeypatch.setattr(main, "get_settings", lambda: Settings(llm_provider="fake"))
    monkeypatch.setattr(painel, "get_settings", lambda: Settings(painel_token=PAINEL_TOKEN))
    monkeypatch.setattr(main, "create_provider", lambda s: FakeProvider())
    monitor, lim = instancia(relogio)
    monkeypatch.setattr(main, "monitor_seguranca", monitor)
    monkeypatch.setattr(main, "limitador", lim)
    return TestClient(main.app)


def test_uma_ida_ao_redis_por_pergunta_comum(app_global, redis):
    assert app_global.post("/api/perguntar", json=PERGUNTA).status_code == 200
    (chamada,) = redis.chamadas
    assert chamada["url"] == URL + "/pipeline" and chamada["timeout"] == 1.0
    assert [c[0] for c in chamada["corpo"]] == ["PTTL", "SET", "INCR"]
    assert len(chamada["corpo"]) == 3  # comandos Upstash por pergunta (o log de respostas é à parte)


def test_raiz_frontend_e_health_nao_vao_ao_redis(app_global, redis):
    for rota in ("/", "/health", "/styles.css"):
        assert app_global.get(rota).status_code == 200
    assert redis.chamadas == []


def test_duas_instancias_pelo_app_compartilham_o_limite(app_global, monkeypatch, redis, relogio):
    outra = instancia(relogio)
    cab = {"X-Forwarded-For": "4.4.4.4"}
    for i in range(10):
        if i == 5:  # metade das requisições cai em outra instância (outro processo, mesmo Redis)
            monkeypatch.setattr(main, "monitor_seguranca", outra[0])
            monkeypatch.setattr(main, "limitador", outra[1])
        assert app_global.post("/api/perguntar", json=PERGUNTA, headers=cab).status_code == 200, i
    r = app_global.post("/api/perguntar", json=PERGUNTA, headers=cab)
    assert r.status_code == 429 and int(r.headers["retry-after"]) == 60


def test_forca_bruta_pelo_app_bloqueia_em_todas_as_instancias(app_global, monkeypatch, redis, relogio):
    errado = {"Authorization": "Bearer errado", "X-Forwarded-For": "5.5.5.5"}
    for _ in range(5):
        assert app_global.get("/api/painel/fila", headers=errado).status_code == 401
    outra = instancia(relogio)
    monkeypatch.setattr(main, "monitor_seguranca", outra[0])
    monkeypatch.setattr(main, "limitador", outra[1])
    r = app_global.get("/api/painel/fila", headers=errado)
    assert r.status_code == 429 and r.json() == {"detail": MENSAGEM_BLOQUEIO}
    assert app_global.post("/api/perguntar", json=PERGUNTA, headers={"X-Forwarded-For": "5.5.5.5"}).status_code == 429


# --- Fallback: Redis com falha ou timeout cai para a memória --------------------------------------------------------
@pytest.mark.parametrize("erro", [socket.timeout("timed out"), OSError("conexão recusada"), ValueError("json ruim")])
def test_falha_do_redis_cai_para_a_memoria_sem_derrubar(app_global, redis, erro, caplog):
    redis.falha = erro
    with caplog.at_level(logging.WARNING, logger="app.ratelimit"):
        for i in range(10):
            assert app_global.post("/api/perguntar", json=PERGUNTA).status_code == 200, i
        r = app_global.post("/api/perguntar", json=PERGUNTA)
    assert r.status_code == 429  # o limite continua valendo, pela memória
    avisos = [m for m in caplog.messages if "Redis indisponível" in m]
    assert len(avisos) == 1  # um aviso, não um por requisição
    assert TOKEN not in caplog.text and URL not in caplog.text
    assert len(redis.chamadas) == 1  # depois da falha, pausa: não paga o timeout a cada requisição


def test_resposta_de_erro_do_redis_tambem_cai_para_a_memoria(monkeypatch, relogio):
    def urlopen_com_erro(req, timeout=None):
        return _Resp([{"error": "ERR syntax"}, {"result": "OK"}, {"result": 1}])

    monkeypatch.setattr(armazenamento.urllib.request, "urlopen", urlopen_com_erro)
    m, l = instancia(relogio)
    assert m.verificar_api("x", l) == (False, 0, True, 0)
    assert len(l._acessos["x"]) == 1  # contou na memória


def test_pausa_apos_falha_e_aviso_no_maximo_por_minuto(redis, relogio, caplog):
    local = Relogio(0.0)
    m, l = instancia(relogio, relogio_local=local)
    redis.falha = OSError("fora do ar")
    with caplog.at_level(logging.WARNING, logger="app.ratelimit"):
        m.verificar_api("a", l)
        local.t += PAUSA_APOS_FALHA_S - 1
        m.registrar_404("a")  # ainda em pausa: nem tenta
        assert len(redis.chamadas) == 1
        local.t += 2  # pausa acabou: tenta de novo, falha, mas o aviso ainda não pode repetir
        m.esta_bloqueado("a")
        assert len(redis.chamadas) == 2
        assert sum("Redis indisponível" in x for x in caplog.messages) == 1
        local.t += INTERVALO_AVISO_S
        m.esta_bloqueado("a")
        assert sum("Redis indisponível" in x for x in caplog.messages) == 2
    redis.falha = None
    local.t += PAUSA_APOS_FALHA_S + 1
    assert m.verificar_api("a", l) == (False, 0, True, 0)
    assert len(redis.chamadas) == 4  # voltou ao Redis


def test_bloqueio_em_memoria_durante_falha_do_redis(redis, relogio):
    m, l = instancia(relogio)
    redis.falha = OSError("fora do ar")
    for _ in range(5):
        m.registrar_401("3.3.3.3")
    assert m.registrar_401("3.3.3.3")[0] is True
    assert m.verificar_api("3.3.3.3", l)[:2] == (True, 900)


# --- Fábrica, configuração e cabeçalho do IP ------------------------------------------------------------------------
def test_sem_redis_ou_com_switch_desligado_fica_na_memoria():
    assert criar_contadores_globais(None, None) is None
    assert criar_contadores_globais(URL, None) is None
    assert criar_contadores_globais(URL, TOKEN, ativo=False) is None
    c = criar_contadores_globais(URL, TOKEN)
    assert isinstance(c, ContadoresRedis) and c._cliente._timeout == ratelimit.TIMEOUT_CONTADORES_S


def test_monitor_padrao_usa_redis_quando_configurado(monkeypatch):
    monkeypatch.setattr(main, "monitor_seguranca", None)
    monkeypatch.setattr(main, "get_settings", lambda: Settings(redis_rest_url=URL, redis_rest_token=TOKEN))
    assert main.obter_monitor_seguranca().global_ativo
    monkeypatch.setattr(main, "monitor_seguranca", None)
    monkeypatch.setattr(main, "get_settings", lambda: Settings(redis_rest_url=URL, redis_rest_token=TOKEN, rate_limit_global=False))
    assert not main.obter_monitor_seguranca().global_ativo
    monkeypatch.setattr(main, "monitor_seguranca", None)
    monkeypatch.setattr(main, "get_settings", lambda: Settings())
    assert not main.obter_monitor_seguranca().global_ativo


def test_configuracao_de_ip_header_e_switch(monkeypatch):
    monkeypatch.setattr("app.config.load_dotenv", lambda: None)
    for nome in ("IP_HEADER", "RATE_LIMIT_GLOBAL"):
        monkeypatch.delenv(nome, raising=False)
    s = load_settings()
    assert s.ip_header == "x-forwarded-for" and s.rate_limit_global is True
    monkeypatch.setenv("IP_HEADER", "X-Real-IP")
    monkeypatch.setenv("RATE_LIMIT_GLOBAL", "0")
    s = load_settings()
    assert s.ip_header == "x-real-ip" and s.rate_limit_global is False


def test_ip_header_configuravel_no_middleware(monkeypatch, relogio):
    monkeypatch.setattr(main, "get_settings", lambda: Settings(llm_provider="fake", ip_header="x-real-ip"))
    monkeypatch.setattr(main, "create_provider", lambda s: FakeProvider())
    monkeypatch.setattr(main, "limitador", LimitadorJanela(2, 60, relogio))
    c = TestClient(main.app)
    for i in range(2):  # X-Forwarded-For muda a cada vez, mas o IP vem do X-Real-IP
        assert c.post("/api/perguntar", json=PERGUNTA, headers={"X-Real-IP": "7.7.7.7", "X-Forwarded-For": f"1.0.0.{i}"}).status_code == 200
    assert c.post("/api/perguntar", json=PERGUNTA, headers={"X-Real-IP": "7.7.7.7", "X-Forwarded-For": "1.0.0.9"}).status_code == 429
    assert c.post("/api/perguntar", json=PERGUNTA, headers={"X-Real-IP": "8.8.8.8"}).status_code == 200


def test_ip_forjado_longo_nao_gera_chave_gigante(redis, relogio):
    m, l = instancia(relogio)
    m.verificar_api("9" * 5000, l)
    chave = redis.chamadas[0]["corpo"][1][1]
    assert len(chave) < 120

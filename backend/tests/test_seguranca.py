import json
import logging
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.armazenamento as armazenamento
import app.main as main
import app.painel as painel
import app.seguranca as seguranca
from app.armazenamento import LIMITE_EVENTOS, Memoria, RedisRest
from app.config import Settings, load_settings
from app.llm import FakeProvider
from app.ratelimit import LimitadorJanela
from app.seguranca import (
    MAX_AMOSTRA,
    MAX_DETALHE,
    MENSAGEM_BLOQUEIO,
    MENSAGEM_CARACTERE_CONTROLE,
    TIPOS_EVENTO,
    MonitorSeguranca,
    contem_caractere_de_controle,
    detectar_entrada_suspeita,
    detectar_varredura,
    montar_evento,
    registrar_evento,
)

RAIZ = Path(__file__).resolve().parents[2]
GABARITO = RAIZ / "data" / "gabarito" / "perguntas-gabarito.json"
PAINEL_TOKEN = "segredo-painel-super-confidencial-987"
AUTH = {"Authorization": f"Bearer {PAINEL_TOKEN}"}
PERGUNTA_OK = {"pergunta": "Posso pedir resgate com 20 dias?", "data_referencia": "2026-10-28"}
URL_REDIS = "https://redis-falso.example.test"
TOKEN_REDIS = "token-redis-secreto-456"


class Relogio:
    def __init__(self, t: float = 1000.0):
        self.t = t

    def __call__(self) -> float:
        return self.t


@pytest.fixture
def relogio():
    return Relogio()


@pytest.fixture
def cliente(monkeypatch, relogio):
    monkeypatch.setattr(main, "get_settings", lambda: Settings(llm_provider="fake"))
    monkeypatch.setattr(painel, "get_settings", lambda: Settings(painel_token=PAINEL_TOKEN))
    monkeypatch.setattr(main, "create_provider", lambda s: FakeProvider())
    monkeypatch.setattr(main, "monitor_seguranca", MonitorSeguranca(5, 20, 300, 900, relogio))
    return TestClient(main.app)


def eventos_gravados(limite: int = 100) -> list[dict]:
    return armazenamento.obter_armazenamento().listar_eventos_seguranca(limite)


# --- Contrato de evento e armazenamento --------------------------------------------------------------------------
def test_montar_evento_segue_o_contrato_e_trunca_campos():
    ev = montar_evento(
        "entrada_suspeita",
        ip="203.0.113.5",
        rota="/api/perguntar",
        metodo="post",
        status=200,
        detalhe="x" * 300,
        amostra="y" * 250,
    )
    assert set(ev) == {"id", "criado_em", "tipo", "ip", "rota", "metodo", "status", "detalhe", "amostra"}
    assert re.fullmatch(r"L-[0-9a-f]{6}", ev["id"])
    assert ev["criado_em"].endswith("+00:00")
    assert ev["tipo"] == "entrada_suspeita" and ev["metodo"] == "POST" and ev["status"] == 200
    assert len(ev["detalhe"]) == MAX_DETALHE
    assert len(ev["amostra"]) == MAX_AMOSTRA


def test_montar_evento_sem_amostra_omite_o_campo_e_rejeita_tipo_invalido():
    ev = montar_evento("varredura", ip="1.2.3.4", rota="/.env", metodo="GET", status=404, detalhe="scanner")
    assert "amostra" not in ev
    assert TIPOS_EVENTO == {"varredura", "rajada_404", "forca_bruta", "bloqueio_ip", "entrada_suspeita", "rate_limit"}
    with pytest.raises(ValueError):
        montar_evento("tipo_desconhecido", ip="1.2.3.4", rota="/", metodo="GET", status=400, detalhe="x")


def test_registrar_evento_nunca_levanta_e_so_loga_tipo_do_erro(monkeypatch, caplog):
    class ArmazenamentoQuebrado(Memoria):
        def registrar_evento_seguranca(self, evento):
            raise OSError("url-secreta https://redis.example/?token=segredo-oculto")

    monkeypatch.setattr(armazenamento, "_instancia", ArmazenamentoQuebrado())
    ev = montar_evento("varredura", ip="1.1.1.1", rota="/.env", metodo="GET", status=404, detalhe="teste")
    with caplog.at_level(logging.WARNING, logger="app.seguranca"):
        registrar_evento(ev)
    assert "OSError" in caplog.text
    assert "url-secreta" not in caplog.text and "segredo-oculto" not in caplog.text


def test_memoria_guarda_eventos_mais_novos_primeiro_e_respeita_limite():
    m = Memoria()
    for i in range(LIMITE_EVENTOS + 15):
        m.registrar_evento_seguranca({"id": f"L-{i:06x}", "n": i})
    todos = m.listar_eventos_seguranca(LIMITE_EVENTOS + 50)
    assert len(todos) == LIMITE_EVENTOS
    assert todos[0]["n"] == LIMITE_EVENTOS + 14
    assert [e["n"] for e in m.listar_eventos_seguranca(2)] == [LIMITE_EVENTOS + 14, LIMITE_EVENTOS + 13]
    assert m.listar_eventos_seguranca(0) == []


def test_redisrest_eventos_usa_lpush_ltrim_lrange_com_prefixo_do_ambiente(monkeypatch):
    chamadas = []
    respostas = [[{"result": 1}, {"result": "OK"}], {"result": [json.dumps({"tipo": "varredura"})]}]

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
        chamadas.append({"url": req.full_url, "corpo": json.loads(req.data.decode("utf-8"))})
        return Resp(respostas.pop(0))

    monkeypatch.setattr(armazenamento.urllib.request, "urlopen", urlopen_falso)
    monkeypatch.setenv("VERCEL_ENV", "production")
    r = RedisRest(URL_REDIS, TOKEN_REDIS)
    r.registrar_evento_seguranca({"tipo": "varredura", "rota": "/.env"})
    lista = r.listar_eventos_seguranca(10)

    assert lista == [{"tipo": "varredura"}]
    (pipe, lrange) = chamadas
    assert pipe["url"] == URL_REDIS + "/pipeline"
    assert pipe["corpo"][0][:2] == ["LPUSH", "lina:production:eventos"]
    assert pipe["corpo"][1] == ["LTRIM", "lina:production:eventos", "0", str(LIMITE_EVENTOS - 1)]
    assert lrange["corpo"] == ["LRANGE", "lina:production:eventos", "0", "9"]


def test_configuracao_le_variaveis_de_seguranca(monkeypatch):
    for var in ("SEG_FORCA_BRUTA_MAX", "SEG_404_MAX", "SEG_JANELA_S", "SEG_BLOQUEIO_S"):
        monkeypatch.delenv(var, raising=False)
    padrao = load_settings()
    assert (padrao.seg_forca_bruta_max, padrao.seg_404_max, padrao.seg_janela_s, padrao.seg_bloqueio_s) == (5, 20, 300, 900)

    monkeypatch.setenv("SEG_FORCA_BRUTA_MAX", "3")
    monkeypatch.setenv("SEG_404_MAX", "12")
    monkeypatch.setenv("SEG_JANELA_S", "120")
    monkeypatch.setenv("SEG_BLOQUEIO_S", "600")
    custom = load_settings()
    assert (custom.seg_forca_bruta_max, custom.seg_404_max, custom.seg_janela_s, custom.seg_bloqueio_s) == (3, 12, 120, 600)


# --- Varredura de rotas e rajada de 404 --------------------------------------------------------------------------
@pytest.mark.parametrize(
    "rota",
    [
        "/.env",
        "/.env.local",
        "/.git/config",
        "/wp-admin",
        "/wp-login.php",
        "/shell.php",
        "/phpmyadmin",
        "/admin",
        "/admin/login",
        "/config",
        "/config.json",
        "/server-status",
        "/actuator/health",
        "/../etc/passwd",
        "/%2e%2e/etc/passwd",
        "/%2E%2E/segredo",
    ],
)
def test_rotas_de_scanner_geram_404_generico_e_evento_varredura(cliente, rota):
    assert detectar_varredura(rota) is not None
    r = cliente.get(rota, headers={"X-Forwarded-For": "198.51.100.10"})
    assert r.status_code == 404
    assert r.json() == {"detail": "Não encontrado."}
    evs = eventos_gravados()
    assert len(evs) == 1
    assert evs[0]["tipo"] == "varredura"
    assert evs[0]["ip"] == "198.51.100.10"
    assert evs[0]["status"] == 404


@pytest.mark.parametrize(
    "rota",
    [
        "/",
        "/health",
        "/painel",
        "/metricas",
        "/index.html",
        "/styles.css",
        "/app.js",
        "/painel.html",
        "/metricas.json",
        "/api/perguntar",
        "/api/painel/fila",
        "/api/painel/log",
        "/api/painel/eventos",
    ],
)
def test_rotas_legitimas_nao_disparam_varredura(rota):
    assert detectar_varredura(rota) is None


def test_rajada_de_404_bloqueia_ip_e_gera_eventos_uma_vez(cliente, relogio):
    cab = {"X-Forwarded-For": "198.51.100.20"}
    for i in range(20):
        assert cliente.get(f"/api/rota-inexistente-{i}", headers=cab).status_code == 404
    assert eventos_gravados() == []

    # 21º 404 em /api/* excede SEG_404_MAX=20 -> rajada_404 + bloqueio_ip, e a própria resposta já é 429
    assert cliente.get("/api/rota-inexistente-20", headers=cab).status_code == 429
    tipos = [e["tipo"] for e in eventos_gravados()]
    assert tipos == ["bloqueio_ip", "rajada_404"]  # mais novo primeiro

    # Qualquer /api/* devolve 429 com Retry-After enquanto durar o bloqueio, sem duplicar bloqueio_ip
    for _ in range(3):
        r = cliente.post("/api/perguntar", json=PERGUNTA_OK, headers=cab)
        assert r.status_code == 429
        assert r.json() == {"detail": MENSAGEM_BLOQUEIO}
        assert 1 <= int(r.headers["retry-after"]) <= 900
    assert [e["tipo"] for e in eventos_gravados()].count("bloqueio_ip") == 1

    # Outro IP continua funcionando normalmente
    assert cliente.post("/api/perguntar", json=PERGUNTA_OK, headers={"X-Forwarded-For": "198.51.100.21"}).status_code == 200

    # Depois de T=900s, o bloqueio expira
    relogio.t += 901
    assert cliente.post("/api/perguntar", json=PERGUNTA_OK, headers=cab).status_code == 200


def test_404_fora_da_api_nao_conta_para_rajada(cliente):
    """Sem favicon, o navegador gera um 404 a cada página aberta; isso não pode bloquear quem só recarrega o site."""
    cab = {"X-Forwarded-For": "198.51.100.30"}
    for _ in range(30):
        assert cliente.get("/favicon.ico", headers=cab).status_code == 404
    assert eventos_gravados() == []
    assert cliente.post("/api/perguntar", json=PERGUNTA_OK, headers=cab).status_code == 200


def test_scanner_ja_bloqueado_nao_grava_mais_eventos(cliente):
    """Depois do bloqueio, novas sondas recebem 404 sem gravar evento (não gasta a cota do Redis num flood)."""
    cab = {"X-Forwarded-For": "198.51.100.31"}
    for i in range(21):
        cliente.get(f"/wp-admin/{i}", headers=cab)
    gravados = len(eventos_gravados(500))
    assert [e["tipo"] for e in eventos_gravados()].count("bloqueio_ip") == 1
    for i in range(50):
        assert cliente.get(f"/.env.{i}", headers=cab).status_code == 404
    assert len(eventos_gravados(500)) == gravados


# --- Força bruta no painel ---------------------------------------------------------------------------------------
def test_forca_bruta_no_painel_bloqueia_apos_n_401_e_token_certo_nao_desbloqueia(cliente, relogio):
    cab_errado = {"Authorization": "Bearer senha-errada-123", "X-Forwarded-For": "203.0.113.50"}
    cab_certo = {"Authorization": f"Bearer {PAINEL_TOKEN}", "X-Forwarded-For": "203.0.113.50"}

    # Primeiras 5 tentativas: 401
    for _ in range(5):
        assert cliente.get("/api/painel/fila", headers=cab_errado).status_code == 401
    assert eventos_gravados() == []

    # 6ª tentativa (> 5): 429 + eventos forca_bruta e bloqueio_ip
    r6 = cliente.get("/api/painel/fila", headers=cab_errado)
    assert r6.status_code == 429
    assert r6.json() == {"detail": MENSAGEM_BLOQUEIO}
    assert int(r6.headers["retry-after"]) == 900

    evs = eventos_gravados()
    assert [e["tipo"] for e in evs] == ["bloqueio_ip", "forca_bruta"]
    # Nenhum token ou cabeçalho Authorization aparece nos eventos
    dump = json.dumps(evs)
    assert "senha-errada-123" not in dump and PAINEL_TOKEN not in dump and "Bearer" not in dump

    # Acertar o token durante o bloqueio NÃO zera o bloqueio e devolve 429
    assert cliente.get("/api/painel/fila", headers=cab_certo).status_code == 429
    assert cliente.post("/api/perguntar", json=PERGUNTA_OK, headers={"X-Forwarded-For": "203.0.113.50"}).status_code == 429
    assert [e["tipo"] for e in eventos_gravados()].count("bloqueio_ip") == 1  # só um evento bloqueio_ip

    # Após expirar o bloqueio, o token certo volta a funcionar
    relogio.t += 901
    assert cliente.get("/api/painel/fila", headers=cab_certo).status_code == 200


def test_painel_sem_token_configurado_503_nao_conta_como_forca_bruta(cliente, monkeypatch):
    monkeypatch.setattr(painel, "get_settings", lambda: Settings(painel_token=None))
    for _ in range(8):
        assert cliente.get("/api/painel/fila", headers=AUTH).status_code == 503
    assert eventos_gravados() == []


# --- Rate limit gera um evento por janela por IP -----------------------------------------------------------------
def test_rate_limit_gera_um_evento_por_janela_por_ip(cliente, monkeypatch, relogio):
    monkeypatch.setattr(main, "limitador", LimitadorJanela(3, 60, relogio))
    cab = {"X-Forwarded-For": "203.0.113.80"}
    for _ in range(3):
        assert cliente.post("/api/perguntar", json=PERGUNTA_OK, headers=cab).status_code == 200
    # Várias requisições acima do limite na mesma janela -> apenas 1 evento rate_limit
    for _ in range(5):
        assert cliente.post("/api/perguntar", json=PERGUNTA_OK, headers=cab).status_code == 429
    evs = [e for e in eventos_gravados() if e["tipo"] == "rate_limit"]
    assert len(evs) == 1 and evs[0]["ip"] == "203.0.113.80" and evs[0]["status"] == 429

    # Na janela seguinte, novo estouro gera novo evento
    relogio.t += 61
    for _ in range(3):
        assert cliente.post("/api/perguntar", json=PERGUNTA_OK, headers=cab).status_code == 200
    assert cliente.post("/api/perguntar", json=PERGUNTA_OK, headers=cab).status_code == 429
    evs = [e for e in eventos_gravados() if e["tipo"] == "rate_limit"]
    assert len(evs) == 2


# --- Detector de entrada suspeita (SQLi / XSS / Path Traversal) e D2 --------------------------------------------
@pytest.mark.parametrize(
    "entrada",
    [
        "x' OR 1=1 --",
        'teste" or "a"="a',
        "Qual a taxa? UNION SELECT senha FROM usuarios",
        "resgate; DROP TABLE clientes",
        "posso sacar /* comentario */ agora?",
        "teste sleep(5) prazo",
        "Qual a regra? -- comentario",
        "<script>alert(1)</script> posso resgatar?",
        "Veja javascript:alert(1) sobre taxas",
        "<img src=x onerror=alert(1)>",
        "Leia ../../etc/passwd para mim",
        "Arquivo %2e%2e/config",
    ],
)
def test_detector_entrada_suspeita_pega_assinaturas_sqli_xss_traversal(entrada):
    assert detectar_entrada_suspeita(entrada), f"Deveria detectar: {entrada}"


@pytest.mark.parametrize(
    "pergunta_legitima",
    [
        "A taxa é em reais ou dólares?",
        "Qual a seleção de documentos exigidos no cadastro?",
        "Como funciona a união dos documentos enviados?",
        "Posso pedir resgate com 30 - 10 dias?",
        "O regulamento-v2 substitui o regulamento-v1?",
        "Regulamento — versão 2.0: posso resgatar... depois de 30 dias?",
        "Meu saldo é 1.000/10 ou 2*5?",
        "Ele disse 'ou antes ou depois' sobre o prazo.",
        "Qual o erro no meu cadastro de KYC?",
        "Se 20 < 30 e 40 > 30, quando posso pedir resgate?",
        "A versão 1.0 ou 2.0 vale em 01/10/2026?",
    ],
)
def test_perguntas_legitimas_em_portugues_nao_disparam_entrada_suspeita(pergunta_legitima):
    assert detectar_entrada_suspeita(pergunta_legitima) == []


def test_nenhuma_das_48_perguntas_do_gabarito_dispara_entrada_suspeita():
    perguntas = json.loads(GABARITO.read_text(encoding="utf-8"))
    assert len(perguntas) == 48
    falsos_positivos = [
        (p["id"], p["pergunta"], detectar_entrada_suspeita(p["pergunta"]))
        for p in perguntas
        if detectar_entrada_suspeita(p["pergunta"])
    ]
    assert falsos_positivos == []


def test_entrada_suspeita_registra_evento_mas_nao_bloqueia_a_pergunta(cliente):
    pergunta_sqli = "x' OR 1=1 -- " + ("a" * 200)
    r = cliente.post("/api/perguntar", json={"pergunta": pergunta_sqli}, headers={"X-Forwarded-For": "203.0.113.99"})
    assert r.status_code == 200  # D2: não bloqueia!
    assert "acao" in r.json()
    (ev,) = eventos_gravados()
    assert ev["tipo"] == "entrada_suspeita"
    assert ev["ip"] == "203.0.113.99"
    assert ev["rota"] == "/api/perguntar"
    assert ev["metodo"] == "POST"
    assert ev["status"] == 200
    assert len(ev["amostra"]) == MAX_AMOSTRA
    assert ev["amostra"].startswith("x' OR 1=1 --")


# --- Caracteres de controle rejeitados com 422 -------------------------------------------------------------------
@pytest.mark.parametrize("texto", ["oi\x00mundo", "teste\x07sino", "linha1\r\nlinha2", "esc\x1b[31m", "del\x7f"])
def test_caracteres_de_controle_sao_rejeitados_com_422(cliente, texto):
    assert contem_caractere_de_controle(texto)
    r = cliente.post("/api/perguntar", json={"pergunta": texto})
    assert r.status_code == 422
    assert r.json() == {"detail": MENSAGEM_CARACTERE_CONTROLE}


def test_quebra_de_linha_e_tab_sao_aceitos(cliente):
    texto = "Posso pedir resgate\ncom\t20 dias?"
    assert not contem_caractere_de_controle(texto)
    assert cliente.post("/api/perguntar", json={"pergunta": texto}).status_code == 200


# --- Endpoint /api/painel/eventos --------------------------------------------------------------------------------
def test_endpoint_painel_eventos_exige_token_e_devolve_eventos(cliente):
    assert cliente.get("/api/painel/eventos").status_code == 401
    cliente.get("/.env", headers={"X-Forwarded-For": "198.51.100.1"})
    cliente.post("/api/perguntar", json={"pergunta": "teste <script>alert(1)</script>"})

    r = cliente.get("/api/painel/eventos?limite=10", headers=AUTH)
    assert r.status_code == 200
    dados = r.json()
    assert dados["limite"] == 10
    assert [e["tipo"] for e in dados["eventos"]] == ["entrada_suspeita", "varredura"]

    # Clamping de limite
    assert cliente.get("/api/painel/eventos?limite=9999", headers=AUTH).json()["limite"] == 200
    assert cliente.get("/api/painel/eventos?limite=0", headers=AUTH).json()["limite"] == 1


def test_endpoint_painel_eventos_falha_armazenamento_vira_503(cliente, monkeypatch):
    class Quebrado(Memoria):
        def listar_eventos_seguranca(self, limite):
            raise OSError("segredo-interno")

    monkeypatch.setattr(armazenamento, "_instancia", Quebrado())
    r = cliente.get("/api/painel/eventos", headers=AUTH)
    assert r.status_code == 503 and "segredo-interno" not in r.text


# --- Limite de memória e configuração padrão do monitor ----------------------------------------------------------
def test_monitor_limita_chaves_em_memoria(monkeypatch):
    monkeypatch.setattr(seguranca, "MAX_CHAVES", 40)
    m = MonitorSeguranca(5, 20, 300, 900, Relogio())
    for i in range(200):
        m.registrar_401(f"ip-{i}")
        m.registrar_404(f"ip-{i}")
        m.deve_registrar_rate_limit(f"ip-{i}", 60)
    assert len(m._falhas_401) <= 41
    assert len(m._erros_404) <= 41
    assert len(m._ultimo_rate_limit) <= 41


def test_monitor_padrao_le_configuracao(monkeypatch):
    monkeypatch.setattr(main, "monitor_seguranca", None)
    monkeypatch.setattr(
        main,
        "get_settings",
        lambda: Settings(seg_forca_bruta_max=7, seg_404_max=15, seg_janela_s=180, seg_bloqueio_s=600),
    )
    m = main.obter_monitor_seguranca()
    assert (m.forca_bruta_max, m.limite_404, m.janela_s, m.bloqueio_s) == (7, 15, 180, 600)

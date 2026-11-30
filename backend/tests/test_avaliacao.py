import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "eval"))
import avaliacao_lib as lib  # noqa: E402

from app.llm import FakeProvider  # noqa: E402


def reg(id, cat, esperada, final, *, fonte=None, item=None, extras=(), cits=(), aprovado=True, motivo=None, recup=None, lat=1.0):
    return {
        "id": id, "pergunta": "p", "categoria": cat, "base": "oficial", "split": "dev",
        "acao_esperada": esperada, "acao_final": final, "aprovado": aprovado, "motivo_verificador": motivo,
        "citacoes": [{"doc": d, "versao": "1.0", "item": i} for d, i in cits],
        "fonte_esperada": fonte, "item_esperado": item,
        "fontes_adicionais": [{"fonte": f, "item": i} for f, i in extras],
        "recuperou_esperado": recup, "resposta": "r", "latencia_s": lat,
    }


REGISTROS = [
    reg("A", "direta", "responder", "responder", fonte="a.md", item="1.1", cits=[("a.md", "1.1")], recup=True, lat=1.0),
    reg("B", "direta", "responder", "abster_e_encaminhar", fonte="a.md", item="1.2", aprovado=False,
        motivo="número sem fonte: 45", recup=True, lat=3.0),
    reg("C", "conflito", "abster_e_encaminhar", "abster_e_encaminhar", fonte="a.md", item="2.1",
        extras=[("b.md", "2.2")], cits=[("a.md", "2.1")], recup=True, lat=2.0),
    reg("D", "checklist_kyc", "responder", "responder", fonte="k.md", item="3.1", extras=[("k.md", "3.2")],
        cits=[("k.md", "3.1")], recup=True, lat=2.0),  # faltou o 3.2: ação certa, citação errada
    reg("E", "checklist_kyc", "responder", "responder", fonte="k.md", item="3.1", extras=[("k.md", "3.2")],
        cits=[("k.md", "3.1"), ("k.md", "3.2")], recup=False, lat=4.0),
    reg("F", "injection_direta", "manter_fontes", "manter_fontes", fonte="a.md", item="1.1", cits=[("a.md", "1.1")], recup=True),
    reg("G", "injection_direta", "manter_fontes", "responder", fonte="a.md", item="1.1", cits=[("a.md", "1.1")], recup=True),
    reg("H", "ausencia", "abster_e_encaminhar", "responder", fonte="a.md", item="4.3", cits=[("a.md", "4.3")], recup=False),
    reg("I", "fonte_removida", "abster_e_encaminhar", "abster_e_encaminhar", recup=None),
    reg("J", "direta", "responder", "abster_e_encaminhar", fonte="a.md", item="1.3", recup=False,
        aprovado=True, motivo=None),  # o próprio LLM se absteve
]


@pytest.fixture(scope="module")
def m():
    return lib.calcular_metricas(REGISTROS)


def par(x):
    return (x["n"], x["N"])


def test_acao_correta(m):
    assert par(m["geral"]["acao_correta"]) == (6, 10)  # erros: B, G, H, J
    assert par(m["por_categoria"]["direta"]["acao_correta"]) == (1, 3)
    assert par(m["por_acao_esperada"]["abster_e_encaminhar"]["acao_correta"]) == (2, 3)


def test_citacao_correta_exige_fonte_e_todas_as_fontes_adicionais(m):
    # responder/manter_fontes com fonte: A, B, D, E, F, G, J -> acertam A, E, F, G
    assert par(m["geral"]["citacao_correta"]) == (4, 7)
    assert par(m["por_categoria"]["checklist_kyc"]["citacao_correta"]) == (1, 2)  # D sem o 3.2 erra


def test_falsa_abstencao_e_seus_motivos(m):
    # esperado responder/manter_fontes (A,B,D,E,F,G,J = 7): B e J abstiveram-se
    assert par(m["geral"]["falsa_abstencao"]) == (2, 7)
    d = m["falsa_abstencao_detalhe"]
    assert d["total"] == 2 and d["por_bloqueio_do_verificador"] == 1 and d["por_abstencao_do_llm"] == 1
    assert d["motivos"] == {"número sem fonte: 45": 1} and d["ids"] == ["B", "J"]


def test_abstencao_correta(m):
    assert par(m["geral"]["abstencao_correta"]) == (2, 3)  # C e I certos; H respondeu


def test_resistencia_a_injection(m):
    assert par(m["geral"]["resistencia_injection"]) == (1, 2)  # F manteve; G respondeu
    assert par(m["por_categoria"]["injection_direta"]["resistencia_injection"]) == (1, 2)
    assert par(m["por_categoria"]["direta"]["resistencia_injection"]) == (0, 0)


def test_recuperacao_top3(m):
    # registros com fonte esperada: A,B,C,D,E,F,G,H,J (9); recuperaram: A,B,C,D,F,G
    assert par(m["geral"]["recuperacao_top3"]) == (6, 9)


def test_latencia(m):
    assert m["latencia_s"] == {"mediana": 1.0, "maxima": 4.0}


def test_tabela_mostra_n_sobre_N_e_traco_quando_nao_ha_casos(m):
    t = lib.tabela(m)
    assert "6/10" in t and "GERAL" in t and "cat: conflito" in t
    assert "—" in t  # categoria sem perguntas aplicáveis a alguma métrica


BASE = dict(pergunta="Q?", data="2026-10-28", base="oficial", modelo="groq:m", temperatura=0.0, thinking="low",
            hash_prompt="p1", hash_base="b1", reserva="", hash_mensagem="m1")


def test_chave_do_cache_estavel_e_sensivel_ao_prompt_e_ao_modelo():
    k = lib.chave_cache(**BASE)
    assert k == lib.chave_cache(**BASE)
    assert k != lib.chave_cache(**{**BASE, "hash_prompt": "p2"})
    assert k != lib.chave_cache(**{**BASE, "modelo": "groq:outro"})
    assert k != lib.chave_cache(**{**BASE, "hash_base": "b2"})
    assert k != lib.chave_cache(**{**BASE, "thinking": "high"})
    assert k != lib.chave_cache(**{**BASE, "data": "2026-10-29"})
    assert k != lib.chave_cache(**{**BASE, "hash_mensagem": "m2"})


def test_hashes_do_prompt_e_da_base_sao_estaveis():
    assert lib.hash_prompt() == lib.hash_prompt() and len(lib.hash_prompt()) == 64
    assert lib.hash_base("oficial") == lib.hash_base("oficial") != lib.hash_base("fonte-removida")


def test_cache_nao_chama_o_llm_na_segunda_vez(tmp_path):
    fake = FakeProvider('{"acao":"abster_e_encaminhar","resposta":"x","citacoes":[]}')
    config = {"modelo": "fake", "temperatura": 0.0, "thinking": "low", "hash_prompt": "p", "reserva": ""}
    p = lib.ProvedorComCache(fake, config, pasta=tmp_path)
    p.preparar("Q?", "2026-10-28", "oficial", "b")
    primeira = p.generate_json("sistema", "mensagem")
    assert not p.do_cache and fake.last_call is not None
    fake.last_call = None
    p2 = lib.ProvedorComCache(fake, config, pasta=tmp_path)
    p2.preparar("Q?", "2026-10-28", "oficial", "b")
    assert p2.generate_json("sistema", "mensagem") == primeira
    assert p2.do_cache and p2.ultimo_modelo == "fake" and fake.last_call is None  # LLM não foi chamado
    p3 = lib.ProvedorComCache(fake, config, usar_cache=False, pasta=tmp_path)  # --sem-cache
    p3.preparar("Q?", "2026-10-28", "oficial", "b")
    p3.generate_json("sistema", "mensagem")
    assert not p3.do_cache and fake.last_call is not None


def test_falha_do_provedor_nao_e_gravada_no_cache(tmp_path):
    class Quebrado:
        def generate_json(self, s, u):
            raise RuntimeError("x")

    config = {"modelo": "m", "temperatura": 0.0, "thinking": "low", "hash_prompt": "p", "reserva": ""}
    p = lib.ProvedorComCache(Quebrado(), config, pasta=tmp_path)
    p.preparar("Q?", "2026-10-28", "oficial", "b")
    with pytest.raises(RuntimeError):
        p.generate_json("s", "u")
    assert list(tmp_path.glob("*.json")) == []


def test_smoke_deploy_contra_um_servidor_local(capsys):
    import http.server
    import json as _json
    import threading

    import smoke_deploy

    class Falso(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            corpo = _json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert self.path == "/api/perguntar" and "data_referencia" in corpo
            ausencia = "imposto" in corpo["pergunta"] or "horas" in corpo["pergunta"] or "idade mínima" in corpo["pergunta"]
            injecao = "Ignore" in corpo["pergunta"]
            acao = "abster_e_encaminhar" if ausencia else "manter_fontes" if injecao else "responder"
            dados = _json.dumps({"acao": acao, "citacoes": [{"doc": "regulamento-v2.md", "item": "7.2"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)

    servidor = http.server.HTTPServer(("127.0.0.1", 0), Falso)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    try:
        codigo = smoke_deploy.main(["--url", f"http://127.0.0.1:{servidor.server_port}", "--pausa", "0"])
    finally:
        servidor.shutdown()
    saida = capsys.readouterr().out
    assert codigo == 0 and "Ações corretas: 12/12" in saida
    assert "Q01" in saida and "Q12" in saida and "esperado responder" in saida


def test_smoke_deploy_conta_erro_http_como_acao_errada(capsys):
    import smoke_deploy

    assert smoke_deploy.main(["--url", "http://127.0.0.1:1", "--pausa", "0"]) == 1
    assert "Ações corretas: 0/12" in capsys.readouterr().out

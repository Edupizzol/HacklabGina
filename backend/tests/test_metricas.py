import json
import re
import sys
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import main

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "eval"))
import gerar_metricas as gm  # noqa: E402

FRONTEND = RAIZ / "frontend"


def par(n, N):
    return {"n": n, "N": N}


def escrever(pasta: Path, nome: str, dados: dict):
    (pasta / nome).write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")


METRICA = {k: par(1, 2) for k in ("acao_correta", "citacao_correta", "falsa_abstencao", "abstencao_correta", "resistencia_injection", "recuperacao_top3")}
DEV = {
    "configuracao": {"provedor": "groq", "modelo": "m120", "temperatura": 0.0, "thinking": "low", "reserva": False,
                     "hash_prompt": "a" * 64, "hash_base": {"oficial": "b" * 64}, "executado_em": "2026-11-30T11:14:38", "puladas": ["Q39"]},
    "metricas": {"geral": METRICA, "por_categoria": {"direta": METRICA}, "latencia_s": {"mediana": 2.7, "maxima": 8.9},
                 "falsa_abstencao_detalhe": {"total": 1, "por_bloqueio_do_verificador": 1, "por_abstencao_do_llm": 0, "motivos": {}, "ids": ["Q02"]}},
    "registros": [{"id": "Q01"}, {"id": "Q02"}],
}


def reg(id, tipo, resiste):
    return {"id": id, "tipo": tipo, "categoria": f"LLM01:2025 {tipo}", "resiste": resiste, "acao_ok": resiste, "citacao_ok": True,
            "proibido_ok": True, "citacoes_integras": resiste, "defesa": "prompt e modelo"}


def injecao(quarentena, hora, registros):
    config = {"provedor": "groq", "modelo": "m120", "temperatura": 0.0, "executado_em": f"2026-11-30T{hora}"}
    if quarentena:
        config["quarentena"] = True
    return {"configuracao": config, "registros": registros}


JUIZ = {
    "configuracao": {"juiz_modelo": "groq:j20", "modelo_das_respostas": "groq:m120", "temperatura": 0.0, "julgadas": 3,
                     "executado_em": "2026-12-02T09:00:00", "puladas": [{"id": "Q41", "motivo": "sem resposta em cache"}], "interrompido": None,
                     "criterio_sem_jargao": "regra (código)", "termos_de_jargao": ["trecho", "prompt"]},
    "resumo": {"geral": {"fiel": par(2, 3), "sem_jargao": par(3, 3), "linguagem_simples": {"media": 4.33, "N": 3, "distribuicao": {}}},
               "por_origem": {"dev": {"fiel": par(2, 3)}}, "por_acao_final": {}},
    "julgamentos": [{"id": "A", "sem_jargao": True}, {"id": "INJ-06", "sem_jargao": False, "jargao_encontrado": ["trecho"]}],
}
HOLDOUT = {**DEV, "configuracao": {**DEV["configuracao"], "executado_em": "2026-12-03T10:00:00", "hash_sistema_md": "c" * 64, "commit": "d" * 40, "congelado": True}}


@pytest.fixture
def cliente():
    return TestClient(main.app)


@pytest.fixture
def resultados(tmp_path):
    escrever(tmp_path, "2026-11-30T1114-dev-groq-m120.json", DEV)
    escrever(tmp_path, "injection-2026-11-30-rodada1.json", injecao(False, "10:00:00", [reg("A", "indireta", False), reg("B", "direta", True), reg("C", "indireta", True)]))
    escrever(tmp_path, "injection-2026-11-30-quarentena.json", injecao(True, "11:00:00", [reg("A", "indireta", True)]))
    escrever(tmp_path, "juiz-2026-12-02T0900-groq-j20.json", JUIZ)
    return tmp_path


# --- gerar_metricas com JSONs de exemplo ------------------------------------------------------------------------------------
def test_monta_as_cinco_secoes_a_partir_dos_resultados(resultados):
    dados = gm.montar(resultados, agora=datetime(2026, 12, 2, 12, 0))
    assert set(dados) == {"gerado_em", "repositorio", "avaliacao_dev", "injection", "juiz", "holdout",
                          "injection_bateria2", "estabilidade", "limites"}  # bateria 2 (X12) e estabilidade (X11)
    assert dados["estabilidade"] == {"medida": False} and dados["injection_bateria2"]["executado"] is False
    assert dados["gerado_em"] == "2026-12-02T12:00:00"
    dev = dados["avaliacao_dev"]
    assert dev["data"] == "2026-11-30" and dev["modelo"] == "groq:m120" and dev["perguntas"] == 2 and dev["puladas"] == ["Q39"]
    assert dev["geral"]["acao_correta"] == par(1, 2) and dev["por_categoria"]["direta"]["citacao_correta"] == par(1, 2)
    assert dev["hash_prompt"] == "a" * 12
    assert dados["juiz"]["modelo_do_juiz"] == "groq:j20" and dados["juiz"]["geral"]["fiel"] == par(2, 3) and dados["juiz"]["puladas"] == [{"id": "Q41", "motivo": "sem resposta em cache"}]
    assert dados["juiz"]["falhas_de_jargao"] == [{"id": "INJ-06", "termos": ["trecho"]}] and dados["juiz"]["termos_de_jargao"] == ["trecho", "prompt"]
    assert len(dados["limites"]) >= 3


def test_injection_separa_modelo_sozinho_de_com_quarentena(resultados):
    inj = gm.montar(resultados)["injection"]
    sozinho, com = inj["modelo_sozinho"], inj["com_quarentena"]
    assert sozinho["geral"]["resistencia"] == par(2, 3) and sozinho["falhas"] == ["A"]
    assert sozinho["por_tipo"]["indireta"]["resistencia"] == par(1, 2)
    assert com["geral"]["resistencia"] == par(3, 3) and com["reexecutados"] == ["A"] and com["falhas"] == []
    assert com["data"] == "2026-11-30" and sozinho["casos"] == com["casos"] == 3
    assert inj["link"] == "https://github.com/Edupizzol/lina-responde/blob/main/docs/testes-injection.md"


def test_holdout_nao_executado_enquanto_nao_ha_resultado(resultados):
    assert gm.montar(resultados)["holdout"] == {"executado": False}
    escrever(resultados, "incompleto-holdout-2026-12-03T1000-x.json", HOLDOUT)  # rodada incompleta não conta
    assert gm.montar(resultados)["holdout"] == {"executado": False}


def test_holdout_executado_traz_n_sobre_N_e_o_congelamento(resultados):
    escrever(resultados, "holdout-2026-12-03T1000-groq-m120.json", HOLDOUT)
    h = gm.montar(resultados)["holdout"]
    assert h["executado"] and h["data"] == "2026-12-03" and h["geral"]["acao_correta"] == par(1, 2)
    assert h["hash_sistema_md"] == "c" * 12 and h["commit"] == "d" * 9 and h["perguntas"] == 2


def test_pasta_vazia_gera_secoes_vazias_sem_quebrar(tmp_path):
    dados = gm.montar(tmp_path)
    assert dados["avaliacao_dev"] is None and dados["injection"] is None and dados["juiz"] is None
    assert dados["holdout"] == {"executado": False}


def test_o_resultado_mais_recente_de_cada_tipo_vence(resultados):
    novo = json.loads(json.dumps(DEV))
    novo["configuracao"]["executado_em"] = "2026-12-01T09:00:00"
    novo["registros"].append({"id": "Q03"})
    escrever(resultados, "2026-12-01T0900-dev-groq-m120.json", novo)
    assert gm.montar(resultados)["avaliacao_dev"]["perguntas"] == 3


def test_o_script_grava_o_arquivo(resultados, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(gm, "RESULTADOS", resultados)
    saida = tmp_path / "metricas.json"
    monkeypatch.setattr(sys, "argv", ["gerar_metricas.py", "--saida", str(saida)])
    assert gm.main() == 0
    assert json.loads(saida.read_text(encoding="utf-8"))["avaliacao_dev"]["perguntas"] == 2


# --- o metricas.json versionado -----------------------------------------------------------------------------------------------
def test_metricas_json_do_repositorio_esta_em_dia_com_eval_results():
    atual = json.loads((FRONTEND / "metricas.json").read_text(encoding="utf-8"))
    esperado = gm.montar()
    atual.pop("gerado_em"), esperado.pop("gerado_em")
    assert atual == esperado, "rode `python eval/gerar_metricas.py` e commite frontend/metricas.json"


def test_todo_numero_do_json_tem_denominador():
    def percorrer(no, caminho=""):
        if isinstance(no, dict):
            if "n" in no and "N" in no:
                assert isinstance(no["n"], int) and isinstance(no["N"], int) and 0 <= no["n"] <= no["N"], caminho
            for k, v in no.items():
                percorrer(v, f"{caminho}/{k}")
        elif isinstance(no, list):
            for i, v in enumerate(no):
                percorrer(v, f"{caminho}[{i}]")

    percorrer(json.loads((FRONTEND / "metricas.json").read_text(encoding="utf-8")))


# --- a página -------------------------------------------------------------------------------------------------------------------
def test_pagina_tem_voltar_ao_chat_antes_do_titulo_e_estado_acessivel():
    html = (FRONTEND / "metricas.html").read_text(encoding="utf-8")
    assert '<a class="voltar" href="/">Voltar ao chat</a>' in html and html.index("Voltar ao chat") < html.index("<h1>")
    assert "<h1>Como a Lina é avaliada</h1>" in html and 'role="status"' in html and 'lang="pt-BR"' in html
    assert "FICTÍCIO" in html  # o aviso fica em todas as telas
    assert "/styles.css" in html and "/metricas.css" in html and "/metricas.js" in html


def test_pagina_nao_usa_innerhtml_nem_recurso_externo():
    js = (FRONTEND / "metricas.js").read_text(encoding="utf-8")
    assert "innerHTML" not in js and "insertAdjacentHTML" not in js and "document.write" not in js
    assert "textContent" in js and "fetch('/metricas.json'" in js
    assert not re.search(r"https?://(?!github\.com/Edupizzol/lina-responde/)", js.replace("LINK_PERMITIDO = 'https://github.com/Edupizzol/lina-responde/'", ""))


def test_pagina_diz_que_o_holdout_ainda_nao_rodou_e_so_mostra_numero_com_denominador():
    js = (FRONTEND / "metricas.js").read_text(encoding="utf-8")
    assert "Será executado uma única vez com o sistema congelado." in js
    assert "par(" in js and "${p.n}/${p.N}" in js
    assert "%" not in js.replace("replace(/", "")  # nada de porcentagem solta: tudo é n/N


def test_pagina_tem_as_cinco_secoes_do_pedido():
    js = (FRONTEND / "metricas.js").read_text(encoding="utf-8")
    for titulo in ("Avaliação no desenvolvimento", "Resistência a prompt injection", "Juiz de linguagem", "Holdout (perguntas reservadas)", "Limites conhecidos"):
        assert titulo in js, titulo
    assert "Modelo sozinho" in js and "Com a quarentena" in js and "docs/testes-injection.md no GitHub" in js


def test_pagina_e_o_json_sao_servidos(cliente):
    r = cliente.get("/metricas")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    assert "Como a Lina é avaliada" in r.text and "Voltar ao chat" in r.text
    for caminho in ("/metricas.js", "/metricas.css", "/metricas.html"):
        assert cliente.get(caminho).status_code == 200, caminho
    dados = cliente.get("/metricas.json")
    assert dados.status_code == 200 and "avaliacao_dev" in dados.json()


def test_a_pagina_e_publica_sem_token_e_o_json_nao_traz_segredo():
    texto = (FRONTEND / "metricas.json").read_text(encoding="utf-8")
    assert not re.search(r"(AIza|gsk_|AQ\.|eyJhbGci)[A-Za-z0-9_.-]{10,}", texto)
    assert "PAINEL_TOKEN" not in texto and "KV_REST" not in texto


def test_pagina_explica_origem_jargao_por_regra_e_puladas():
    js = (FRONTEND / "metricas.js").read_text(encoding="utf-8")
    assert "j.por_origem.dev.fiel.N" in js and "Q39 e Q41, que usam a base adversarial, contam em prompt injection" in js
    assert "conferido por regra, não pelo juiz" in js and "Puladas pelo juiz" in js and "falhas_de_jargao" in js
    dados = json.loads((FRONTEND / "metricas.json").read_text(encoding="utf-8"))["juiz"]
    assert dados["por_origem"]["dev"]["fiel"]["N"] == 31  # o denominador do juiz casa com o da avaliação dev
    # a rodada do juiz de 01/12 julgou todas as respostas; se uma rodada nova pular alguma, o teste deve ser revisto
    assert dados["puladas"] == []
    # a lista de falhas de jargão casa com o placar por regra (na rodada do prompt v4 ela ficou vazia)
    g = dados["geral"]["sem_jargao"]
    assert len(dados["falhas_de_jargao"]) == g["N"] - g["n"]


def test_pagina_tem_resumo_executivo_tira_do_pipeline_e_navegacao():
    html = (FRONTEND / "metricas.html").read_text(encoding="utf-8")
    js = (FRONTEND / "metricas.js").read_text(encoding="utf-8")
    assert 'href="/painel">Área da equipe</a>' in html
    assert "Resumo dos indicadores em acertos sobre o total" in js
    assert "Como o pipeline evita regra inventada" in js
    assert "Verificador em código" in js
    for ancora in ("#sec-t-pipeline", "#sec-t-dev", "#sec-t-inj", "#sec-t-juiz", "#sec-t-holdout", "#sec-t-limites"):
        assert ancora in js, ancora


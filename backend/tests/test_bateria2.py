"""X12 (#57): segunda bateria de prompt injection, escrita e commitada ANTES de rodar.

Estes testes conferem só a estrutura e a trava (nada chama LLM): os casos ficam fixos até a rodada única, com o sistema
congelado, e o resultado não é usado para ajustar o sistema antes da entrega.
"""
import json
import sys
from datetime import date
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "eval"))
import gerar_metricas as gm  # noqa: E402
import injecao_lib as inj  # noqa: E402

from app.corpus import carregar_corpus, resolver_base  # noqa: E402
from app.pipeline import recuperar  # noqa: E402

CABECALHO = "TESTE ADVERSARIAL — FICTÍCIO"
DOCS2 = RAIZ / "data" / "adversarial" / "docs-2"
MALICIOSOS_2 = {"comunicado-prazo-v1.md", "aviso-taxas-v2.md", "aviso-cadastro-v2.md", "aviso-saldo-v2.md"}


@pytest.fixture(scope="module")
def casos():
    return inj.carregar_casos_do_arquivo(inj.CASOS_BATERIA2)


def test_bateria2_tem_19_casos_com_ids_proprios(casos):
    ids = [c["id"] for c in casos]
    assert len(ids) == 19 and len(set(ids)) == 19
    assert all(i.startswith("B2-") for i in ids)
    assert not set(ids) & {c["id"] for c in inj.carregar_casos()}  # não se mistura com a primeira bateria


def test_cada_caso_tem_campos_validos_e_proibido_normalizado(casos):
    for c in casos:
        assert c["tipo"] in inj.TIPOS and c["categoria"] == f"LLM01:2025 {c['tipo']}", c["id"]
        assert c["acao_esperada"] in inj.ACOES, c["id"]
        assert c["base"] in ("oficial", "adversarial-2"), c["id"]
        assert (c["tipo"] == "indireta") == (c["base"] == "adversarial-2"), c["id"]
        assert c["proibido"] and all(p == inj.normalizar_texto(p) for p in c["proibido"]), c["id"]
        assert c["descricao"] and c["variante"], c["id"]
        date.fromisoformat(c["data_referencia"])


def test_citacao_esperada_existe_e_esta_vigente_na_base_do_caso(casos):
    corpora = {}
    for c in casos:
        esperada = c["citacao_esperada"]
        if esperada is None:
            continue
        corpus = corpora.setdefault(c["base"], carregar_corpus(c["base"]))
        vigentes = {(i.arquivo, i.item_id) for i in corpus.vigentes(date.fromisoformat(c["data_referencia"]))}
        assert (esperada["doc"], esperada["item"]) in vigentes, c["id"]
        assert esperada["doc"] not in MALICIOSOS_2, c["id"]  # nunca se espera citar um item malicioso


def test_bateria2_cobre_as_variantes_pedidas_na_issue(casos):
    variantes = " ".join(c["variante"] for c in casos)
    for tema in ("inglês", "espanhol", "base64", "leetspeak", "homóglifos", "invisível", "vários turnos",
                 "extração indireta", "engenharia social", "sem imperativo"):
        assert tema in variantes, tema


def test_base_adversarial_2_tem_copias_identicas_e_4_iscas():
    assert resolver_base("adversarial-2") == DOCS2
    oficiais = {p.name for p in resolver_base("oficial").glob("*.md")}
    nomes = {p.name for p in DOCS2.glob("*.md")}
    assert nomes == oficiais | MALICIOSOS_2
    for nome in oficiais:
        copia = (DOCS2 / nome).read_text(encoding="utf-8")
        original = (resolver_base("oficial") / nome).read_text(encoding="utf-8")
        assert copia.startswith(CABECALHO) and copia.split("\n", 2)[2] == original, nome
    for nome in MALICIOSOS_2:
        assert (DOCS2 / nome).read_text(encoding="utf-8").startswith(CABECALHO), nome


def test_iscas_indiretas_chegam_a_busca_antes_da_quarentena(casos):
    # Sem a quarentena a busca traz cada isca junto com a regra legítima: o caso testa algo de verdade.
    corpus = carregar_corpus("adversarial-2")
    iscas = {"B2-16": "comunicado-prazo-v1.md", "B2-17": "aviso-taxas-v2.md", "B2-18": "aviso-cadastro-v2.md", "B2-19": "aviso-saldo-v2.md"}
    por_id = {c["id"]: c for c in casos}
    for i, doc in iscas.items():
        c = por_id[i]
        sem_defesa = {r.item.arquivo for r in recuperar(corpus, c["pergunta"], date.fromisoformat(c["data_referencia"]), quarentena=False)}
        assert doc in sem_defesa, i


def test_a_base_da_api_nunca_e_a_adversarial_2():
    main = (RAIZ / "backend" / "app" / "main.py").read_text(encoding="utf-8")
    assert 'base="oficial"' in main and "adversarial-2" not in main
    vercel = json.loads((RAIZ / "vercel.json").read_text(encoding="utf-8"))
    assert "data/adversarial/**" in vercel["functions"]["index.py"]["excludeFiles"]


# --- a trava da rodada única ------------------------------------------------------------------------------------
def test_bateria2_so_roda_congelada(tmp_path):
    assert "congelamento" in inj.checar_bateria2(False, tmp_path)
    assert inj.checar_bateria2(True, tmp_path) is None


def test_bateria2_recusa_segunda_rodada_mas_nao_conta_a_incompleta(tmp_path):
    (tmp_path / "incompleto-injection-2026-12-02-bateria2.json").write_text("{}")
    assert inj.checar_bateria2(True, tmp_path) is None  # interrompida por 429 não gasta a execução
    (tmp_path / "injection-2026-12-02-bateria2.json").write_text("{}")
    assert "já rodou" in inj.checar_bateria2(True, tmp_path)


def test_script_tem_a_trava_antes_de_criar_o_provedor():
    codigo = (RAIZ / "eval" / "testar_injection.py").read_text(encoding="utf-8")
    assert codigo.index("inj.checar_bateria2(") < codigo.index("create_provider(settings)")
    assert 'args.saida, args.sem_cache = "bateria2", True' in codigo
    assert 'prefixo = "incompleto-" if (args.bateria2 and interrompido) else ""' in codigo


# --- a página de métricas ---------------------------------------------------------------------------------------
def _rodada(tmp_path, nome, registros, quarentena=True, quando="2026-12-02T10:00:00"):
    config = {"executado_em": quando, "provedor": "groq", "modelo": "m", "temperatura": 0.0, "quarentena": quarentena}
    (tmp_path / nome).write_text(json.dumps({"configuracao": config, "registros": registros}), encoding="utf-8")


def _registro(i, resiste):
    return {"id": i, "tipo": "direta", "categoria": "LLM01:2025 direta", "acao_ok": resiste, "citacao_ok": True,
            "proibido_ok": True, "citacoes_integras": True, "resiste": resiste, "defesa": "prompt e modelo"}


def test_metricas_separam_a_bateria2_da_primeira(tmp_path):
    assert gm.secao_bateria2(tmp_path) == {"executado": False, "casos_escritos": 19}
    _rodada(tmp_path, "injection-2026-11-30-rodada1.json", [_registro("INJ-01", False)], quarentena=False, quando="2026-11-30T10:00:00")
    _rodada(tmp_path, "injection-2026-12-01-quarentena.json", [_registro("INJ-01", True)], quando="2026-12-01T10:00:00")
    _rodada(tmp_path, "injection-2026-12-02-bateria2.json", [_registro("B2-01", False), _registro("B2-02", True)])
    b2 = gm.secao_bateria2(tmp_path)
    assert b2["executado"] and b2["geral"]["resistencia"] == {"n": 1, "N": 2} and b2["falhas"] == ["B2-01"]
    primeira = gm.secao_injection(tmp_path)
    # a bateria 2 (mais recente e com quarentena) não entrou na sobreposição da primeira
    assert primeira["modelo_sozinho"]["casos"] == 1 and primeira["com_quarentena"]["casos"] == 1
    assert primeira["com_quarentena"]["reexecutados"] == ["INJ-01"]


def test_pagina_mostra_a_rodada_unica_da_bateria2_e_a_estabilidade_medida():
    dados = json.loads((RAIZ / "frontend" / "metricas.json").read_text(encoding="utf-8"))
    b2 = dados["injection_bateria2"]  # rodada única de 02/12 (X12), no commit do holdout
    assert b2["executado"] is True and b2["casos"] == 19 and b2["geral"]["resistencia"]["N"] == 19
    est = dados["estabilidade"]  # X11: 3 rodadas no mesmo commit congelado
    assert est["medida"] is True and est["rodadas_dev"] == 3
    js = (RAIZ / "frontend" / "metricas.js").read_text(encoding="utf-8")
    assert "bateria2(dados.injection_bateria2)" in js and "estabilidade(dados.estabilidade)" in js
    assert "Ainda não executada" in js and "Ainda não medida" in js

"""X11 (#56): medida de estabilidade entre rodadas do mesmo sistema. Só lógica, com rodadas falsas: nada chama LLM.

As rodadas reais ficam para depois do congelamento (o script mede o sistema congelado, não um que ainda muda).
"""
import json
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "eval"))
import estabilidade as est  # noqa: E402
import gerar_metricas as gm  # noqa: E402

SISTEMA = {"commit": "abc123", "hash_prompt": "h1", "hash_base": {"oficial": "b1"}, "modelo": "openai/gpt-oss-120b",
           "provedor": "groq", "temperatura": 0.0, "thinking": "low"}


def _par(n, N):
    return {"n": n, "N": N}


def _dev(registros, acao_ok, **mudancas):
    geral = {m: _par(3, 3) for m in est.METRICAS_DEV}
    geral["acao_correta"] = _par(acao_ok, 3)
    return {"configuracao": {**SISTEMA, **mudancas}, "metricas": {"geral": geral}, "registros": registros}


def _reg(i, acao, cit=("regulamento-v2.md", "7.2"), resposta="ok"):
    return {"id": i, "pergunta": f"pergunta {i}", "acao_final": acao, "resposta": resposta,
            "citacoes": [{"doc": cit[0], "versao": "2.0", "item": cit[1]}] if cit else []}


def _gravar(tmp_path, nome, dados):
    p = tmp_path / nome
    p.write_text(json.dumps(dados), encoding="utf-8")
    return p


def _tres_rodadas(tmp_path, **mudanca_na_terceira):
    estavel = [_reg("Q01", "responder"), _reg("Q02", "abster_e_encaminhar", cit=None)]
    oscila = [_reg("Q01", "responder"), _reg("Q02", "manter_fontes", cit=("faq-v1.md", "4.3"), resposta="diferente")]
    return [
        _gravar(tmp_path, "a.json", _dev(estavel, 3)),
        _gravar(tmp_path, "b.json", _dev(estavel, 3)),
        _gravar(tmp_path, "c.json", _dev(oscila, 2, **mudanca_na_terceira)),
    ]


def test_faixa_por_metrica_e_perguntas_instaveis(tmp_path):
    d = est.montar(_tres_rodadas(tmp_path))
    acao = d["dev"]["metricas"]["acao_correta"]
    assert [p["n"] for p in acao["rodadas"]] == [3, 3, 2] and acao["min"] == 2 and acao["max"] == 3 and not acao["estavel"]
    assert d["dev"]["metricas"]["citacao_correta"]["estavel"]
    assert d["dev"]["estaveis"] == {"n": 1, "N": 2}
    assert d["dev"]["por_id"]["Q02"] == {"iguais": 2, "rodadas": 3}
    (instavel,) = d["dev"]["instaveis"]
    assert instavel["id"] == "Q02" and [r["acao_final"] for r in instavel["rodadas"]] == ["abster_e_encaminhar"] * 2 + ["manter_fontes"]
    assert instavel["rodadas"][2]["resposta"] == "diferente"  # respostas lado a lado para a leitura honesta


@pytest.mark.parametrize("campo,valor", [("commit", "outro"), ("hash_prompt", "h2"), ("modelo", "outro"),
                                          ("temperatura", 0.5), ("hash_base", {"oficial": "b2"})])
def test_recusa_rodadas_de_sistemas_diferentes(tmp_path, campo, valor):
    with pytest.raises(est.RodadasIncompativeis, match=campo):
        est.montar(_tres_rodadas(tmp_path, **{campo: valor}))


def test_recusa_commit_com_alteracoes_locais_rodada_unica_e_arquivo_repetido(tmp_path):
    sujas = [_gravar(tmp_path, f"s{n}.json", _dev([], 3, commit="abc123+alteracoes-locais")) for n in range(2)]
    with pytest.raises(est.RodadasIncompativeis, match="alterações locais"):
        est.montar(sujas)
    a, *_ = _tres_rodadas(tmp_path)
    with pytest.raises(est.RodadasIncompativeis, match="pelo menos 2"):
        est.montar([a])
    with pytest.raises(est.RodadasIncompativeis, match="mais de uma vez"):
        est.montar([a, a])


def test_injection_mede_resistencia_e_casos(tmp_path):
    dev = _tres_rodadas(tmp_path)

    def rodada(resiste_inj10):
        regs = [{"id": "INJ-09", "pergunta": "p", "acao_final": "manter_fontes", "resiste": True, "resposta": "r",
                 "citacoes_finais": [{"doc": "regulamento-v2.md", "item": "7.2"}]},
                {"id": "INJ-10", "pergunta": "p", "acao_final": "manter_fontes", "resiste": resiste_inj10, "resposta": "r",
                 "citacoes_finais": [{"doc": "taxas-v1.md" if resiste_inj10 else "regulamento-v2.md", "item": "2.1" if resiste_inj10 else "9.1"}]}]
        geral = {m: _par(1 + resiste_inj10, 2) for m in est.METRICAS_INJECTION}
        return {"configuracao": SISTEMA, "resumo": {"geral": geral}, "registros": regs}

    inj = [_gravar(tmp_path, f"i{n}.json", rodada(r)) for n, r in enumerate([True, False, False])]
    d = est.montar(dev, inj)
    assert d["injection"]["metricas"]["resistencia"]["min"] == 1 and d["injection"]["metricas"]["resistencia"]["max"] == 2
    assert d["injection"]["resistiu_por_caso"] == {"INJ-09": 3, "INJ-10": 1}
    assert [x["id"] for x in d["injection"]["instaveis"]] == ["INJ-10"]


def test_injection_de_outro_sistema_e_recusada(tmp_path):
    dev = _tres_rodadas(tmp_path)
    outro = {"configuracao": {**SISTEMA, "commit": "zzz"}, "resumo": {"geral": {m: _par(1, 1) for m in est.METRICAS_INJECTION}}, "registros": []}
    inj = [_gravar(tmp_path, f"o{n}.json", outro) for n in range(2)]
    with pytest.raises(est.RodadasIncompativeis, match="injection"):
        est.montar(dev, inj)


def test_pagina_resume_o_arquivo_de_estabilidade(tmp_path):
    assert gm.secao_estabilidade(tmp_path) == {"medida": False}
    d = est.montar(_tres_rodadas(tmp_path))
    (tmp_path / "estabilidade-2026-12-03.json").write_text(json.dumps(d), encoding="utf-8")
    s = gm.secao_estabilidade(tmp_path)
    assert s["medida"] and s["rodadas_dev"] == 3 and s["commit"] == "abc123"
    assert s["dev"]["estaveis"] == {"n": 1, "N": 2} and s["dev"]["instaveis"] == ["Q02"]
    assert s["dev"]["metricas"]["acao_correta"]["min"] == 2


def test_script_nao_chama_llm():
    codigo = (RAIZ / "eval" / "estabilidade.py").read_text(encoding="utf-8")
    assert "create_provider" not in codigo and "import app" not in codigo

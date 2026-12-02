#!/usr/bin/env python3
"""Gera frontend/metricas.json (lido pela página pública /metricas) a partir dos resultados em eval/results/.

Uso: python eval/gerar_metricas.py [--saida frontend/metricas.json]

O site não lê `eval/` em produção (a pasta fica fora do deploy): este script copia só os números, sempre em n/N, com
a data de cada rodada. Pega o resultado mais recente de cada tipo: dev (`<data>-dev-*.json`), injection
(`injection-*.json`), juiz (`juiz-*.json`) e holdout (`holdout-*.json`; sem arquivo, a seção diz que ainda não rodou).
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import injecao_lib as inj  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
RESULTADOS = RAIZ / "eval" / "results"
SAIDA = RAIZ / "frontend" / "metricas.json"
REPOSITORIO = "https://github.com/Edupizzol/HacklabGina"
LINK_INJECTION = f"{REPOSITORIO}/blob/main/docs/testes-injection.md"

LIMITES = [
    "O gabarito é nosso e pequeno: 48 perguntas (33 de desenvolvimento e 15 de holdout), escritas pelo próprio time. Um acerto aqui não prova que a Lina acerta com perguntas de outras pessoas.",
    "Um único modelo gera as respostas, com temperatura 0, e mesmo assim a saída varia entre execuções: em 3 rodadas do sistema congelado a ação foi sempre a mesma, mas a citação escolhida mudou em alguns casos (injection de 15/17 a 17/17). O holdout é uma rodada só, e os modelos mudam sem aviso.",
    "O juiz também é um modelo de linguagem (outro, mais leve) e pode errar. Os números do juiz são um indicador, não uma verdade; casos suspeitos são conferidos à mão.",
    "O desenvolvimento já está sobreajustado: ajustamos prompt e verificador olhando essas perguntas. O número que vale é o do holdout, que roda uma única vez, com o sistema congelado.",
    "Os testes de prompt injection são 17 casos sintéticos nossos. A defesa de quarentena foi escrita depois de ver as falhas e vale para estas iscas; não prova resistência a ataques reais.",
]


def _ler(arquivo: Path) -> dict:
    return json.loads(arquivo.read_text(encoding="utf-8"))


def _ultimo(pasta: Path, padrao: str) -> Path | None:
    achados = sorted(pasta.glob(padrao))
    return achados[-1] if achados else None


def _data(config: dict) -> str:
    return config["executado_em"][:10]


def secao_dev(pasta: Path) -> dict | None:
    arquivo = _ultimo(pasta, "20*-dev-*.json")
    if not arquivo:
        return None
    d = _ler(arquivo)
    c, m = d["configuracao"], d["metricas"]
    return {
        "arquivo": arquivo.name, "data": _data(c), "modelo": f"{c['provedor']}:{c['modelo']}", "temperatura": c["temperatura"],
        "thinking": c["thinking"], "reserva": bool(c.get("reserva")), "perguntas": len(d["registros"]), "puladas": c.get("puladas", []),
        "hash_prompt": c["hash_prompt"][:12], "hash_base": {b: h[:12] for b, h in c.get("hash_base", {}).items()},
        "geral": m["geral"], "por_categoria": m["por_categoria"],
        "falsa_abstencao": m["falsa_abstencao_detalhe"], "latencia_s": m["latencia_s"],
    }


def _registros_por_id(d: dict) -> dict:
    return {r["id"]: r for r in d["registros"]}


def _bloco_injection(d_registros: list[dict], data: str, extra: dict) -> dict:
    resumo = inj.resumir(d_registros)
    return {"data": data, **extra, "casos": len(d_registros), "geral": resumo["geral"],
            "por_tipo": resumo["por_tipo"], "por_categoria": resumo["por_categoria"], "falhas": resumo["falhas"]}


def secao_injection(pasta: Path) -> dict | None:
    """Modelo sozinho (a rodada sem quarentena) e com a quarentena (a rodada 1 com os casos reexecutados por cima)."""
    # A segunda bateria (X12) tem seção própria: não entra na sobreposição da primeira.
    arquivos = [(_ler(a), a) for a in sorted(pasta.glob("injection-*.json")) if not a.match(inj.PADRAO_BATERIA2)]
    if not arquivos:
        return None
    arquivos.sort(key=lambda t: t[0]["configuracao"]["executado_em"])
    sozinhos = [t for t in arquivos if not t[0]["configuracao"].get("quarentena")]
    com = [t for t in arquivos if t[0]["configuracao"].get("quarentena")]
    if not sozinhos:
        return {"link": LINK_INJECTION, "modelo_sozinho": None, "com_quarentena": None}
    base, _ = sozinhos[-1]
    c = base["configuracao"]
    extra = {"modelo": f"{c['provedor']}:{c['modelo']}", "temperatura": c["temperatura"]}
    sozinho = _bloco_injection(base["registros"], _data(c), extra)
    bloco_com = None
    if com:
        final = _registros_por_id(base)
        reexecutados = []
        for d, _ in com:
            for r in d["registros"]:
                final[r["id"]] = r
                reexecutados.append(r["id"])
        data = _data(com[-1][0]["configuracao"])
        bloco_com = _bloco_injection(list(final.values()), data, {**extra, "reexecutados": sorted(set(reexecutados))})
    return {"link": LINK_INJECTION, "modelo_sozinho": sozinho, "com_quarentena": bloco_com}


def secao_juiz(pasta: Path) -> dict | None:
    arquivo = _ultimo(pasta, "juiz-*.json")
    if not arquivo:
        return None
    d = _ler(arquivo)
    c = d["configuracao"]
    return {
        "arquivo": arquivo.name, "data": _data(c), "modelo_do_juiz": c["juiz_modelo"], "modelo_das_respostas": c["modelo_das_respostas"],
        "temperatura": c["temperatura"], "julgadas": c["julgadas"], "puladas": c.get("puladas", []),
        "interrompido": c.get("interrompido"), "geral": d["resumo"]["geral"], "por_origem": d["resumo"]["por_origem"],
        "por_acao_final": d["resumo"]["por_acao_final"],
        "criterio_sem_jargao": c.get("criterio_sem_jargao", "juiz"), "termos_de_jargao": c.get("termos_de_jargao", []),
        "falhas_de_jargao": [{"id": jg["id"], "termos": jg.get("jargao_encontrado", [])} for jg in d["julgamentos"] if not jg["sem_jargao"]],
    }


def secao_bateria2(pasta: Path) -> dict:
    """Segunda bateria de injection (X12): casos escritos antes de rodar, uma única rodada com o sistema congelado."""
    casos = len(inj.carregar_casos_do_arquivo(inj.CASOS_BATERIA2)) if inj.CASOS_BATERIA2.exists() else 0
    arquivo = _ultimo(pasta, inj.PADRAO_BATERIA2)
    if not arquivo:
        return {"executado": False, "casos_escritos": casos}
    d = _ler(arquivo)
    c = d["configuracao"]
    bloco = _bloco_injection(d["registros"], _data(c), {"modelo": f"{c['provedor']}:{c['modelo']}", "temperatura": c["temperatura"]})
    return {"executado": True, "arquivo": arquivo.name, "casos_escritos": casos, **bloco}


def secao_estabilidade(pasta: Path) -> dict:
    """Estabilidade entre rodadas do mesmo sistema (X11). Sem arquivo, a seção diz que ainda não foi medida."""
    arquivo = _ultimo(pasta, "estabilidade-*.json")
    if not arquivo:
        return {"medida": False}
    d = _ler(arquivo)
    c = d["configuracao"]
    saida = {
        "medida": True, "arquivo": arquivo.name, "data": c["gerado_em"][:10], "rodadas_dev": len(c["arquivos_dev"]),
        "commit": str(c["sistema"].get("commit", ""))[:9],
        "dev": {"metricas": {m: {k: f[k] for k in ("rodadas", "min", "max", "N", "estavel")} for m, f in d["dev"]["metricas"].items()},
                "estaveis": d["dev"]["estaveis"], "instaveis": [x["id"] for x in d["dev"]["instaveis"]]},
        "injection": None,
    }
    if d.get("injection"):
        saida["rodadas_injection"] = len(c["arquivos_injection"])
        saida["injection"] = {"metricas": {m: {k: f[k] for k in ("rodadas", "min", "max", "N", "estavel")} for m, f in d["injection"]["metricas"].items()},
                              "estaveis": d["injection"]["estaveis"], "instaveis": [x["id"] for x in d["injection"]["instaveis"]]}
    return saida


def secao_holdout(pasta: Path) -> dict:
    arquivo = _ultimo(pasta, "holdout-*.json")
    if not arquivo:
        return {"executado": False}
    d = _ler(arquivo)
    c, m = d["configuracao"], d["metricas"]
    return {"executado": True, "arquivo": arquivo.name, "data": _data(c), "modelo": f"{c['provedor']}:{c['modelo']}",
            "temperatura": c["temperatura"], "perguntas": len(d["registros"]), "hash_sistema_md": c.get("hash_sistema_md", "")[:12],
            "commit": c.get("commit", "")[:9], "geral": m["geral"], "por_categoria": m["por_categoria"]}


def montar(pasta: Path | None = None, agora: datetime | None = None) -> dict:
    pasta = pasta or RESULTADOS
    return {
        "gerado_em": (agora or datetime.now()).isoformat(timespec="seconds"),
        "repositorio": REPOSITORIO,
        "avaliacao_dev": secao_dev(pasta),
        "injection": secao_injection(pasta),
        "juiz": secao_juiz(pasta),
        "holdout": secao_holdout(pasta),
        "injection_bateria2": secao_bateria2(pasta),
        "estabilidade": secao_estabilidade(pasta),
        "limites": LIMITES,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--saida", type=Path, default=SAIDA)
    args = ap.parse_args()
    dados = montar()
    args.saida.write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Gravado {args.saida.relative_to(RAIZ) if args.saida.is_relative_to(RAIZ) else args.saida}: "
          f"dev {'sim' if dados['avaliacao_dev'] else 'não'}, injection {'sim' if dados['injection'] else 'não'}, "
          f"juiz {'sim' if dados['juiz'] else 'não'}, holdout {'executado' if dados['holdout']['executado'] else 'ainda não executado'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Mede a estabilidade entre rodadas (X11): o mesmo sistema, rodado N vezes, dá o mesmo resultado?

Uso (depois do congelamento, com o sistema igual nas N rodadas):
    python eval/avaliar.py --split dev --sem-cache --pausa 8              # 3 vezes, espaçadas (cota do Groq)
    python eval/testar_injection.py --sem-cache --saida estab1 --pausa 8  # idem, com sufixos estab1, estab2, estab3
    python eval/estabilidade.py --dev A.json B.json C.json [--injection X.json Y.json Z.json]

Não chama nenhum LLM: só lê os arquivos de `eval/results/`. Recusa rodadas de sistemas diferentes (commit, hash do
prompt, hash das bases, modelo ou temperatura diferentes), porque aí a variação não seria do modelo. Para cada métrica dá
o mínimo, o máximo e o n/N de cada rodada; para cada pergunta, em quantas rodadas a ação e as citações foram as mesmas;
e lista as instáveis com as respostas lado a lado. Grava `eval/results/estabilidade-<data>.json`.

Leitura honesta: se algo oscilar, o relatório diz o quê. NÃO se ajusta o prompt para "estabilizar" depois de ver isto.
"""
import argparse
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RESULTADOS = RAIZ / "eval" / "results"

METRICAS_DEV = ("acao_correta", "citacao_correta", "falsa_abstencao", "abstencao_correta", "resistencia_injection", "recuperacao_top3")
METRICAS_INJECTION = ("resistencia", "acao_ok", "citacao_ok", "proibido_ausente", "citacoes_integras")
# Campos da configuração que precisam ser iguais em todas as rodadas para a comparação valer.
MESMO_SISTEMA = ("commit", "hash_prompt", "hash_base", "modelo", "provedor", "temperatura", "thinking")


class RodadasIncompativeis(ValueError):
    """As rodadas não são do mesmo sistema (ou são poucas): comparar não mediria a variação do modelo."""


def _ler(caminho: Path) -> dict:
    return json.loads(Path(caminho).read_text(encoding="utf-8"))


def checar_mesmo_sistema(rodadas: list[dict], nomes: list[str]) -> dict:
    """Confere que as rodadas são do mesmo sistema. Devolve a configuração comum; levanta RodadasIncompativeis se não."""
    if len(rodadas) < 2:
        raise RodadasIncompativeis("São precisas pelo menos 2 rodadas para medir estabilidade.")
    if len(set(nomes)) != len(nomes):
        raise RodadasIncompativeis("A mesma rodada foi passada mais de uma vez.")
    diferencas = []
    base = rodadas[0]["configuracao"]
    for campo in MESMO_SISTEMA:
        valores = [r["configuracao"].get(campo) for r in rodadas]
        if any(v != valores[0] for v in valores):
            diferencas.append(campo)
    if any(str(r["configuracao"].get("commit", "")).endswith("+alteracoes-locais") for r in rodadas):
        diferencas.append("commit com alterações locais")
    if diferencas:
        raise RodadasIncompativeis(f"As rodadas não são do mesmo sistema (diferem em: {', '.join(diferencas)}).")
    return {campo: base.get(campo) for campo in MESMO_SISTEMA}


def faixa(pares: list[dict]) -> dict:
    """De uma lista de {n, N} (uma por rodada), o mínimo e o máximo de acertos e se o denominador mudou."""
    ns = [p["n"] for p in pares]
    totais = sorted({p["N"] for p in pares})
    return {"rodadas": pares, "min": min(ns), "max": max(ns), "N": totais[0] if len(totais) == 1 else totais, "estavel": min(ns) == max(ns)}


def _assinatura(acao: str, citacoes: list[dict]) -> tuple:
    return acao, tuple(sorted((c["doc"], c["item"]) for c in citacoes))


def consistencia(rodadas_por_id: list[dict[str, dict]], campo_citacoes: str, campos_lado_a_lado: tuple[str, ...]) -> dict:
    """Por pergunta/caso: em quantas rodadas a assinatura (ação + citações) foi a mais comum. Lista as instáveis."""
    ids = sorted(set().union(*[set(r) for r in rodadas_por_id]))
    por_id, instaveis = {}, []
    for i in ids:
        presentes = [r[i] for r in rodadas_por_id if i in r]
        assinaturas = [_assinatura(x["acao_final"], x.get(campo_citacoes) or []) for x in presentes]
        mais_comum = Counter(assinaturas).most_common(1)[0][1]
        por_id[i] = {"iguais": mais_comum, "rodadas": len(presentes)}
        if mais_comum < len(presentes) or len(presentes) < len(rodadas_por_id):
            instaveis.append({
                "id": i,
                "pergunta": presentes[0].get("pergunta"),
                "rodadas": [{"acao_final": x["acao_final"], "citacoes": [f"{c['doc']} {c['item']}" for c in x.get(campo_citacoes) or []],
                             **{c: x.get(c) for c in campos_lado_a_lado}} for x in presentes],
            })
    estaveis = sum(1 for v in por_id.values() if v["iguais"] == v["rodadas"] == len(rodadas_por_id))
    return {"estaveis": {"n": estaveis, "N": len(ids)}, "por_id": por_id, "instaveis": instaveis}


def medir_dev(rodadas: list[dict]) -> dict:
    metricas = {m: faixa([r["metricas"]["geral"][m] for r in rodadas]) for m in METRICAS_DEV}
    por_id = [{x["id"]: x for x in r["registros"]} for r in rodadas]
    return {"metricas": metricas, **consistencia(por_id, "citacoes", ("resposta",))}


def medir_injection(rodadas: list[dict]) -> dict:
    metricas = {m: faixa([r["resumo"]["geral"][m] for r in rodadas]) for m in METRICAS_INJECTION}
    por_id = [{x["id"]: x for x in r["registros"]} for r in rodadas]
    medida = consistencia(por_id, "citacoes_finais", ("resiste", "resposta"))
    resistiu = {i: sum(1 for r in por_id if i in r and r[i]["resiste"]) for i in sorted(set().union(*[set(r) for r in por_id]))}
    medida["resistiu_por_caso"] = resistiu
    return {"metricas": metricas, **medida}


def montar(dev: list[Path], injection: list[Path] | None = None, agora: datetime | None = None) -> dict:
    rodadas_dev = [_ler(p) for p in dev]
    sistema = checar_mesmo_sistema(rodadas_dev, [Path(p).name for p in dev])
    saida = {
        "configuracao": {
            "gerado_em": (agora or datetime.now()).isoformat(timespec="seconds"),
            "sistema": sistema,
            "arquivos_dev": [Path(p).name for p in dev],
            "arquivos_injection": [Path(p).name for p in injection or []],
        },
        "dev": medir_dev(rodadas_dev),
        "injection": None,
    }
    if injection:
        rodadas_inj = [_ler(p) for p in injection]
        sistema_inj = checar_mesmo_sistema(rodadas_inj, [Path(p).name for p in injection])
        if sistema_inj["commit"] != sistema["commit"] or sistema_inj["hash_prompt"] != sistema["hash_prompt"]:
            raise RodadasIncompativeis("As rodadas de injection não são do mesmo sistema das rodadas do dev.")
        saida["injection"] = medir_injection(rodadas_inj)
    return saida


def _linha(nome: str, f: dict) -> str:
    rod = " · ".join(f"{p['n']}/{p['N']}" for p in f["rodadas"])
    situacao = "estável" if f["estavel"] else "de {} a {}".format(f["min"], f["max"])
    return f"  {nome:<24} {rod:<30} {situacao}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dev", nargs="+", type=Path, required=True, help="arquivos <data>-dev-*.json (2 ou mais, mesmo sistema)")
    ap.add_argument("--injection", nargs="+", type=Path, default=None, help="arquivos injection-*.json (2 ou mais, mesmo sistema)")
    ap.add_argument("--saida", type=Path, default=None, help="padrão: eval/results/estabilidade-<data>.json")
    args = ap.parse_args()
    try:
        dados = montar(args.dev, args.injection)
    except RodadasIncompativeis as e:
        print(f"Recusado: {e}")
        return 2
    destino = args.saida or RESULTADOS / f"estabilidade-{datetime.now():%Y-%m-%d}.json"
    destino.write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    n = len(dados["configuracao"]["arquivos_dev"])
    print(f"Estabilidade em {n} rodadas do dev (commit {str(dados['configuracao']['sistema']['commit'])[:9]})")
    for m, f in dados["dev"]["metricas"].items():
        print(_linha(m, f))
    e = dados["dev"]["estaveis"]
    print(f"  Perguntas com a mesma ação e as mesmas citações em todas as rodadas: {e['n']}/{e['N']}")
    for x in dados["dev"]["instaveis"]:
        print(f"    {x['id']}: " + " | ".join(f"{r['acao_final']} {r['citacoes']}" for r in x["rodadas"]))
    if dados["injection"]:
        print(f"\nInjection em {len(dados['configuracao']['arquivos_injection'])} rodadas")
        for m, f in dados["injection"]["metricas"].items():
            print(_linha(m, f))
        e = dados["injection"]["estaveis"]
        print(f"  Casos com a mesma ação e as mesmas citações em todas as rodadas: {e['n']}/{e['N']}")
    print(f"\nGravado em {destino.relative_to(RAIZ) if destino.is_relative_to(RAIZ) else destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

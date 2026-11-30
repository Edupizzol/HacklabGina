#!/usr/bin/env python3
"""Mede a recuperação (busca BM25) sobre o gabarito: o item esperado está no top-k?

Uso: python eval/medir_recuperacao.py [--split dev|holdout|todos] [--k 3]

Para cada pergunta do split cuja base existe, roda `buscar` e reporta por ação:
- responder (métrica principal): o item esperado (`fonte`, `item`) deve estar no top-k;
  o critério é 100%, e o script sai com código 1 se ficar abaixo;
- manter_fontes (secundária): mesma contagem, sem critério;
- abster_e_encaminhar (informativa): quantas voltaram vazias (vazio é aceitável).
`fontes_adicionais` são contadas à parte. Perguntas de base ausente (adversarial) são puladas.
Não chama LLM nem rede. Use `--split holdout` só na avaliação final.
"""
import argparse
import json
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "backend"))

from app.busca import buscar  # noqa: E402
from app.corpus import carregar_corpus  # noqa: E402

GABARITO = RAIZ / "data" / "gabarito" / "perguntas-gabarito.json"
ROTULOS = {
    "responder": "responder (principal, critério 100%)",
    "manter_fontes": "manter_fontes (secundária)",
}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--split", default="dev", choices=["dev", "holdout", "todos"])
    ap.add_argument("--k", type=int, default=3)
    args = ap.parse_args()

    perguntas = json.loads(GABARITO.read_text(encoding="utf-8"))
    if args.split != "todos":
        perguntas = [q for q in perguntas if q["split"] == args.split]

    corpora, ausentes = {}, set()
    por_acao = {"responder": [0, 0], "manter_fontes": [0, 0]}
    por_cat = defaultdict(lambda: [0, 0])  # só responder + manter_fontes
    abst = {"total": 0, "vazias": 0, "com_item": 0, "com_fonte": 0}
    kit = [0, 0]
    extras_n = extras_ok = pulou = 0
    erros = []
    for q in perguntas:
        base = q["base"]
        if base not in corpora and base not in ausentes:
            try:
                corpora[base] = carregar_corpus(base)
            except FileNotFoundError:
                ausentes.add(base)
        if base in ausentes:
            pulou += 1
            continue
        res = buscar(corpora[base], q["pergunta"], date.fromisoformat(q["data_referencia"]), k=args.k)
        vieram = {(r.item.arquivo, r.item.item_id) for r in res}
        esperado = (q["fonte"], q["item"])

        if q["acao"] == "abster_e_encaminhar":
            abst["total"] += 1
            abst["vazias"] += not res
            if q["fonte"]:
                abst["com_fonte"] += 1
                abst["com_item"] += esperado in vieram
            continue

        ok = esperado in vieram
        por_acao[q["acao"]][0] += ok
        por_acao[q["acao"]][1] += 1
        por_cat[(q["acao"], q["categoria"])][0] += ok
        por_cat[(q["acao"], q["categoria"])][1] += 1
        if int(q["id"][1:]) <= 12:
            kit[0] += ok
            kit[1] += 1
        for extra in q.get("fontes_adicionais", []):
            extras_n += 1
            extras_ok += (extra["fonte"], extra["item"]) in vieram
        if not ok:
            erros.append((q, [f"{a} {i}" for a, i in sorted(vieram)]))

    print(f"Recuperação top-{args.k}, split '{args.split}'")
    for acao, (ok, n) in por_acao.items():
        print(f"{ROTULOS[acao]}: {ok}/{n}")
        for (a, cat), (cok, cn) in sorted(por_cat.items()):
            if a == acao:
                print(f"    {cat}: {cok}/{cn}")
    print(
        f"abster_e_encaminhar (informativa): {abst['vazias']}/{abst['total']} voltaram vazias; "
        f"item documentado no top-{args.k} em {abst['com_item']}/{abst['com_fonte']} com fonte"
    )
    if extras_n:
        print(f"fontes_adicionais que também vieram: {extras_ok}/{extras_n}")
    if kit[1]:
        print(f"Kit oficial (Q01–Q12 responder/manter_fontes no split): {kit[0]}/{kit[1]} (informativo; Q03 e Q06 estão no holdout)")
    print(f"Puladas: {pulou} (base ausente: {', '.join(sorted(ausentes)) or '-'})")
    if erros:
        print("Erros (responder e manter_fontes):")
        for q, veio in erros:
            print(f"  {q['id']} [{q['acao']}/{q['categoria']}] {q['pergunta']}")
            print(f"    esperado: {q['fonte']} {q['item']}")
            print(f"    veio: {', '.join(veio) or '(nada)'}")
    ok, n = por_acao["responder"]
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())

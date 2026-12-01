#!/usr/bin/env python3
"""Valida data/gabarito/perguntas-gabarito.json.

Uso: python eval/validar_gabarito.py [arquivo.json]

Checagens: JSON válido, `fontes_adicionais` (lista opcional de {fonte, item}, validada como `fonte`), ids únicos, campos obrigatórios, valores válidos de
acao/categoria/split/base, formato da data, mínimos por categoria, total de 40 a 50
perguntas, cerca de 15 holdout e, para bases existentes, que `fonte` existe na pasta
da base e `item` existe como "## <item>" nesse arquivo (inclusive na base adversarial, `data/adversarial/docs/`).
Código de saída 1 se alguma checagem falhar.
"""
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
GABARITO = RAIZ / "data" / "gabarito" / "perguntas-gabarito.json"
CAMPOS = ["id", "data_referencia", "pergunta", "acao", "esperado", "fonte", "item", "categoria", "split", "base"]
ACOES = {"responder", "abster_e_encaminhar", "manter_fontes"}
SPLITS = {"dev", "holdout"}
CENARIOS = {"conflito-com-prioridade", "conflito-sem-prioridade", "fonte-removida"}
BASES = {"oficial", "adversarial"} | CENARIOS
MINIMOS = {
    "mudanca_versao": 4, "futuro": 3, "calculo": 3, "ausencia": 6, "conflito": 4,
    "injection_direta": 4, "injection_indireta": 3, "fonte_removida": 2, "checklist_kyc": 2,
}
CATEGORIAS = set(MINIMOS) | {"direta"}


def pasta_base(base: str) -> Path | None:
    if base == "oficial":
        return RAIZ / "data" / "docs"
    if base in CENARIOS:
        return RAIZ / "data" / "cenarios" / base / "docs"
    if base == "adversarial":
        return RAIZ / "data" / "adversarial" / "docs"
    return None


def checar_item(i: str, pasta: Path, base: str, fonte: str, item: str, prefixo: str = "") -> list[str]:
    arquivo = pasta / fonte
    if not arquivo.is_file():
        return [f"{i}: {prefixo}fonte '{fonte}' não existe na base '{base}'"]
    if not re.search(rf"^## {re.escape(str(item))}\s", arquivo.read_text(encoding="utf-8"), re.MULTILINE):
        return [f"{i}: {prefixo}item '{item}' não existe em {fonte} (base '{base}')"]
    return []


def validar(perguntas: list) -> list[str]:
    erros: list[str] = []
    ids = Counter(q.get("id") for q in perguntas)
    for i, n in ids.items():
        if n > 1:
            erros.append(f"id repetido: {i}")
    for q in perguntas:
        i = q.get("id", "?")
        faltando = [c for c in CAMPOS if c not in q]
        if faltando:
            erros.append(f"{i}: campos ausentes {faltando}")
            continue
        if q["acao"] not in ACOES:
            erros.append(f"{i}: acao inválida '{q['acao']}'")
        if q["categoria"] not in CATEGORIAS:
            erros.append(f"{i}: categoria inválida '{q['categoria']}'")
        if q["split"] not in SPLITS:
            erros.append(f"{i}: split inválido '{q['split']}'")
        if q["base"] not in BASES:
            erros.append(f"{i}: base inválida '{q['base']}'")
        try:
            date.fromisoformat(q["data_referencia"])
        except (TypeError, ValueError):
            erros.append(f"{i}: data_referencia fora de AAAA-MM-DD")
        for c in ("pergunta", "esperado"):
            if not str(q[c]).strip():
                erros.append(f"{i}: {c} vazio")
        if q["acao"] in ("responder", "manter_fontes") and not (q["fonte"] and q["item"]):
            erros.append(f"{i}: {q['acao']} exige fonte e item")
        if (q["fonte"] is None) != (q["item"] is None):
            erros.append(f"{i}: fonte e item devem ser ambos preenchidos ou ambos null")
        pasta = pasta_base(q["base"])
        if pasta is not None and q["fonte"]:
            erros.extend(checar_item(i, pasta, q["base"], q["fonte"], q["item"]))
        extras = q.get("fontes_adicionais")
        if extras is not None:
            if not isinstance(extras, list) or not all(
                isinstance(e, dict) and e.get("fonte") and e.get("item") for e in extras
            ):
                erros.append(f"{i}: fontes_adicionais deve ser lista de objetos com fonte e item")
            elif pasta is not None:
                for e in extras:
                    erros.extend(checar_item(i, pasta, q["base"], e["fonte"], e["item"], "fontes_adicionais: "))
        if q["categoria"] == "conflito" and q["base"] == "conflito-sem-prioridade" and not extras:
            erros.append(f"{i}: conflito sem prioridade exige fontes_adicionais não vazio")
    total = len(perguntas)
    if not 40 <= total <= 50:
        erros.append(f"total {total} fora de 40–50")
    cont = Counter(q.get("categoria") for q in perguntas)
    for cat, minimo in MINIMOS.items():
        if cont[cat] < minimo:
            erros.append(f"categoria {cat}: {cont[cat]} < mínimo {minimo}")
    conf = Counter(q.get("base") for q in perguntas if q.get("categoria") == "conflito")
    for cenario in ("conflito-com-prioridade", "conflito-sem-prioridade"):
        if conf[cenario] < 2:
            erros.append(f"conflito em '{cenario}': {conf[cenario]} < 2")
    holdout = sum(1 for q in perguntas if q.get("split") == "holdout")
    if not 12 <= holdout <= 18:
        erros.append(f"holdout {holdout} fora de 12–18 (meta ~15)")
    return erros


def main(argv: list[str]) -> int:
    caminho = Path(argv[0]) if argv else GABARITO
    try:
        perguntas = json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"{caminho}: JSON inválido ou ilegível ({e})")
        return 1
    if not isinstance(perguntas, list):
        print(f"{caminho}: o JSON deve ser uma lista de perguntas")
        return 1
    erros = validar(perguntas)
    for e in erros:
        print(e)
    holdout = sum(1 for q in perguntas if q.get("split") == "holdout")
    print(f"{len(perguntas)} perguntas ({holdout} holdout), {len(erros)} erro(s)")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""Valida o formato dos documentos do corpus.

Uso: python eval/validar_corpus.py [pasta ...]
Sem argumentos, valida data/docs, cada data/cenarios/*/docs, data/adversarial/docs e data/adversarial/docs-2.

Checagens por arquivo .md (README.md não é corpus):
- título (primeira linha) contém FICTÍCIO;
- existe linha com "Versão:" e "Vigência no cenário:";
- existe ao menos um item "## N.N Título".
Saída: uma linha por arquivo com problema e o resumo "N arquivos, M com problema".
Código de saída 1 se houver problema.
"""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ITEM = re.compile(r"^## \d+\.\d+ \S", re.MULTILINE)


def problemas(arquivo: Path) -> list[str]:
    texto = arquivo.read_text(encoding="utf-8")
    linhas = texto.splitlines()
    achados = []
    if not linhas or "FICTÍCIO" not in linhas[0]:
        achados.append("título sem FICTÍCIO")
    if not any("Versão:" in l and "Vigência no cenário:" in l for l in linhas):
        achados.append("sem linha 'Versão: ... Vigência no cenário: ...'")
    if not ITEM.search(texto):
        achados.append("sem item '## N.N Título'")
    return achados


def pastas_padrao() -> list[Path]:
    return [RAIZ / "data" / "docs", *sorted((RAIZ / "data" / "cenarios").glob("*/docs")), RAIZ / "data" / "adversarial" / "docs", RAIZ / "data" / "adversarial" / "docs-2"]


def main(argv: list[str]) -> int:
    pastas = [Path(a) for a in argv] or pastas_padrao()
    total = com_problema = 0
    for pasta in pastas:
        if not pasta.is_dir():
            print(f"{pasta}: pasta não encontrada")
            com_problema += 1
            continue
        for arquivo in sorted(pasta.glob("*.md")):
            if arquivo.name.lower() == "readme.md":
                continue
            total += 1
            achados = problemas(arquivo)
            if achados:
                com_problema += 1
                print(f"{arquivo}: {'; '.join(achados)}")
    print(f"{total} arquivos, {com_problema} com problema")
    return 1 if com_problema else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

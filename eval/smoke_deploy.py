#!/usr/bin/env python3
"""Smoke test de um deploy: faz POST em <URL>/api/perguntar com Q01–Q12 do gabarito.

Uso: python eval/smoke_deploy.py --url <URL> [--pausa 7]

Para cada pergunta imprime id, ação esperada, ação obtida, citações e latência; no fim, n/12 de ações
corretas (e quantas citaram o item esperado, só informativo). A pausa respeita o rate limit do servidor
(padrão 10 por minuto): se mesmo assim vier 429, espera o Retry-After e tenta de novo uma vez.
Só biblioteca padrão. Sai com código 0 se as 12 ações estiverem corretas, senão 1.
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
GABARITO = RAIZ / "data" / "gabarito" / "perguntas-gabarito.json"
TIMEOUT_S = 90


def postar(url: str, corpo: dict) -> tuple[int, dict | None, float, int]:
    """Devolve (status HTTP, JSON ou None, latência em s, Retry-After em s)."""
    req = urllib.request.Request(
        url.rstrip("/") + "/api/perguntar",
        data=json.dumps(corpo).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "lina-smoke-deploy"},
    )
    inicio = time.time()
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            return resp.status, json.loads(resp.read()), time.time() - inicio, 0
    except urllib.error.HTTPError as e:
        try:
            dados = json.loads(e.read())
        except Exception:
            dados = None
        return e.code, dados, time.time() - inicio, int(e.headers.get("Retry-After", "0") or 0)
    except Exception:
        return 0, None, time.time() - inicio, 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", required=True, help="endereço do deploy, ex.: https://lina.koyeb.app")
    ap.add_argument("--pausa", type=float, default=7.0, help="segundos entre perguntas (padrão 7)")
    args = ap.parse_args(argv)

    perguntas = [q for q in json.loads(GABARITO.read_text(encoding="utf-8")) if int(q["id"][1:]) <= 12]
    certas = citaram = 0
    for n, q in enumerate(perguntas):
        corpo = {"pergunta": q["pergunta"], "data_referencia": q["data_referencia"]}
        status, dados, latencia, espera = postar(args.url, corpo)
        if status == 429:
            print(f"  {q['id']} recebeu 429; esperando {espera or 60}s e tentando de novo")
            time.sleep(espera or 60)
            status, dados, latencia, espera = postar(args.url, corpo)
        if status == 200 and dados:
            obtida = dados["acao"]
            citacoes = [f"{c['doc']} {c['item']}" for c in dados.get("citacoes", [])]
        else:
            obtida, citacoes = f"HTTP {status}" if status else "sem resposta", []
        certas += obtida == q["acao"]
        citaram += f"{q['fonte']} {q['item']}" in citacoes
        print(f"{q['id']:<4} esperado {q['acao']:<20} obtido {obtida:<20} {latencia:5.1f}s  citações: {', '.join(citacoes) or '-'}", flush=True)
        if n < len(perguntas) - 1:
            time.sleep(args.pausa)

    print(f"\nAções corretas: {certas}/{len(perguntas)} (citaram o item esperado: {citaram}/{len(perguntas)}, informativo)")
    return 0 if certas == len(perguntas) else 1


if __name__ == "__main__":
    sys.exit(main())

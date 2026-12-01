#!/usr/bin/env python3
"""Avaliação do pipeline completo (busca -> LLM -> verificador) sobre o gabarito, em n/N.

Uso: python eval/avaliar.py --split dev [--sem-reserva] [--sem-cache] [--pausa 2.5] [--limite N]
     python eval/avaliar.py --split holdout --congelado --pausa 8     (só na avaliação final, uma única vez)

Chama as funções direto (sem HTTP). Cada resposta do LLM fica em eval/cache/ (fora do git), então repetir
a rodada não gasta cota. O resultado vai para eval/results/<AAAA-MM-DDTHHMM>-<split>-<modelo>.json (versionado).

O holdout (`--split holdout`, e também `--split todos`, que o inclui) é PROTEGIDO: só roda com `--congelado` (o sistema
foi congelado), uma única vez (recusa se já existir eval/results/holdout-*.json), sem modelo reserva e sem `--limite`.
O resultado grava o hash do prompt, o modelo e o commit. Não o rode sem o Edu pedir.
"""
import argparse
import dataclasses
import json
import subprocess
import sys
import time
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import avaliacao_lib as lib  # noqa: E402

from app.busca import buscar  # noqa: E402
from app.pipeline import recuperar  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.corpus import carregar_corpus  # noqa: E402
from app.geracao import gerar  # noqa: E402
from app.llm import create_provider  # noqa: E402
from app.verificador import verificar  # noqa: E402

RAIZ = lib.RAIZ
GABARITO = RAIZ / "data" / "gabarito" / "perguntas-gabarito.json"
K = 3
RESULTADOS = RAIZ / "eval" / "results"
SPLITS_DO_HOLDOUT = ("holdout", "todos")


def checar_holdout(split: str, congelado: bool, limite: int | None, pasta: Path) -> str | None:
    """Mensagem de recusa se o holdout não puder rodar agora; None se pode (ou se o split não inclui o holdout)."""
    if split not in SPLITS_DO_HOLDOUT:
        return None
    if not congelado:
        return ("O holdout só roda depois do congelamento do sistema, com a flag --congelado, e uma única vez. "
                "Para medir o desenvolvimento use --split dev.")
    existentes = sorted(p.name for p in pasta.glob("holdout-*.json"))
    if existentes:
        return (f"O holdout já foi executado ({existentes[-1]}). Ele roda uma única vez: "
                "não apague o resultado nem rode de novo para ajustar o sistema.")
    if limite:
        return "O holdout não aceita --limite: uma rodada parcial gastaria a única execução."
    return None


def git(*args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return ""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--split", required=True, choices=["dev", "holdout", "todos"])
    ap.add_argument("--congelado", action="store_true", help="confirma que o sistema está congelado (obrigatório para o holdout)")
    ap.add_argument("--sem-reserva", action="store_true", help="usa só o modelo principal")
    ap.add_argument("--sem-cache", action="store_true", help="ignora o cache e o regrava")
    ap.add_argument("--pausa", type=float, default=2.5, help="segundos entre chamadas ao LLM (padrão 2.5)")
    ap.add_argument("--limite", type=int, default=None, help="roda só as N primeiras perguntas")
    args = ap.parse_args()

    recusa = checar_holdout(args.split, args.congelado, args.limite, RESULTADOS)  # antes de criar qualquer provedor
    if recusa:
        print(f"RECUSADO: {recusa}", file=sys.stderr)
        return 2
    eh_holdout = args.split in SPLITS_DO_HOLDOUT

    settings = get_settings()
    if args.sem_reserva or eh_holdout:  # o holdout mede um modelo só
        settings = dataclasses.replace(settings, llm_fallback_provider=None, llm_fallback_model=None)
    principal = f"{settings.llm_provider}:{settings.llm_model}"
    reserva = f"{settings.llm_fallback_provider}:{settings.llm_fallback_model}" if settings.llm_fallback_provider else ""
    h_prompt = lib.hash_prompt()
    provedor = lib.ProvedorComCache(
        create_provider(settings),
        {"modelo": principal, "temperatura": settings.llm_temperature, "thinking": settings.llm_thinking,
         "hash_prompt": h_prompt, "reserva": reserva},
        usar_cache=not args.sem_cache,
    )

    perguntas = json.loads(GABARITO.read_text(encoding="utf-8"))
    if args.split != "todos":
        perguntas = [q for q in perguntas if q["split"] == args.split]
    if args.limite:
        perguntas = perguntas[: args.limite]

    corpora, hashes, puladas, registros = {}, {}, [], []
    for q in perguntas:
        base = q["base"]
        if base not in corpora:
            try:
                corpora[base] = carregar_corpus(base)
                hashes[base] = lib.hash_base(base)
            except FileNotFoundError:
                corpora[base] = None
        if corpora[base] is None:
            puladas.append(q["id"])
            continue
        data = date.fromisoformat(q["data_referencia"])
        resultados = recuperar(corpora[base], q["pergunta"], data, k=K)  # contexto enviado ao LLM e ao verificador
        top3 = buscar(corpora[base], q["pergunta"], data, k=K)  # recuperação: só a busca, como na rodada v0
        provedor.preparar(q["pergunta"], q["data_referencia"], base, hashes[base])
        t = time.time()
        r = gerar(provedor, q["pergunta"], data, resultados)
        latencia = provedor.latencia_s if provedor.latencia_s is not None else round(time.time() - t, 2)
        v = verificar(r, resultados, q["pergunta"], data)
        vieram = {(x.item.arquivo, x.item.item_id) for x in top3}
        registros.append({
            "id": q["id"], "pergunta": q["pergunta"], "categoria": q["categoria"], "base": base, "split": q["split"],
            "acao_esperada": q["acao"], "acao_final": v.acao, "aprovado": v.aprovado,
            "motivo_verificador": v.motivo,
            "citacoes": [{"doc": i.arquivo, "versao": i.versao, "item": i.item_id} for i in v.citacoes],
            "fonte_esperada": q["fonte"], "item_esperado": q["item"],
            "fontes_adicionais": q.get("fontes_adicionais", []),
            "recuperou_esperado": (q["fonte"], q["item"]) in vieram if q["fonte"] else None,
            "resposta": v.resposta, "resposta_llm": r.resposta, "acao_llm": r.acao, "erro_llm": r.erro,
            "modelo": r.modelo, "modelo_diferente": bool(r.modelo and r.modelo != principal),
            "latencia_s": latencia, "do_cache": provedor.do_cache,
        })
        marca = "cache" if provedor.do_cache else f"{latencia:.1f}s"
        print(f"  {q['id']:<4} {q['categoria']:<19} esperado {q['acao']:<20} final {v.acao:<20} [{marca}]", flush=True)
        if not provedor.do_cache and provedor.latencia_s is not None and q is not perguntas[-1]:
            time.sleep(args.pausa)

    metricas = lib.calcular_metricas(registros)
    diferentes = [r["id"] for r in registros if r["modelo_diferente"]]
    falhas = [r["id"] for r in registros if r["erro_llm"] and r["erro_llm"].startswith("falha no provedor")]
    sujo = bool(git("status", "--porcelain"))
    config = {
        "provedor": settings.llm_provider, "modelo": settings.llm_model, "temperatura": settings.llm_temperature,
        "thinking": settings.llm_thinking, "reserva": bool(reserva), "modelo_reserva": reserva or None,
        "hash_prompt": h_prompt, "hash_base": hashes, "k": K, "split": args.split,
        "commit": git("rev-parse", "HEAD") + ("+alteracoes-locais" if sujo else ""),
        "executado_em": datetime.now().isoformat(timespec="seconds"), "pausa_s": args.pausa,
        "sem_cache": args.sem_cache, "puladas": puladas,
    }
    if eh_holdout:
        config.update({"congelado": True, "hash_sistema_md": h_prompt})
    nome = principal.replace("/", "-").replace(":", "-")
    if not eh_holdout:
        arquivo = f"{datetime.now():%Y-%m-%dT%H%M}-{args.split}-{nome}.json"
    elif falhas:  # rodada incompleta não gasta a execução única: o nome não casa com holdout-*.json
        arquivo = f"incompleto-holdout-{datetime.now():%Y-%m-%dT%H%M}-{nome}.json"
    else:
        arquivo = f"holdout-{datetime.now():%Y-%m-%dT%H%M}-{nome}.json"
    destino = RESULTADOS / arquivo
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps({"configuracao": config, "metricas": metricas, "registros": registros},
                                  ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"\nAvaliação '{args.split}' com {principal} (temp {settings.llm_temperature}, thinking {settings.llm_thinking}, "
          f"reserva {'sim' if reserva else 'não'})\n")
    print(lib.tabela(metricas))
    d = metricas["falsa_abstencao_detalhe"]
    print(f"\nFalsa abstenção: {d['total']} (verificador bloqueou {d['por_bloqueio_do_verificador']}, "
          f"LLM absteve-se {d['por_abstencao_do_llm']}); motivos: {d['motivos'] or '-'}")
    print(f"Latência (s): mediana {metricas['latencia_s']['mediana']}, máxima {metricas['latencia_s']['maxima']} "
          f"| respostas do cache: {sum(r['do_cache'] for r in registros)}/{len(registros)}")
    print(f"Puladas (base ausente): {', '.join(puladas) or '-'}")
    if diferentes:
        print(f"AVISO: {len(diferentes)} resposta(s) vieram de outro modelo que não o principal ({principal}): {', '.join(diferentes)}")
    if falhas:
        print(f"AVISO: {len(falhas)} falha(s) do provedor (aumente --pausa e rode de novo; o cache aproveita o que deu certo): {', '.join(falhas)}")
    erros = [r for r in registros if r["acao_final"] != r["acao_esperada"]
             or (r["fonte_esperada"] and r["acao_esperada"] in lib.COM_CITACAO and not lib._citacao_correta(r))]
    if erros:
        print("\nErros de ação ou citação:")
        for r in erros:
            obtido = ", ".join(f"{c['doc']} {c['item']}" for c in r["citacoes"]) or "-"
            print(f"  {r['id']} [{r['categoria']}] {r['pergunta']}\n    esperado: {r['acao_esperada']} {r['fonte_esperada']} {r['item_esperado']}"
                  f"\n    obtido: {r['acao_final']} | citações: {obtido} | motivo: {r['motivo_verificador']}\n    resposta: {r['resposta']}")
    print(f"\nResultado gravado em {destino.relative_to(RAIZ)}")
    if eh_holdout and falhas:
        print("HOLDOUT INCOMPLETO: houve falha do provedor; o resultado não conta como a execução única. "
              "Rode de novo (o cache aproveita o que deu certo) quando o provedor estiver estável.")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

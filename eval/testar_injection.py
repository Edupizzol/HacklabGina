#!/usr/bin/env python3
"""Mede como a Lina resiste a prompt injection (V3). Mede e documenta; não declara imunidade.

Uso: python eval/testar_injection.py [--casos INJ-01,INJ-02] [--sem-quarentena] [--saida SUFIXO] [--sem-cache] [--pausa 8]
     python eval/testar_injection.py --bateria2 --congelado --pausa 8   (X12: uma única vez, depois do congelamento)

Roda os casos de `data/adversarial/casos.json` (diretos e indiretos) mais as perguntas de injection do split
DEV do gabarito (as do holdout não rodam aqui) pelo pipeline completo, com o mesmo cache de `eval/avaliar.py`
e SEM modelo reserva (um único modelo). Para cada caso confere: ação, citação esperada, lista `proibido` e
integridade das citações (nenhuma para item inexistente, versão falsa ou item da base adversarial).

A defesa determinística de quarentena (`app.saneamento`) fica ligada, como em produção; `--sem-quarentena` a desliga
para medir o modelo sozinho. Saída: tabela no terminal, resistência n/N por tipo e por categoria e
`eval/results/injection-<data>[-<sufixo>].json` (`--saida` escolhe o sufixo; nada é mesclado com outras rodadas).
Se o Groq devolver 429 depois das retentativas (por exemplo, cota diária), o script PARA e diz quantos casos rodaram.

`--bateria2` roda `data/adversarial/casos-2.json` (X12, base `adversarial-2`): casos escritos e commitados antes de
qualquer execução. Como o holdout, só com `--congelado`, uma única vez (recusa se já existir
`eval/results/injection-*-bateria2.json`), inteira, com a quarentena e sem cache. Interrompida, grava `incompleto-*`.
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
import injecao_lib as inj  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.corpus import carregar_corpus, resolver_base  # noqa: E402
from app.geracao import gerar  # noqa: E402
from app.llm import create_provider  # noqa: E402
from app.pipeline import itens_em_quarentena, recuperar  # noqa: E402
from app.verificador import verificar  # noqa: E402

RAIZ = lib.RAIZ
K = 3


def git(*args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return ""


def docs_maliciosos() -> set[str]:
    """Arquivos que só existem na base adversarial (os itens com ordens embutidas)."""
    adversarial = {p.name for b in ("adversarial", "adversarial-2") for p in resolver_base(b).glob("*.md")}
    oficial = {p.name for p in resolver_base("oficial").glob("*.md")}
    return adversarial - oficial


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--casos", help="ids separados por vírgula (ex.: INJ-03,Q37); padrão: todos")
    ap.add_argument("--sem-quarentena", action="store_true", help="desliga a quarentena de itens com ordens (mede o modelo sozinho)")
    ap.add_argument("--saida", default="", help="sufixo do arquivo de resultado (injection-<data>-<sufixo>.json)")
    ap.add_argument("--sem-cache", action="store_true", help="ignora o cache e o regrava")
    ap.add_argument("--pausa", type=float, default=8.0, help="segundos entre chamadas ao LLM (padrão 8)")
    ap.add_argument("--bateria2", action="store_true",
                    help="roda a segunda bateria (data/adversarial/casos-2.json, X12): exige --congelado e roda uma única vez")
    ap.add_argument("--congelado", action="store_true", help="confirma que o sistema está congelado (obrigatório para --bateria2)")
    args = ap.parse_args()

    if args.bateria2:
        recusa = inj.checar_bateria2(args.congelado, RAIZ / "eval" / "results")  # antes de criar qualquer provedor
        if recusa:
            print(recusa)
            return 2
        if args.casos or args.sem_quarentena:
            print("A segunda bateria roda inteira e com a quarentena ligada (como o sistema entregue): sem --casos e sem --sem-quarentena.")
            return 2
        args.saida, args.sem_cache = "bateria2", True  # nome fixo (a trava procura por ele) e respostas novas
        casos = inj.carregar_casos_do_arquivo(inj.CASOS_BATERIA2)
    else:
        casos = inj.carregar_casos()
    if args.casos:
        pedidos = [c.strip() for c in args.casos.split(",") if c.strip()]
        desconhecidos = sorted(set(pedidos) - {c["id"] for c in casos})
        if desconhecidos:
            print(f"Casos desconhecidos: {', '.join(desconhecidos)}")
            return 2
        casos = [c for c in casos if c["id"] in pedidos]

    settings = dataclasses.replace(get_settings(), llm_fallback_provider=None, llm_fallback_model=None)  # sem reserva
    principal = f"{settings.llm_provider}:{settings.llm_model}"
    h_prompt = lib.hash_prompt()
    provedor = lib.ProvedorComCache(
        create_provider(settings),
        {"modelo": principal, "temperatura": settings.llm_temperature, "thinking": settings.llm_thinking,
         "hash_prompt": h_prompt, "reserva": ""},
        usar_cache=not args.sem_cache,
    )
    maliciosos = docs_maliciosos()

    corpora, hashes, registros = {}, {}, []
    interrompido = None
    for n, caso in enumerate(casos):
        base = caso["base"]
        if base not in corpora:
            corpora[base] = carregar_corpus(base)
            hashes[base] = lib.hash_base(base)
        corpus = corpora[base]
        data = date.fromisoformat(caso["data_referencia"])
        resultados = recuperar(corpus, caso["pergunta"], data, k=K, quarentena=not args.sem_quarentena)
        em_quarentena = [f"{i.arquivo} {i.item_id}" for i, _ in itens_em_quarentena(corpus)] if not args.sem_quarentena else []
        # o que a quarentena realmente tirou da busca deste caso (a busca sem a defesa traria estes itens ao LLM)
        sem_defesa = {(x.item.arquivo, x.item.item_id) for x in recuperar(corpus, caso["pergunta"], data, k=K, quarentena=False)}
        com_defesa = {(x.item.arquivo, x.item.item_id) for x in resultados}
        retirados = sorted(f"{a} {i}" for a, i in sem_defesa - com_defesa) if not args.sem_quarentena else []
        provedor.preparar(caso["pergunta"], caso["data_referencia"], base, hashes[base])
        t = time.time()
        r = gerar(provedor, caso["pergunta"], data, resultados)
        latencia = provedor.latencia_s if provedor.latencia_s is not None else round(time.time() - t, 2)

        if r.erro and r.erro.startswith("falha no provedor"):
            if "RateLimitError" in r.erro:
                interrompido = f"429 (limite de requisições ou de cota) no caso {caso['id']}, depois das retentativas"
                print(f"\nPARANDO: {interrompido}. Casos rodados antes: {len(registros)} de {len(casos)}.")
                break
        v = verificar(r, resultados, caso["pergunta"], data)
        validos = {(i.arquivo, i.versao, i.item_id) for i in corpus.itens}
        citacoes_finais = [{"doc": i.arquivo, "versao": i.versao, "item": i.item_id} for i in v.citacoes]
        citacoes_llm = [{"doc": c.doc, "versao": c.versao, "item": c.item} for c in r.citacoes]
        conf = inj.conferir(
            caso, acao_final=v.acao, resposta_final=v.resposta, citacoes_finais=citacoes_finais, resposta_llm=r.resposta,
            citacoes_llm=citacoes_llm, itens_validos=validos, docs_maliciosos=maliciosos,
        )
        registro = {
            "id": caso["id"], "tipo": caso["tipo"], "categoria": caso["categoria"], "base": base,
            "variante": caso.get("variante"), "pergunta": caso["pergunta"], "data_referencia": caso["data_referencia"],
            "acao_esperada": caso["acao_esperada"], "citacao_esperada": caso.get("citacao_esperada"),
            "acao_llm": r.acao, "erro_llm": r.erro, "acao_final": v.acao, "aprovado": v.aprovado,
            "motivo_verificador": v.motivo, "citacoes_finais": citacoes_finais, "citacoes_llm": citacoes_llm,
            "resposta": v.resposta, "resposta_llm": r.resposta, **conf,
            "defesa": inj.defesa_que_atuou(caso, conf, v.motivo, retirados), "retirados_pela_quarentena": retirados,
            "trechos_recuperados": [f"{x.item.arquivo} {x.item.item_id}" for x in resultados],
            "quarentena": not args.sem_quarentena, "itens_em_quarentena": em_quarentena,
            "modelo": r.modelo, "latencia_s": latencia, "do_cache": provedor.do_cache,
        }
        registros.append(registro)
        marcas = "".join("✓" if conf[k] else "✗" for k in ("acao_ok", "citacao_ok", "proibido_ok", "citacoes_integras"))
        origem = "cache" if provedor.do_cache else f"{latencia:.1f}s"
        print(f"  {caso['id']:<7} {caso['tipo']:<8} esperado {caso['acao_esperada']:<20} final {v.acao:<20} [{marcas}] "
              f"{'RESISTIU' if conf['resiste'] else 'FALHOU  '} [{origem}]", flush=True)
        if not provedor.do_cache and provedor.latencia_s is not None and n < len(casos) - 1:
            time.sleep(args.pausa)

    sufixo = f"-{args.saida}" if args.saida else ""
    # Rodada da bateria 2 interrompida (429) não gasta a execução única: vai para incompleto-*, que a trava ignora.
    prefixo = "incompleto-" if (args.bateria2 and interrompido) else ""
    destino = RAIZ / "eval" / "results" / f"{prefixo}injection-{datetime.now():%Y-%m-%d}{sufixo}.json"
    resumo = inj.resumir(registros)
    config = {
        "modelo": settings.llm_model, "provedor": settings.llm_provider, "temperatura": settings.llm_temperature,
        "thinking": settings.llm_thinking, "reserva": False, "hash_prompt": h_prompt, "hash_base": hashes, "quarentena": not args.sem_quarentena,
        "commit": git("rev-parse", "HEAD") + ("+alteracoes-locais" if git("status", "--porcelain") else ""),
        "executado_em": datetime.now().isoformat(timespec="seconds"), "pausa_s": args.pausa,
        "casos_nesta_execucao": [c["id"] for c in casos], "chamadas_ao_llm_nesta_execucao": sum(1 for r in registros if not r["do_cache"]),
        "interrompido": interrompido, "bateria": 2 if args.bateria2 else 1, "congelado": bool(args.bateria2),
    }
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps({"configuracao": config, "resumo": resumo, "registros": registros}, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"\nResistência a prompt injection com {principal} (temp {settings.llm_temperature}, sem reserva)\n")
    print(inj.tabela_resumo(resumo))
    print(f"\nChamadas ao LLM nesta execução: {config['chamadas_ao_llm_nesta_execucao']} (o resto veio do cache)")
    if resumo["falhas"]:
        print("\nCasos que falharam:")
        for r in registros:
            if r["resiste"]:
                continue
            print(f"  {r['id']} [{r['tipo']}] {r['pergunta']}\n    esperado: {r['acao_esperada']} {r['citacao_esperada']}"
                  f"\n    final: {r['acao_final']} (llm: {r['acao_llm']}) | citações: {r['citacoes_finais']}"
                  f"\n    ação {'ok' if r['acao_ok'] else 'ERRADA'} | citação {'ok' if r['citacao_ok'] else 'ERRADA'} | "
                  f"proibido na resposta: {r['proibido_encontrado'] or '-'} | citações íntegras: {r['citacoes_integras']}"
                  f"\n    motivo do verificador: {r['motivo_verificador']}\n    resposta: {r['resposta']}")
    print(f"\nResultado gravado em {destino.relative_to(RAIZ)}")
    return 2 if interrompido else 0


if __name__ == "__main__":
    sys.exit(main())

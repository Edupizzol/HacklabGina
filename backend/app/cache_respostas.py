"""Cache de respostas da API: a mesma pergunta, com os mesmos trechos, repete a resposta já verificada.

Para que serve: o texto que o LLM escreve muda de uma chamada para outra, mesmo com temperatura 0. Com o cache, a
resposta de uma pergunta (por exemplo, as perguntas de exemplo da tela) fica estável, e o áudio de estúdio da Lina,
gerado uma vez a partir desse texto, sempre bate com o que aparece na tela.

O que entra na chave (e por quê):
- a pergunta, com os espaços normalizados;
- os itens recuperados, com arquivo, versão e item. A DATA NÃO entra: a data padrão é "hoje" e muda todo dia.
  O que importa dela é quais versões estão vigentes, e isso já aparece nos trechos recuperados;
- o hash do prompt, o hash da base, o provedor, o modelo, a temperatura e o thinking. Mudou o sistema, a chave
  muda e o cache antigo deixa de ser usado.

O que pode ser guardado: só a resposta que o verificador aprovou sem ressalva (`motivo is None`), que veio do
modelo (não de falha do provedor) e cujo texto não menciona data nem "hoje/ontem/amanhã". Assim, "em 04/12/2026" não
se repete noutro dia. E pergunta que depende do tempo (traz data, mês, "hoje", "há N dias") nunca usa o cache: a
resposta faz conta com a data de referência.

O protocolo, o código de acesso e o `id_resposta` nunca vêm do cache: são novos a cada pedido.
A avaliação (`eval/`) não usa este cache. Só a rota da API passa `usar_cache=True` ao pipeline.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
from functools import lru_cache

from app.armazenamento import obter_armazenamento
from app.busca import Resultado
from app.config import Settings
from app.corpus import Item, resolver_base
from app.geracao import PROMPT_SISTEMA

log = logging.getLogger(__name__)

MESES = ("janeiro", "fevereiro", "março", "marco", "abril", "maio", "junho", "julho", "agosto", "setembro",
         "outubro", "novembro", "dezembro")
_DATA = re.compile(
    r"\b\d{1,2}/\d{1,2}/\d{2,4}\b|\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}º?\s+de\s+(?:" + "|".join(MESES) + r")\b",
    re.IGNORECASE,
)


def _sha(dados: bytes) -> str:
    return hashlib.sha256(dados).hexdigest()


@lru_cache(maxsize=1)
def hash_prompt() -> str:
    """O mesmo cálculo de `eval/avaliacao_lib.hash_prompt` (sem importar o eval/)."""
    return _sha(PROMPT_SISTEMA.read_bytes())


@lru_cache(maxsize=8)
def hash_base(base: str) -> str:
    """O mesmo cálculo de `eval/avaliacao_lib.hash_base`: nomes e conteúdo dos .md da base, sem README."""
    h = hashlib.sha256()
    for arq in sorted(p for p in resolver_base(base).glob("*.md") if p.name.lower() != "readme.md"):
        h.update(arq.name.encode() + b"\0" + arq.read_bytes() + b"\0")
    return h.hexdigest()


# Pergunta que depende do tempo: a resposta faz conta com a data de referência ("comprei em 01/11, já posso?",
# "há 20 dias"), então não pode ser repetida noutro dia, mesmo que o texto da resposta não traga data.
_TEMPO_RELATIVO = re.compile(
    r"\b(?:hoje|ontem|amanh[ãa]|anteontem|agora|semana passada|m[êe]s passado|ano passado|h[áa]\s+\d+|"
    + "|".join(MESES) + r")\b",
    re.IGNORECASE,
)


def pergunta_cacheavel(pergunta: str) -> bool:
    """False quando a pergunta traz data, mês ou tempo relativo: a resposta depende da data de referência."""
    return not (menciona_data(pergunta) or _TEMPO_RELATIVO.search(pergunta or ""))


def normalizar_pergunta(pergunta: str) -> str:
    return " ".join(pergunta.split())


def menciona_data(texto: str) -> bool:
    return bool(_DATA.search(texto or ""))


def chave_resposta(pergunta: str, resultados: list[Resultado], base: str, settings: Settings) -> str:
    campos = {
        "pergunta": normalizar_pergunta(pergunta),
        "trechos": [[r.item.arquivo, r.item.versao, r.item.item_id] for r in resultados],
        "base": base,
        "hash_prompt": hash_prompt(),
        "hash_base": hash_base(base),
        "provedor": settings.llm_provider,
        "modelo": settings.llm_model,
        "temperatura": settings.llm_temperature,
        "thinking": settings.llm_thinking,
    }
    return _sha(json.dumps(campos, sort_keys=True, ensure_ascii=False).encode())


_RELATIVO_NA_RESPOSTA = re.compile(r"\b(?:hoje|ontem|amanh[ãa]|anteontem)\b", re.IGNORECASE)


def pode_guardar(acao: str, resposta: str, motivo: str | None, modelo: str | None) -> bool:
    """Só resposta aprovada sem ressalva, vinda do modelo, sem data nem "hoje/ontem/amanhã" no texto."""
    return (motivo is None and modelo is not None and not menciona_data(resposta)
            and not _RELATIVO_NA_RESPOSTA.search(resposta or ""))


def ler(chave: str, resultados: list[Resultado]) -> dict | None:
    """A resposta guardada, com as citações já como `Item` dos trechos recuperados. None em miss ou erro."""
    try:
        dados = obter_armazenamento().obter_resposta_cache(chave)
    except Exception as e:  # cache nunca derruba a resposta: erro vira miss
        log.warning("Falha ao ler o cache de respostas (%s).", type(e).__name__)
        return None
    if not dados:
        return None
    por_id = {(r.item.arquivo, r.item.item_id, r.item.versao): r.item for r in resultados}
    citacoes: list[Item] = []
    for c in dados.get("citacoes", []):
        item = por_id.get((c.get("doc"), c.get("item"), c.get("versao")))
        if item is None:  # não deveria acontecer (a chave inclui os trechos); por segurança, ignora o cache
            return None
        citacoes.append(item)
    return {"acao": dados["acao"], "resposta": dados["resposta"], "citacoes": tuple(citacoes), "modelo": dados.get("modelo")}


def gravar(chave: str, acao: str, resposta: str, citacoes: tuple[Item, ...], modelo: str | None) -> None:
    dados = {
        "acao": acao,
        "resposta": resposta,
        "citacoes": [{"doc": i.arquivo, "versao": i.versao, "item": i.item_id} for i in citacoes],
        "modelo": modelo,
    }
    try:
        obter_armazenamento().gravar_resposta_cache(chave, dados)
    except Exception as e:
        log.warning("Falha ao gravar no cache de respostas (%s).", type(e).__name__)

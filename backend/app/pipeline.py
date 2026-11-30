"""Pipeline completo: busca -> LLM -> verificador. Devolve o contrato da API."""
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.busca import Resultado, buscar
from app.config import get_settings
from app.corpus import Corpus, carregar_corpus
from app.geracao import gerar
from app.llm.base import LLMProvider
from app.verificador import verificar

K = 3
# Regras de interpretação que vão sempre no contexto do LLM, se vigentes na data: (família, item).
# A prioridade documental (regulamento 9.1) decide conflitos, então não pode depender da busca.
GOVERNANCA = (("regulamento", "9.1"),)


@lru_cache
def corpus_da_base(base: str) -> Corpus:
    return carregar_corpus(base)


def recuperar(corpus: Corpus, pergunta: str, data: date, k: int = K) -> list[Resultado]:
    """Busca BM25 (top-k) mais os itens de GOVERNANCA vigentes na data, no fim, com score 0.0."""
    resultados = buscar(corpus, pergunta, data, k=k)
    presentes = {(r.item.familia, r.item.item_id) for r in resultados}
    for familia, item_id in GOVERNANCA:
        if (familia, item_id) in presentes:
            continue
        item = next((i for i in corpus.vigentes(data) if i.familia == familia and i.item_id == item_id), None)
        if item is not None:
            resultados.append(Resultado(item, 0.0))
    return resultados


def hoje_em_sao_paulo() -> date:
    try:
        fuso = ZoneInfo("America/Sao_Paulo")
    except ZoneInfoNotFoundError:  # sem tzdata no sistema: UTC-3 (o Brasil não tem horário de verão desde 2019)
        fuso = timezone(timedelta(hours=-3))
    return datetime.now(fuso).date()


def data_padrao() -> date:
    padrao = get_settings().data_referencia_padrao
    return date.fromisoformat(padrao) if padrao else hoje_em_sao_paulo()


def responder(pergunta: str, data_ref: date | None, provider: LLMProvider, base: str = "oficial") -> dict:
    data = data_ref or data_padrao()
    resultados = recuperar(corpus_da_base(base), pergunta, data, k=K)
    resposta_llm = gerar(provider, pergunta, data, resultados)
    v = verificar(resposta_llm, resultados, pergunta, data)
    return {
        "acao": v.acao,
        "resposta": v.resposta,
        "citacoes": [
            {
                "doc": i.arquivo,
                "versao": i.versao,
                "item": i.item_id,
                "titulo": i.titulo,
                "documento": i.titulo_documento,
                "trecho": i.texto,
            }
            for i in v.citacoes
        ],
        "data_referencia": data.isoformat(),
        "encaminhado": v.acao == "abster_e_encaminhar",
        "motivo_verificador": v.motivo,
        "modelo": resposta_llm.modelo,
    }

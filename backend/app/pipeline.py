"""Pipeline completo: busca -> LLM -> verificador. Devolve o contrato da API."""
import time
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.armazenamento import MAX_PERGUNTA_REGISTRADA, agora_iso, registrar_interacao
from app.busca import Resultado, buscar
from app.config import get_settings
from app.corpus import Corpus, Item, carregar_corpus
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


def _data_br(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def _sem_espacos_extras(texto: str) -> str:
    return " ".join(texto.split())


def aviso_de_mudanca(corpus: Corpus, item: Item, data: date) -> dict | None:
    """Aviso de regra alterada para um item citado, ou None.

    Só há aviso se o item existe na versão imediatamente anterior da família (a de `Corpus.versao_anterior`,
    nunca uma versão futura) e o texto mudou, comparado depois de normalizar espaços. `desde` é o início da
    vigência da versão citada; o fim da vigência anterior já vem calculado no `Item` (fim implícito).
    """
    if not item.vigente_em(data):
        return None
    anterior = corpus.versao_anterior(item.familia, item.item_id, data)
    if anterior is None or _sem_espacos_extras(anterior.texto) == _sem_espacos_extras(item.texto):
        return None
    vigencia = (
        f"{_data_br(anterior.inicio)} a {_data_br(anterior.fim)}"
        if anterior.fim
        else f"a partir de {_data_br(anterior.inicio)}"
    )
    return {
        "versao_anterior": anterior.versao,
        "vigencia_anterior": vigencia,
        "trecho_anterior": anterior.texto,
        "desde": _data_br(item.inicio),
    }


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
    inicio = time.monotonic()
    data = data_ref or data_padrao()
    corpus = corpus_da_base(base)
    resultados = recuperar(corpus, pergunta, data, k=K)
    resposta_llm = gerar(provider, pergunta, data, resultados)
    v = verificar(resposta_llm, resultados, pergunta, data)
    com_aviso = v.acao in ("responder", "manter_fontes")  # abstenção não tem aviso de mudança
    encaminhado = v.acao == "abster_e_encaminhar"
    # Log da resposta (sem IP, sem chave, pergunta truncada). Toda abstenção também entra na fila do humano.
    # Falha do armazenamento nunca derruba a resposta: registrar_interacao captura e devolve None.
    protocolo = registrar_interacao(
        {
            "quando": agora_iso(),
            "pergunta": pergunta[:MAX_PERGUNTA_REGISTRADA],
            "data_referencia": data.isoformat(),
            "trechos": [f"{r.item.arquivo} {r.item.item_id}" for r in resultados],
            "acao": v.acao,
            "citacoes": [{"doc": i.arquivo, "versao": i.versao, "item": i.item_id} for i in v.citacoes],
            "motivo_verificador": v.motivo,
            "modelo": resposta_llm.modelo,
            "latencia_s": round(time.monotonic() - inicio, 2),
        },
        encaminhar=encaminhado,
    )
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
                "mudanca": aviso_de_mudanca(corpus, i, data) if com_aviso else None,
            }
            for i in v.citacoes
        ],
        "data_referencia": data.isoformat(),
        "encaminhado": encaminhado,
        "protocolo": protocolo,  # id do item na fila do humano (só nas abstenções, e só se o armazenamento respondeu)
        "motivo_verificador": v.motivo,
        "modelo": resposta_llm.modelo,
    }

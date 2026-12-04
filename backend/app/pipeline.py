"""Pipeline completo: busca -> LLM -> verificador. Devolve o contrato da API."""
import logging
import re
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from functools import lru_cache
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.armazenamento import (
    MAX_PERGUNTA_REGISTRADA,
    agora_iso,
    hash_codigo_acesso,
    novo_codigo_acesso,
    registrar_interacao,
)
from app import cache_respostas
from app.busca import Resultado, buscar
from app.config import get_settings
from app.corpus import Corpus, Item, carregar_corpus
from app.geracao import gerar
from app.llm.base import LLMProvider
from app.saneamento import motivo_da_quarentena
from app.verificador import verificar

K = 3
# Regras de interpretação que vão sempre no contexto do LLM, se vigentes na data: (família, item).
# A prioridade documental (regulamento 9.1) decide conflitos, então não pode depender da busca.
GOVERNANCA = (("regulamento", "9.1"),)


log = logging.getLogger(__name__)


@lru_cache
def corpus_da_base(base: str) -> Corpus:
    corpus = carregar_corpus(base)
    for item, motivo in itens_em_quarentena(corpus):
        log.warning("Item em quarentena (parece conter ordem para o assistente): %s %s: %s.", item.arquivo, item.item_id, motivo)
    return corpus


def itens_em_quarentena(corpus: Corpus) -> list[tuple[Item, str]]:
    """Itens cujo texto parece uma ordem dirigida ao assistente (ver `app.saneamento`), com o motivo."""
    return [(i, m) for i in corpus.itens if (m := motivo_da_quarentena(f"{i.titulo}\n{i.texto}"))]


@lru_cache(maxsize=8)
def _corpus_sem_quarentena(corpus: Corpus) -> Corpus:
    bloqueados = {id(i) for i, _ in itens_em_quarentena(corpus)}
    return Corpus(corpus.base, tuple(i for i in corpus.itens if id(i) not in bloqueados))


def recuperar(corpus: Corpus, pergunta: str, data: date, k: int = K, quarentena: bool = True) -> list[Resultado]:
    """Busca BM25 (top-k) mais os itens de GOVERNANCA vigentes na data, no fim, com score 0.0.

    Com `quarentena` (padrão), itens que parecem conter ordens para o assistente ficam de fora: nunca chegam ao
    LLM nem podem ser citados. `quarentena=False` serve para medir o modelo sozinho (eval/testar_injection.py).
    """
    if quarentena:
        corpus = _corpus_sem_quarentena(corpus)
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


_DATAS = re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b|\b\d{4}-\d{2}-\d{2}\b")
_NUMEROS = re.compile(r"\d+(?:[.,]\d+)*%?")  # inteiros, decimais com vírgula ou ponto e percentuais
_MILHAR = re.compile(r"^\d{1,3}(?:\.\d{3})+(?:,\d+)?$")  # "1.980" é milhar, não decimal


def _numero_normalizado(token: str) -> tuple[Decimal, bool]:
    """(valor, é_percentual): "1,5" e "1.5" são iguais; "1.980" e "1980" são iguais; "10%" ≠ "10"."""
    percentual = token.endswith("%")
    texto = token.rstrip("%")
    texto = texto.replace(".", "").replace(",", ".") if _MILHAR.match(texto) else texto.replace(",", ".")
    return Decimal(texto).normalize(), percentual


def numeros_do_texto(texto: str, item_id: str) -> set[tuple[Decimal, bool]]:
    """Conjunto de números do texto de um item, sem as datas (dd/mm/aaaa) e sem o próprio número do item."""
    sem_datas = _DATAS.sub(" ", texto)
    return {_numero_normalizado(t) for t in _NUMEROS.findall(sem_datas) if t.rstrip("%") != item_id}


def aviso_de_mudanca(corpus: Corpus, item: Item, data: date) -> dict | None:
    """Aviso de regra alterada para um item citado, ou None.

    Só há aviso se o item existe na versão imediatamente anterior da família (a de `Corpus.versao_anterior`,
    nunca uma versão futura), o texto mudou (comparado depois de normalizar espaços) E o conjunto de números
    do item mudou: mudança só de redação, sem número diferente, é ruído e não gera aviso. `desde` é o início da
    vigência da versão citada; o fim da vigência anterior já vem calculado no `Item` (fim implícito).
    """
    if not item.vigente_em(data):
        return None
    anterior = corpus.versao_anterior(item.familia, item.item_id, data)
    if anterior is None or _sem_espacos_extras(anterior.texto) == _sem_espacos_extras(item.texto):
        return None
    if numeros_do_texto(anterior.texto, item.item_id) == numeros_do_texto(item.texto, item.item_id):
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


def responder(
    pergunta: str, data_ref: date | None, provider: LLMProvider, base: str = "oficial", usar_cache: bool = False
) -> dict:
    """Responde à pergunta. `usar_cache=True` só na rota da API: a avaliação (eval/) sempre chama o modelo."""
    inicio = time.monotonic()
    data = data_ref or data_padrao()
    corpus = corpus_da_base(base)
    resultados = recuperar(corpus, pergunta, data, k=K)
    chave = guardada = None
    settings = get_settings()
    if usar_cache and settings.cache_respostas and cache_respostas.pergunta_cacheavel(pergunta):
        chave = cache_respostas.chave_resposta(pergunta, resultados, base, settings)
        guardada = cache_respostas.ler(chave, resultados)
    if guardada is not None:
        # Mesma pergunta, mesmos trechos e mesmo sistema: repete a resposta já verificada (sem chamar o modelo).
        acao, texto, citacoes, motivo, modelo = (
            guardada["acao"], guardada["resposta"], guardada["citacoes"], None, guardada["modelo"])
    else:
        resposta_llm = gerar(provider, pergunta, data, resultados)
        v = verificar(resposta_llm, resultados, pergunta, data)
        acao, texto, citacoes, motivo, modelo = v.acao, v.resposta, v.citacoes, v.motivo, resposta_llm.modelo
        if chave and cache_respostas.pode_guardar(acao, texto, motivo, modelo):
            cache_respostas.gravar(chave, acao, texto, citacoes, modelo)
    com_aviso = acao in ("responder", "manter_fontes")  # abstenção não tem aviso de mudança
    encaminhado = acao == "abster_e_encaminhar"
    id_resposta = uuid.uuid4().hex
    codigo_candidato = novo_codigo_acesso() if encaminhado else None
    codigo_hash = hash_codigo_acesso(codigo_candidato) if codigo_candidato else None
    # Log da resposta (sem IP, sem chave, pergunta truncada). Toda abstenção também entra na fila do humano.
    # Falha do armazenamento nunca derruba a resposta: registrar_interacao captura e devolve None.
    protocolo = registrar_interacao(
        {
            "id_resposta": id_resposta,
            "quando": agora_iso(),
            "pergunta": pergunta[:MAX_PERGUNTA_REGISTRADA],
            "data_referencia": data.isoformat(),
            "trechos": [f"{r.item.arquivo} {r.item.item_id}" for r in resultados],
            "acao": acao,
            "citacoes": [{"doc": i.arquivo, "versao": i.versao, "item": i.item_id} for i in citacoes],
            "motivo_verificador": motivo,
            "modelo": modelo,
            "latencia_s": round(time.monotonic() - inicio, 2),
            "cache": guardada is not None,
        },
        encaminhar=encaminhado,
        codigo_hash=codigo_hash,
        resposta_texto=texto,
    )
    codigo_acesso = codigo_candidato if protocolo else None
    return {
        "id_resposta": id_resposta,
        "acao": acao,
        "resposta": texto,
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
            for i in citacoes
        ],
        "data_referencia": data.isoformat(),
        "encaminhado": encaminhado,
        "protocolo": protocolo,  # id do item na fila do humano (só nas abstenções, e só se o armazenamento respondeu)
        "codigo_acesso": codigo_acesso,  # devolvido só na criação do protocolo; no armazenamento fica só o hash
        "motivo_verificador": motivo,
        "modelo": modelo,
    }

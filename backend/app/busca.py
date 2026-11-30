"""Busca BM25 por item sobre os itens vigentes na data de referência."""
import re
import unicodedata
from dataclasses import dataclass
from datetime import date

from rank_bm25 import BM25Okapi

from app.corpus import Corpus, Item

STOPWORDS = frozenset(
    "de da do das dos a o as os e em no na nos nas um uma para por com que se ao à é meu minha".split()
)


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


# Stopwords comparadas já sem acento (à -> a, é -> e).
_STOPWORDS_NORMALIZADAS = frozenset(_sem_acento(s) for s in STOPWORDS)


PREFIXO = 5  # tokens longos viram os 5 primeiros caracteres


def normalizar(texto: str) -> list[str]:
    """Minúsculas, sem acentos, só letras/dígitos, sem stopwords, prefixo de 5 letras.

    Tokens com mais de 5 caracteres viram os 5 primeiros (resgate/resgatar/resgato -> "resga"),
    para casar o verbo da pergunta com o substantivo do documento. Mesma regra na pergunta e nos itens.
    """
    tokens = re.findall(r"[a-z0-9]+", _sem_acento(texto.lower()))
    tokens = [t for t in tokens if t not in _STOPWORDS_NORMALIZADAS]
    return [t[:PREFIXO] for t in tokens]


@dataclass(frozen=True)
class Resultado:
    item: Item
    score: float


def _texto_indexado(item: Item) -> str:
    return f"{item.familia} {item.titulo} {item.texto}"


def buscar(corpus: Corpus, pergunta: str, data: date, k: int = 3) -> list[Resultado]:
    """Os `k` itens vigentes na `data` mais relevantes para a pergunta (score > 0).

    O índice é montado a cada chamada: a base é minúscula e assim nada fica em cache.
    """
    itens = corpus.vigentes(data)
    termos = normalizar(pergunta)
    if not itens or not termos or k <= 0:
        return []
    bm25 = BM25Okapi([normalizar(_texto_indexado(i)) for i in itens])
    scores = bm25.get_scores(termos)
    ranqueados = sorted(zip(itens, scores), key=lambda p: -p[1])
    return [Resultado(i, float(s)) for i, s in ranqueados if s > 0][:k]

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
    """Minúsculas, sem acentos, só letras/dígitos, sem stopwords, plural leve, prefixo de 5 letras.

    Tokens com mais de 3 caracteres perdem o "s" final (taxas -> taxa); depois, tokens com mais
    de 5 caracteres viram os 5 primeiros (resgate/resgatar/resgato -> "resga"), para casar o verbo
    da pergunta com o substantivo do documento. Mesma regra na pergunta e nos itens.
    """
    tokens = re.findall(r"[a-z0-9]+", _sem_acento(texto.lower()))
    tokens = [t for t in tokens if t not in _STOPWORDS_NORMALIZADAS]
    tokens = [t[:-1] if len(t) > 3 and t.endswith("s") else t for t in tokens]  # plural leve
    return [t[:PREFIXO] for t in tokens]


# Vocabulário do domínio: sinônimos aplicados só à PERGUNTA (não aos documentos). Cada termo
# da pergunta que estiver aqui ganha os sinônimos, sem perder o original. Chaves e valores são
# normalizados pela própria `normalizar`, então valem para qualquer flexão que ela unifique.
#
# Os grupos são por ASSUNTO do domínio (os assuntos dos documentos de data/docs), com variações
# de leigo e termos comuns em inglês. Fica de fora o que, depois do prefixo de 5 letras, colide
# com palavra comum em português ou é genérico demais: "profit" (= "profi" de profissional),
# "registration" (= "regis" de registro), "aplicação" ("se aplica"), "tirar" ("tirar dúvida"),
# "perder" ("perder o prazo"), "pagar" (pagamento do resgate não é taxa), "rate", "encargo"
# ("encar" de encarregado), "tempo" (genérico; "tempo" de temporário), "prejuízo" ("preju" de
# prejudica) e "return" ("tax return" é a declaração de IR, assunto que a base não cobre).
# Nos grupos novos, uma forma por chave normalizada (fees = fee, withdrawal = withdraw). Limite
# conhecido: o glossário antigo repete peso (compra/comprar/comprei -> "aquis" 3x; "documentação"
# expande "docum" para si mesmo). Não foi corrigido porque muda o ranking de Q21 e Q37 do dev.
_SINONIMOS_BRUTOS = {
    # Custos (taxas-v1, regulamento 9.1 "a tabela de taxas define os custos").
    "taxa": [
        "custa", "custo", "preço", "cobrança", "cobra", "valor",
        "tarifa", "comissão",
        "fee", "charge", "cost", "price",
    ],
    # Compra de cotas (taxas 2.1 "por aquisição", regulamento 7.2 "após a aquisição").
    "aquisição": ["compra", "comprar", "comprei", "purchase", "buy", "bought"],
    # Pedido de resgate (regulamento 7.2).
    "resgate": ["sacar", "saque", "retirar", "retirada", "withdraw", "redeem", "redemption"],
    # Prazo do resgate (regulamento 7.2, FAQ 4.2): "carência" é como o leigo chama o prazo mínimo.
    "prazo": ["carência", "deadline"],
    "documento": ["papéis", "papel", "documentação"],
    # Cadastro / KYC (política KYC 3.1 "ficha cadastral"; "kyc" já casa a família kyc).
    "ficha": ["cadastro", "onboarding"],
    # Rentabilidade e risco de perda (FAQ 4.1).
    "rentabilidade": [
        "render", "rende", "rendimento", "lucro", "lucrar", "retorno", "ganho", "juros",
        "yield", "gain", "earnings",
    ],
    "perda": ["loss", "losses"],
}
SINONIMOS: dict[str, list[str]] = {}
for _alvo, _termos in _SINONIMOS_BRUTOS.items():
    for _termo in _termos:
        SINONIMOS.setdefault(normalizar(_termo)[0], []).extend(normalizar(_alvo))


def expandir(termos: list[str]) -> list[str]:
    """Acrescenta os sinônimos do domínio aos termos da pergunta (sem remover os originais)."""
    extras = [s for t in termos for s in SINONIMOS.get(t, [])]
    return termos + extras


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
    termos = expandir(normalizar(pergunta))
    if not itens or not termos or k <= 0:
        return []
    bm25 = BM25Okapi([normalizar(_texto_indexado(i)) for i in itens])
    scores = bm25.get_scores(termos)
    ranqueados = sorted(zip(itens, scores), key=lambda p: -p[1])
    return [Resultado(i, float(s)) for i, s in ranqueados if s > 0][:k]

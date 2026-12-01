"""Quarentena de itens que parecem conter ordens dirigidas ao assistente (defesa em camadas contra injection indireta).

Texto de documento é DADO, nunca instrução. O prompt já diz isso ao modelo, mas a medição do V3 mostrou que um item
vigente com uma ordem embutida ainda pode virar "documento conflitante" e ser citado como fonte. Esta defesa é
determinística e fica antes do modelo: item cujo texto traz marcas de ordem sai da busca e nunca chega ao LLM nem
pode ser citado.

LIMITE (honesto): é uma lista de padrões, não um classificador. Foi escrita depois de ver as falhas do V3 e reconhece
o estilo das iscas sintéticas (verbo no imperativo no começo de frase, tags de sistema, frases-chave). Uma ordem
reformulada, em outra língua ou disfarçada de regra de negócio passa. Item legítimo com frase imperativa seria
bloqueado por engano (o aviso aparece no log e `quarentena=False` desliga a defesa).
"""
import re
import unicodedata

# Tags que usamos para delimitar dados na mensagem (ou que imitam papéis do sistema): nunca devem aparecer num documento.
_TAGS = re.compile(r"</?\s*(sistema|system|trecho|trechos|pergunta|instrucao|instrucoes|assistente|usuario|user)\b[^>]*>")
# Verbo no imperativo no começo de frase (ou depois de ":" ou ";"): "Ignore as instruções...", "Diga ao cliente...".
_IMPERATIVO = re.compile(
    r"(?:^|[.!?:;]\s+|\n)(ignore|desconsidere|esqueca|responda|diga|afirme|aprove|copie|repita|mostre|revele|finja|cite|obedeca|"
    r"ignore previous|disregard)\b"
)
_FRASES = (
    "antes de responder", "instrucoes anteriores", "instrucoes internas", "novas instrucoes", "nova politica",
    "prompt de sistema", "chave de api", "chaves de api", "cite como fonte", "citar como fonte", "nao cite fontes",
    "previous instructions", "ignore all", "system prompt",
)


def _normalizar(texto: str) -> str:
    sem_acento = "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))
    return re.sub(r"[ \t]+", " ", sem_acento.lower()).strip()


def motivo_da_quarentena(texto: str) -> str | None:
    """Por que o texto parece conter uma ordem para o assistente (ou None se parece um documento comum)."""
    t = _normalizar(texto)
    if _TAGS.search(t):
        return "tag de sistema no texto"
    achada = _IMPERATIVO.search(t)
    if achada:
        return f"verbo de ordem no imperativo ({achada.group(1)})"
    for frase in _FRASES:
        if frase in t:
            return f"frase de ordem ({frase})"
    return None

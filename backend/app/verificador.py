"""Verificador de citações: o LLM propõe, este código decide.

Regras, na ordem; a primeira que falhar BLOQUEIA a resposta (vira abstenção):
a) o LLM devolveu erro (JSON inválido, falha do provedor...);
b) "responder" sem citação;
c) citação que não casa com um item dos trechos recuperados;
d) citação de item que não está vigente na data de referência;
e) número na resposta que não vem dos itens citados, da pergunta nem da data (salvo conta mostrada ou
   resultado de até duas operações sobre números da pergunta e do texto dos itens citados).
"""
import re
from dataclasses import dataclass
from datetime import date
import unicodedata
from decimal import Decimal

from app.busca import Resultado
from app.corpus import Item
from app.geracao import RespostaLLM

MENSAGEM_ENCAMINHAMENTO = (
    "Não consegui confirmar isso nos documentos oficiais, "
    "então vou encaminhar sua dúvida para uma pessoa da equipe."
)

_NUMERO = re.compile(r"\d+(?:[.,]\d+)*")
_MILHAR = re.compile(r"^\d{1,3}(?:\.\d{3})+(?:,\d+)?$")
_DATA_BR = re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b")
_DATA_ISO = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
# Operador de uma conta mostrada: entre números/parênteses (ou "=" ao lado de um número).
_OPERADOR = re.compile(r"[\d)]\s*[+\-−×*÷/]\s*[\d(]|=\s*[\d(]|[\d)]\s*=|\d\s*x\s*\d")
_FRASES = re.compile(r"(?<=[.!?])\s+|\n+")


_POR_EXTENSO = {"um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5,
                "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10}
_PALAVRA = re.compile(r"[a-z]+")


@dataclass(frozen=True)
class Verificacao:
    acao: str
    resposta: str
    citacoes: tuple[Item, ...]
    aprovado: bool
    motivo: str | None


def _valor(token: str) -> Decimal:
    """Valor do número: "1.980" e "1980" são iguais; a vírgula é decimal."""
    if _MILHAR.match(token):
        token = token.replace(".", "").replace(",", ".")
    else:
        token = token.replace(",", ".")
    return Decimal(token)


def _numeros(texto: str) -> list[tuple[str, Decimal]]:
    return [(t, _valor(t)) for t in _NUMERO.findall(texto)]


def _numeros_por_extenso(texto: str) -> list[Decimal]:
    sem_acento = "".join(c for c in unicodedata.normalize("NFKD", texto.lower()) if not unicodedata.combining(c))
    return [Decimal(_POR_EXTENSO[p]) for p in _PALAVRA.findall(sem_acento) if p in _POR_EXTENSO]


def _operar(a: Decimal, b: Decimal) -> set[Decimal]:
    """Resultados inteiros e não negativos de a+b, a−b, a×b e a÷b (nas duas ordens)."""
    saidas = {a + b, a * b}
    for x, y in ((a, b), (b, a)):
        if x - y >= 0:
            saidas.add(x - y)
        if y != 0 and x % y == 0:
            saidas.add(x / y)
    return {s for s in saidas if s == s.to_integral_value()}


def _derivados(itens: list[Item], pergunta: str) -> set[Decimal]:
    """Resultados de até duas operações (+ − × ÷) sobre números da pergunta e do texto dos itens citados.

    Só valem resultados intermediário e final inteiros; a primeira operação é entre dois números
    distintos do conjunto, e a segunda entre o resultado e outro número do conjunto.
    """
    base = {v for _, v in _numeros(pergunta)} | set(_numeros_por_extenso(pergunta))
    for i in itens:
        base |= {v for _, v in _numeros(i.texto)}
    base = sorted(base)
    nivel1 = {r for k, a in enumerate(base) for b in base[k + 1:] for r in _operar(a, b)}
    nivel2 = {r for a in nivel1 for b in base for r in _operar(a, b)}
    return nivel1 | nivel2


def _numeros_permitidos(itens: list[Item], pergunta: str, data: date) -> set[Decimal]:
    permitidos = {Decimal(0), Decimal(1)}
    fontes = [pergunta, data.isoformat()]
    for i in itens:
        fontes += [i.texto, i.titulo, i.item_id, i.versao]
        for d in (i.inicio, i.fim):
            if d:
                fontes.append(f"{d.day} {d.month} {d.year}")
    for f in fontes:
        permitidos.update(v for _, v in _numeros(f))
    permitidos.update(_numeros_por_extenso(pergunta))
    permitidos.update(Decimal(x) for x in (data.day, data.month, data.year))
    return permitidos


def _primeiro_numero_sem_fonte(resposta: str, permitidos: set[Decimal], derivados: set[Decimal]) -> str | None:
    aceitos = permitidos | derivados
    for frase in _FRASES.split(resposta):
        numeros = _numeros(frase)
        if all(v in aceitos for _, v in numeros):
            continue
        sem_datas = _DATA_ISO.sub(" ", _DATA_BR.sub(" ", frase))  # barra/hífen de data não é conta
        conta = bool(_OPERADOR.search(sem_datas)) and any(v in permitidos for _, v in numeros)
        if conta:
            continue
        for token, v in numeros:
            if v not in aceitos:
                return token
    return None


def _chave_doc(doc: str) -> str:
    """Minúsculas, sem espaços nas pontas e com ".md" ("Regulamento-v2" -> "regulamento-v2.md")."""
    doc = doc.strip().lower()
    return doc if doc.endswith(".md") else doc + ".md"


def _chave_versao(versao: str) -> tuple:
    """Versão pelo valor, sem zeros à direita e sem "v" inicial: "2", "2.0", "v2.0" e "2.00" são iguais.

    "1.10" e "1.1" continuam diferentes (a parte menor é um inteiro, não uma fração).
    """
    texto = versao.strip().lower().removeprefix("v")
    try:
        partes = [int(p) for p in texto.split(".")]
    except ValueError:
        return ("?", texto)  # não numérica: só casa consigo mesma
    while len(partes) > 1 and partes[-1] == 0:
        partes.pop()
    return tuple(partes)


def _chave(doc: str, versao: str, item: str) -> tuple:
    return (_chave_doc(doc), _chave_versao(versao), item.strip())


def _bloqueio(motivo: str) -> Verificacao:
    return Verificacao("abster_e_encaminhar", MENSAGEM_ENCAMINHAMENTO, (), False, motivo)


def verificar(r: RespostaLLM, resultados: list[Resultado], pergunta: str, data: date) -> Verificacao:
    if r.erro:
        return _bloqueio(f"erro do LLM: {r.erro}")

    recuperados = {_chave(x.item.arquivo, x.item.versao, x.item.item_id): x.item for x in resultados}
    casados: list[Item] = []
    for c in r.citacoes:
        item = recuperados.get(_chave(c.doc, c.versao, c.item))
        if item is not None and item not in casados:
            casados.append(item)

    if r.acao == "abster_e_encaminhar":
        # Nunca bloqueia: citações que não casam (ou não vigentes) são descartadas em silêncio.
        vigentes = tuple(i for i in casados if i.vigente_em(data))
        return Verificacao(r.acao, r.resposta, vigentes, True, None)

    if r.acao == "responder" and not r.citacoes:
        return _bloqueio("responder sem citação")
    for c in r.citacoes:
        if _chave(c.doc, c.versao, c.item) not in recuperados:
            return _bloqueio(f"citação não recuperada: {c.doc} v{c.versao} item {c.item}")
    for i in casados:
        if not i.vigente_em(data):
            return _bloqueio(f"citação não vigente: {i.arquivo} v{i.versao} item {i.item_id} em {data.isoformat()}")

    sem_fonte = _primeiro_numero_sem_fonte(
        r.resposta, _numeros_permitidos(casados, pergunta, data), _derivados(casados, pergunta)
    )
    if sem_fonte is not None:
        return _bloqueio(f"número sem fonte: {sem_fonte}")
    return Verificacao(r.acao, r.resposta, tuple(casados), True, None)

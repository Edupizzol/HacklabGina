"""Histórico de versões de um item do corpus oficial (X2, issue #47).

Expõe `GET /api/historico?doc=<arquivo>&item=<id>&data=<AAAA-MM-DD>` somente
sobre o corpus oficial (`data/docs/`). Doc e item são validados contra os itens
carregados do corpus — nunca usados como caminho de arquivo.
"""
import re
from datetime import date

from fastapi import APIRouter, HTTPException, Query

from app.corpus import Corpus, Item, _chave_versao
from app.pipeline import corpus_da_base, data_padrao, numeros_do_texto

router = APIRouter(prefix="/api")

_DATA_ISO = re.compile(r"\d{4}-\d{2}-\d{2}")


def _parse_data(valor: str | None) -> date:
    if valor is None:
        return data_padrao()
    if not _DATA_ISO.fullmatch(valor):
        raise HTTPException(422, "Data inválida: use o formato AAAA-MM-DD.")
    try:
        return date.fromisoformat(valor)
    except ValueError:
        raise HTTPException(422, "Data inválida: use o formato AAAA-MM-DD.") from None


def _estado_na_data(item: Item, data: date) -> str:
    if item.vigente_em(data):
        return "vigente"
    if data < item.inicio:
        return "futura"
    return "anterior"


def _sem_espacos_extras(texto: str) -> str:
    return " ".join(texto.split())


def _mudou_numero(anterior: Item | None, atual: Item) -> bool:
    if anterior is None:
        return False
    if _sem_espacos_extras(anterior.texto) == _sem_espacos_extras(atual.texto):
        return False
    return numeros_do_texto(anterior.texto, atual.item_id) != numeros_do_texto(atual.texto, atual.item_id)


def _resolver_familia(corpus: Corpus, doc: str) -> str | None:
    """Resolve `doc` (nome do arquivo citado ou família) contra o corpus oficial."""
    chave = doc.strip().lower()
    if not chave:
        return None
    for item in corpus.itens:
        if item.arquivo.lower() == chave or item.familia.lower() == chave:
            return item.familia
    return None


def historico_do_item(corpus: Corpus, doc: str, item_id: str, data: date) -> dict | None:
    """Monta a linha do tempo de todas as versões de um item no corpus oficial."""
    familia = _resolver_familia(corpus, doc)
    item_limpo = item_id.strip()
    if familia is None or not item_limpo:
        return None

    correspondentes = sorted(
        (i for i in corpus.itens if i.familia == familia and i.item_id == item_limpo),
        key=lambda i: _chave_versao(i.versao),
    )
    if not correspondentes:
        return None

    versoes: list[dict] = []
    titulo_principal = correspondentes[-1].titulo
    anterior: Item | None = None
    for atual in correspondentes:
        estado = _estado_na_data(atual, data)
        if estado == "vigente":
            titulo_principal = atual.titulo
        versoes.append(
            {
                "doc": atual.arquivo,
                "versao": atual.versao,
                "inicio": atual.inicio.isoformat(),
                "fim": atual.fim.isoformat() if atual.fim else None,
                "titulo": atual.titulo,
                "texto": atual.texto,
                "estado": estado,
                "mudou_numero": _mudou_numero(anterior, atual),
            }
        )
        anterior = atual

    return {
        "familia": familia,
        "item": item_limpo,
        "titulo": titulo_principal,
        "versoes": versoes,
    }


@router.get("/historico")
def obter_historico(
    doc: str = Query(...),
    item: str = Query(...),
    data: str | None = Query(default=None),
) -> dict:
    data_ref = _parse_data(data)
    corpus = corpus_da_base("oficial")
    resultado = historico_do_item(corpus, doc, item, data_ref)
    if resultado is None:
        raise HTTPException(404, "Item não encontrado.")
    return resultado

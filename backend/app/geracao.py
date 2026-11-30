"""Geração da resposta: monta a mensagem, chama o provedor e interpreta o JSON.

Não valida se as citações existem nem se são vigentes: isso é o verificador (M7).
"""
import html
import json
import re
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path

from app.busca import Resultado
from app.corpus import Item
from app.llm.base import LLMProvider

PROMPT_SISTEMA = Path(__file__).resolve().parent.parent / "prompts" / "sistema.md"
ACOES = ("responder", "abster_e_encaminhar", "manter_fontes")


@dataclass(frozen=True)
class Citacao:
    doc: str
    versao: str
    item: str


@dataclass(frozen=True)
class RespostaLLM:
    acao: str
    resposta: str
    citacoes: tuple[Citacao, ...]
    bruto: str
    erro: str | None = None
    modelo: str | None = None  # "provedor:modelo" que respondeu (None se a chamada falhou)


def carregar_prompt_sistema() -> str:
    return PROMPT_SISTEMA.read_text(encoding="utf-8")


def _esc(texto: str) -> str:
    return html.escape(texto, quote=True)


def _data_br(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def _vigencia(item: Item) -> str:
    if item.fim is None:
        return f"a partir de {_data_br(item.inicio)}"
    return f"{_data_br(item.inicio)} a {_data_br(item.fim)}"


def montar_mensagem(pergunta: str, data: date, resultados: list[Resultado]) -> str:
    """Mensagem do usuário: data, trechos delimitados com seus ids e pergunta (tudo escapado)."""
    linhas = [f"<data_referencia>{data.isoformat()}</data_referencia>"]
    if resultados:
        linhas.append("<trechos>")
        for r in resultados:
            i = r.item
            linhas.append(
                f'<trecho doc="{_esc(i.arquivo)}" versao="{_esc(i.versao)}" item="{_esc(i.item_id)}" '
                f'titulo="{_esc(i.titulo)}" vigencia="{_esc(_vigencia(i))}">{_esc(i.texto)}</trecho>'
            )
        linhas.append("</trechos>")
    else:
        linhas.append("<trechos></trechos>")
    linhas.append(f"<pergunta>{_esc(pergunta)}</pergunta>")
    return "\n".join(linhas)


def _falha(bruto: str, motivo: str) -> RespostaLLM:
    return RespostaLLM(acao="", resposta="", citacoes=(), bruto=bruto, erro=motivo)


def interpretar(bruto: str) -> RespostaLLM:
    """Converte o texto do LLM em `RespostaLLM`. Nunca levanta: problemas vão em `erro`."""
    texto = bruto.strip()
    cerca = re.match(r"^```(?:json)?\s*(.*?)\s*```$", texto, re.DOTALL | re.IGNORECASE)
    if cerca:
        texto = cerca.group(1)
    try:
        dados = json.loads(texto)
    except (json.JSONDecodeError, ValueError):
        return _falha(bruto, "JSON inválido")
    if not isinstance(dados, dict):
        return _falha(bruto, "o JSON não é um objeto")
    for campo in ("acao", "resposta", "citacoes"):
        if campo not in dados:
            return _falha(bruto, f"campo ausente: {campo}")
    if dados["acao"] not in ACOES:
        return _falha(bruto, "acao inválida")
    if not isinstance(dados["resposta"], str):
        return _falha(bruto, "resposta não é texto")
    if not isinstance(dados["citacoes"], list):
        return _falha(bruto, "citacoes não é lista")
    citacoes = []
    for c in dados["citacoes"]:
        if not isinstance(c, dict) or not all(isinstance(c.get(k), str) and c.get(k) for k in ("doc", "versao", "item")):
            return _falha(bruto, "citação malformada")
        citacoes.append(Citacao(c["doc"], c["versao"], c["item"]))
    return RespostaLLM(dados["acao"], dados["resposta"], tuple(citacoes), bruto)


def gerar(provider: LLMProvider, pergunta: str, data: date, resultados: list[Resultado]) -> RespostaLLM:
    """Monta a mensagem, chama o provedor e interpreta a resposta."""
    mensagem = montar_mensagem(pergunta, data, resultados)
    try:
        bruto = provider.generate_json(carregar_prompt_sistema(), mensagem)
    except Exception as e:  # sem detalhes: a mensagem do SDK poderia conter a chave
        return _falha("", f"falha no provedor: {type(e).__name__}")
    return replace(interpretar(bruto), modelo=getattr(provider, "ultimo_modelo", None))

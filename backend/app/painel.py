"""Painel do humano: fila de encaminhamentos e log de respostas, protegidos por PAINEL_TOKEN."""
import hmac
import logging

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel

from app.armazenamento import LIMITE_EVENTOS, LIMITE_FEEDBACK, obter_armazenamento
from app.config import get_settings
from app.feedback import resumir_feedback
from app.incidentes import JANELA_MAX_H, JANELA_MIN_H, JANELA_PADRAO_H, gerar_alerta
from app.llm import create_provider

log = logging.getLogger(__name__)

LIMITE_PADRAO = 50
LIMITE_MAXIMO = 200
# A triagem lê todos os eventos guardados: com um corte menor, um flood de varreduras empurraria um
# evento de força bruta para fora da leitura e rebaixaria a gravidade.
LIMITE_EVENTOS_TRIAGEM = LIMITE_EVENTOS
MAX_NOTA = 1000


def exigir_token(authorization: str | None = Header(default=None)) -> None:
    """Exige `Authorization: Bearer <PAINEL_TOKEN>`. Sem PAINEL_TOKEN configurado: 503; token ausente ou errado: 401."""
    esperado = get_settings().painel_token
    if not esperado:
        raise HTTPException(503, "Painel indisponível: o servidor não tem PAINEL_TOKEN configurado.")
    recebido = authorization[7:] if authorization and authorization.startswith("Bearer ") else ""
    # compare_digest em bytes: tempo constante e sem erro com texto não ASCII
    if not recebido or not hmac.compare_digest(recebido.encode("utf-8"), esperado.encode("utf-8")):
        raise HTTPException(401, "Token inválido ou ausente.", headers={"WWW-Authenticate": "Bearer"})


router = APIRouter(prefix="/api/painel", dependencies=[Depends(exigir_token)])


class NotaIn(BaseModel):
    nota: str


def _armazenamento_ou_503():
    try:
        return obter_armazenamento()
    except Exception as e:
        log.warning("Armazenamento indisponível no painel (%s).", type(e).__name__)
        raise HTTPException(503, "Armazenamento indisponível no momento. Tente de novo em instantes.") from None


def _falha_do_armazenamento(e: Exception) -> HTTPException:
    log.warning("Falha do armazenamento no painel (%s).", type(e).__name__)
    return HTTPException(503, "Armazenamento indisponível no momento. Tente de novo em instantes.")


def _sem_codigo_hash(item: dict) -> dict:
    """Remove o hash do código de acesso antes de expor um item da fila no painel."""
    return {k: v for k, v in item.items() if k != "codigo_hash"}


@router.get("/fila")
def fila() -> dict:
    """Pendentes (mais antigos primeiro) e respondidos (mais recentes primeiro)."""
    try:
        itens = _armazenamento_ou_503().listar_fila()
    except HTTPException:
        raise
    except Exception as e:
        raise _falha_do_armazenamento(e) from None
    pendentes = sorted(
        (_sem_codigo_hash(i) for i in itens if i.get("status") == "pendente"),
        key=lambda i: i.get("criado_em", ""),
    )
    respondidos = sorted(
        (_sem_codigo_hash(i) for i in itens if i.get("status") == "respondido"),
        key=lambda i: i.get("respondido_em", ""),
        reverse=True,
    )
    return {"pendentes": pendentes, "respondidos": respondidos}


@router.post("/fila/{id}/responder")
def responder(id: str, corpo: NotaIn) -> dict:
    nota = corpo.nota.strip()
    if not nota:
        raise HTTPException(422, "Escreva uma nota sobre o que foi respondido.")
    if len(nota) > MAX_NOTA:
        raise HTTPException(422, f"A nota deve ter no máximo {MAX_NOTA} caracteres.")
    arm = _armazenamento_ou_503()
    try:
        atual = next((i for i in arm.listar_fila() if i.get("id") == id), None)
        if atual is None:
            raise HTTPException(404, "Protocolo não encontrado.")
        if atual.get("status") == "respondido":
            raise HTTPException(409, "Este protocolo já foi respondido. Use Atualizar para ver a lista nova.")
        item = arm.responder_encaminhamento(id, nota)
    except HTTPException:
        raise
    except Exception as e:
        raise _falha_do_armazenamento(e) from None
    if item is None:
        raise HTTPException(404, "Protocolo não encontrado.")
    return _sem_codigo_hash(item)


@router.get("/log")
def ultimas_respostas(limite: int = Query(default=LIMITE_PADRAO)) -> dict:
    limite = min(max(limite, 1), LIMITE_MAXIMO)
    try:
        registros = _armazenamento_ou_503().listar_log(limite)
    except HTTPException:
        raise
    except Exception as e:
        raise _falha_do_armazenamento(e) from None
    return {"limite": limite, "registros": registros}


@router.get("/eventos")
def eventos_seguranca(limite: int = Query(default=LIMITE_PADRAO)) -> dict:
    limite = min(max(limite, 1), LIMITE_MAXIMO)
    try:
        eventos = _armazenamento_ou_503().listar_eventos_seguranca(limite)
    except HTTPException:
        raise
    except Exception as e:
        raise _falha_do_armazenamento(e) from None
    return {"limite": limite, "eventos": eventos}


@router.get("/incidentes")
def triagem_incidentes(janela_h: int = Query(default=JANELA_PADRAO_H)) -> dict:
    janela = min(max(janela_h, JANELA_MIN_H), JANELA_MAX_H)
    try:
        eventos = _armazenamento_ou_503().listar_eventos_seguranca(LIMITE_EVENTOS_TRIAGEM)
    except HTTPException:
        raise
    except Exception as e:
        raise _falha_do_armazenamento(e) from None
    provider = None
    if eventos:
        try:
            provider = create_provider(get_settings())
        except Exception as e:
            log.warning("Provedor de LLM indisponível para triagem (%s); usando fallback por regra.", type(e).__name__)
    return gerar_alerta(eventos, provider, janela_h=janela)


@router.get("/feedback")
def resumo_feedback(limite: int = Query(default=LIMITE_PADRAO)) -> dict:
    limite = min(max(limite, 1), LIMITE_MAXIMO)
    try:
        itens = _armazenamento_ou_503().listar_feedback(LIMITE_FEEDBACK)
    except HTTPException:
        raise
    except Exception as e:
        raise _falha_do_armazenamento(e) from None
    return resumir_feedback(itens, limite_negativos=limite)

"""Feedback útil/não útil das respostas da Lina (X3) e resumo para o painel do humano."""
import logging
import re

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.armazenamento import agora_iso, obter_armazenamento
from app.seguranca import contem_caractere_de_controle

log = logging.getLogger(__name__)

MAX_COMENTARIO = 300
MAX_ID_RESPOSTA = 64
_ID_VALIDO = re.compile(r"^[A-Za-z0-9_-]+$")
ACOES_PADRAO = ("responder", "abster_e_encaminhar", "manter_fontes")

MENSAGEM_COMENTARIO_CONTROLE = "O comentário contém caracteres de controle não permitidos."

router = APIRouter(prefix="/api/feedback")


class FeedbackIn(BaseModel):
    id_resposta: str
    util: bool
    comentario: str | None = None


@router.post("", status_code=201)
def enviar_feedback(corpo: FeedbackIn) -> dict:
    """Registra um único feedback útil/não útil para uma resposta emitida pelo `/api/perguntar`.

    Sem IP nem identificadores da pessoa.
    """
    comentario: str | None = None
    if corpo.comentario is not None:
        if contem_caractere_de_controle(corpo.comentario):
            raise HTTPException(422, MENSAGEM_COMENTARIO_CONTROLE)
        limpo = corpo.comentario.strip()
        if len(limpo) > MAX_COMENTARIO:
            raise HTTPException(422, f"O comentário deve ter no máximo {MAX_COMENTARIO} caracteres.")
        comentario = limpo or None

    id_resposta = corpo.id_resposta.strip()
    if not id_resposta or len(id_resposta) > MAX_ID_RESPOSTA or not _ID_VALIDO.match(id_resposta):
        raise HTTPException(404, "Resposta não encontrada.")

    try:
        arm = obter_armazenamento()
        emitida = arm.obter_resposta_emitida(id_resposta)
    except Exception as e:
        log.warning("Falha do armazenamento ao consultar resposta para feedback (%s).", type(e).__name__)
        raise HTTPException(503, "Armazenamento indisponível no momento. Tente de novo em instantes.") from None

    if emitida is None:
        raise HTTPException(404, "Resposta não encontrada.")

    registro = {
        "id_resposta": id_resposta,
        "criado_em": agora_iso(),
        "util": corpo.util,
        "comentario": comentario,
        "acao": emitida.get("acao", ""),
        "pergunta": emitida.get("pergunta", ""),
        "resposta": emitida.get("resposta", ""),
    }

    try:
        gravado = arm.registrar_feedback(registro)
    except Exception as e:
        log.warning("Falha do armazenamento ao registrar feedback (%s).", type(e).__name__)
        raise HTTPException(503, "Armazenamento indisponível no momento. Tente de novo em instantes.") from None

    if not gravado:
        raise HTTPException(409, "Esta resposta já recebeu um retorno.")

    return {"ok": True}


def resumir_feedback(itens: list[dict], limite_negativos: int = 50) -> dict:
    """Agrega contagem geral, por ação e os feedbacks negativos mais recentes (função pura)."""
    por_acao: dict[str, dict[str, int]] = {acao: {"n": 0, "N": 0} for acao in ACOES_PADRAO}
    uteis = 0
    negativos: list[dict] = []
    for item in itens:
        acao = item.get("acao") or "desconhecida"
        bucket = por_acao.setdefault(acao, {"n": 0, "N": 0})
        bucket["N"] += 1
        if item.get("util"):
            uteis += 1
            bucket["n"] += 1
        elif len(negativos) < limite_negativos:
            negativos.append(
                {
                    "id_resposta": item.get("id_resposta"),
                    "criado_em": item.get("criado_em"),
                    "acao": item.get("acao"),
                    "pergunta": item.get("pergunta"),
                    "resposta": item.get("resposta"),
                    "comentario": item.get("comentario"),
                }
            )
    return {
        "total": len(itens),
        "uteis": uteis,
        "por_acao": por_acao,
        "recentes_negativos": negativos,
    }

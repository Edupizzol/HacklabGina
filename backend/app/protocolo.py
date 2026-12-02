"""Consulta de protocolo de encaminhamento (X1): status e resposta do humano, protegidos por código de acesso."""
import hmac
import logging

from fastapi import APIRouter, Header, HTTPException

from app.armazenamento import hash_codigo_acesso, obter_armazenamento

log = logging.getLogger(__name__)

MENSAGEM_NAO_ENCONTRADO = "Protocolo não encontrado."
MAX_PROTOCOLO = 64
_HASH_FALSO = "0" * 64  # usado na comparação em tempo constante quando o item ou hash não existe

router = APIRouter(prefix="/api/protocolo")


@router.get("/{protocolo}")
def consultar_protocolo(
    protocolo: str,
    x_codigo_acesso: str | None = Header(default=None, alias="X-Codigo-Acesso"),
) -> dict:
    """Devolve apenas status, datas e resposta humana do protocolo quando `X-Codigo-Acesso` casa com `codigo_hash`.

    Protocolo inexistente, código ausente, código errado ou item antigo sem código devolvem o mesmo 404.
    """
    codigo = (x_codigo_acesso or "").strip()
    if not protocolo or len(protocolo) > MAX_PROTOCOLO:
        raise HTTPException(404, MENSAGEM_NAO_ENCONTRADO)
    try:
        item = obter_armazenamento().obter_encaminhamento(protocolo)
    except Exception as e:
        log.warning("Falha do armazenamento na consulta de protocolo (%s).", type(e).__name__)
        raise HTTPException(503, "Consulta de protocolo indisponível no momento. Tente de novo em instantes.") from None

    esperado = item.get("codigo_hash") if isinstance(item, dict) else None
    tem_hash = isinstance(esperado, str) and bool(esperado)
    calculado = hash_codigo_acesso(codigo)
    alvo = esperado if tem_hash else _HASH_FALSO
    iguais = hmac.compare_digest(calculado.encode("utf-8"), alvo.encode("utf-8"))

    if not codigo or not tem_hash or not iguais:
        raise HTTPException(404, MENSAGEM_NAO_ENCONTRADO)

    return {
        "protocolo": item["id"],
        "status": item.get("status", "pendente"),
        "criado_em": item.get("criado_em"),
        "respondido_em": item.get("respondido_em"),
        "resposta_humana": item.get("nota"),
    }

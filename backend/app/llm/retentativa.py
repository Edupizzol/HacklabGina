import logging
import time
from collections.abc import Callable

from app.llm.base import LLMProvider

log = logging.getLogger(__name__)

CODIGOS_TRANSITORIOS = {429, 500, 502, 503, 504}
# Também é transitório: TimeoutError e qualquer classe com "Timeout" no nome (ex.: ReadTimeout).
CLASSES_TRANSITORIAS = {
    "ServerError",
    "InternalServerError",
    "RateLimitError",
    "APIConnectionError",
    "APITimeoutError",
}


def eh_transitorio(erro: BaseException) -> bool:
    """Erro que costuma passar sozinho: sobrecarga, limite de taxa, queda de conexão."""
    for atributo in ("code", "status_code"):
        if getattr(erro, atributo, None) in CODIGOS_TRANSITORIOS:
            return True
    if isinstance(erro, TimeoutError) or "Timeout" in type(erro).__name__:
        return True  # estouro de tempo
    return type(erro).__name__ in CLASSES_TRANSITORIAS


class ProvedorComRetentativa:
    """Embrulha um `LLMProvider` e repete a chamada em erros transitórios.

    `tentativas` é o total de chamadas; `esperas` são os segundos de pausa antes da 2ª, 3ª...
    (a última espera é reaproveitada se faltar). Erro não transitório é relançado na hora.
    Esgotadas as tentativas, relança a última exceção. O log traz só o tipo do erro, nunca a mensagem.
    """

    def __init__(
        self,
        provider: LLMProvider,
        tentativas: int = 3,
        esperas: tuple[float, ...] = (2, 4),
        dormir: Callable[[float], None] = time.sleep,
    ):
        self.provider = provider
        self._tentativas = tentativas
        self._esperas = esperas
        self._dormir = dormir

    @property
    def ultimo_modelo(self) -> str | None:
        return getattr(self.provider, "ultimo_modelo", None)

    def generate_json(self, system: str, user: str) -> str:
        for n in range(self._tentativas):
            try:
                return self.provider.generate_json(system, user)
            except Exception as e:
                if n == self._tentativas - 1 or not eh_transitorio(e):
                    raise
                log.warning("nova tentativa %d após %s", n + 1, type(e).__name__)
                if self._esperas:
                    self._dormir(self._esperas[min(n, len(self._esperas) - 1)])
        raise AssertionError("inalcançável")  # pragma: no cover

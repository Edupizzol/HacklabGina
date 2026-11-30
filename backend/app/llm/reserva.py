import logging

from app.llm.base import LLMProvider
from app.llm.retentativa import eh_transitorio

log = logging.getLogger(__name__)


class ProvedorComReserva:
    """Chama o principal; se ele esgotar com erro transitório, chama o reserva uma vez.

    Principal e reserva já vêm com retentativa. Erro não transitório do principal é relançado
    sem passar pelo reserva. Se o reserva também falhar, a exceção dele é relançada.
    `ultimo_modelo` é o do provedor que respondeu por último.
    """

    def __init__(self, principal: LLMProvider, reserva: LLMProvider):
        self.principal = principal
        self.reserva = reserva
        self._respondeu: LLMProvider | None = None

    @property
    def ultimo_modelo(self) -> str | None:
        return getattr(self._respondeu, "ultimo_modelo", None) if self._respondeu else None

    def generate_json(self, system: str, user: str) -> str:
        try:
            texto = self.principal.generate_json(system, user)
            self._respondeu = self.principal
            return texto
        except Exception as e:
            if not eh_transitorio(e):
                raise
            log.warning("usando o modelo reserva após %s", type(e).__name__)
        texto = self.reserva.generate_json(system, user)
        self._respondeu = self.reserva
        return texto

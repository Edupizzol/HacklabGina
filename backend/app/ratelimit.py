"""Rate limit por IP com janela deslizante em memória (só biblioteca padrão).

Vale para uma instância do servidor: com várias instâncias cada uma conta por conta própria
(o deploy usa uma só). O relógio é injetável para os testes.
"""
import math
import threading
import time
from collections import deque
from collections.abc import Callable

MENSAGEM_LIMITE = "Muitas perguntas em pouco tempo. Aguarde um minuto e tente de novo."
MAX_CHAVES = 10_000  # teto de IPs guardados; evita crescer sem limite com cabeçalhos forjados


class LimitadorJanela:
    """Permite até `limite` requisições por `janela` segundos para cada chave (IP). `limite <= 0` desliga."""

    def __init__(self, limite: int, janela: float = 60.0, relogio: Callable[[], float] = time.monotonic):
        self.limite = limite
        self.janela = janela
        self._relogio = relogio
        self._acessos: dict[str, deque[float]] = {}
        self._trava = threading.Lock()

    def verificar(self, chave: str) -> tuple[bool, int]:
        """Registra o acesso se couber. Devolve (permitido, segundos até poder tentar de novo)."""
        if self.limite <= 0:
            return True, 0
        agora = self._relogio()
        corte = agora - self.janela
        with self._trava:
            fila = self._acessos.setdefault(chave, deque())
            while fila and fila[0] <= corte:
                fila.popleft()
            if len(fila) >= self.limite:
                return False, max(1, math.ceil(fila[0] + self.janela - agora))
            fila.append(agora)
            if len(self._acessos) > MAX_CHAVES:
                self._limpar(corte)
            return True, 0

    def _limpar(self, corte: float) -> None:
        for chave in [c for c, f in self._acessos.items() if not f or f[-1] <= corte]:
            del self._acessos[chave]
        while len(self._acessos) > MAX_CHAVES:  # ainda cheio: descarta os mais antigos
            del self._acessos[next(iter(self._acessos))]


def ip_do_cliente(cabecalho_forwarded_for: str | None, ip_da_conexao: str | None) -> str:
    """Primeiro endereço de X-Forwarded-For, se houver (o servidor fica atrás de proxy); senão o IP da conexão."""
    if cabecalho_forwarded_for:
        primeiro = cabecalho_forwarded_for.split(",")[0].strip()
        if primeiro:
            return primeiro
    return ip_da_conexao or "desconhecido"

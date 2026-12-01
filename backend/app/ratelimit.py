"""Rate limit por IP e contadores de segurança (só biblioteca padrão).

`LimitadorJanela`: janela deslizante na memória do processo; vale para uma instância só.
`ContadoresRedis` (X8): janela fixa no Redis da Upstash, compartilhada entre as instâncias. Qualquer erro
ou timeout do Redis devolve `None` e quem chamou usa a memória; o Redis nunca derruba a requisição.
Os relógios são injetáveis para os testes.
"""
import logging
import math
import threading
import time
from collections import deque
from collections.abc import Callable
from typing import Protocol

log = logging.getLogger(__name__)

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


# --- Contadores globais no Redis (X8) -----------------------------------------------------------------------------
TIMEOUT_CONTADORES_S = 1.0  # o limite roda em toda requisição /api/: timeout curto, depois cai para a memória
PAUSA_APOS_FALHA_S = 30.0  # depois de uma falha, fica na memória por este tempo (não paga o timeout a cada requisição)
INTERVALO_AVISO_S = 60.0  # no máximo um aviso de fallback no log por minuto
MAX_IP_NA_CHAVE = 64  # o IP vem de cabeçalho (forjável): limita o tamanho da chave


class ClientePipeline(Protocol):
    def executar_pipeline(self, comandos: list[list[str]]) -> list: ...


def _contar_com_ttl(chave: str, ttl_s: int) -> list[list[str]]:
    """Janela fixa: cria a chave com TTL só se não existe (SET NX EX) e incrementa (INCR mantém o TTL)."""
    return [["SET", chave, "0", "EX", str(ttl_s), "NX"], ["INCR", chave]]


def _segundos(pttl) -> int:
    """PTTL (ms) em segundos inteiros para Retry-After; <= 0 = chave ausente ou sem TTL."""
    pttl = int(pttl or 0)
    return max(1, math.ceil(pttl / 1000)) if pttl > 0 else 0


class ContadoresRedis:
    """Rate limit, força bruta, rajada de 404 e bloqueio de IP compartilhados no Redis.

    Chaves (prefixo `lina:<ambiente>:`): `rl:<ip>:<janela>`, `bloqueio:<ip>`, `401:<ip>`, `404:<ip>` e
    `rlev:<ip>` (um evento `rate_limit` por janela). Todas com TTL. Cada método faz uma ida ao Redis
    (o bloqueio, raro, faz duas) e devolve `None` se o Redis falhar ou estiver em pausa após falha.
    """

    def __init__(
        self,
        cliente: ClientePipeline,
        prefixo: str,
        relogio: Callable[[], float] = time.time,
        relogio_local: Callable[[], float] = time.monotonic,
    ) -> None:
        self._cliente = cliente
        self._prefixo = prefixo
        self._relogio = relogio  # relógio de parede: as instâncias concordam sobre a janela
        self._relogio_local = relogio_local
        self._pausa_ate = float("-inf")
        self._ultimo_aviso = float("-inf")
        self._trava = threading.Lock()

    def _chave(self, tipo: str, ip: str, *resto: str) -> str:
        return ":".join([f"{self._prefixo}{tipo}", ip[:MAX_IP_NA_CHAVE], *resto])

    def _executar(self, comandos: list[list[str]]) -> list | None:
        agora = self._relogio_local()
        if agora < self._pausa_ate:
            return None
        try:
            resultado = self._cliente.executar_pipeline(comandos)
            if not isinstance(resultado, list) or len(resultado) != len(comandos):
                raise RuntimeError("resposta inesperada do Redis")
            return resultado
        except Exception as e:
            with self._trava:
                self._pausa_ate = agora + PAUSA_APOS_FALHA_S
                avisar = agora - self._ultimo_aviso >= INTERVALO_AVISO_S
                if avisar:
                    self._ultimo_aviso = agora
            if avisar:  # só o tipo do erro: nunca URL, token ou mensagem da exceção
                log.warning("Redis indisponível para o rate limit (%s): usando os contadores em memória.", type(e).__name__)
            return None

    def verificar_api(self, ip: str, limite: int, janela: float) -> tuple[int, bool, int] | None:
        """Bloqueio e rate limit numa só ida. Devolve (segundos de bloqueio restantes, permitido, espera)."""
        bloqueio = ["PTTL", self._chave("bloqueio", ip)]
        if limite <= 0:
            r = self._executar([bloqueio])
            return None if r is None else (_segundos(r[0]), True, 0)
        agora = self._relogio()
        indice = int(agora // janela)
        chave = self._chave("rl", ip, str(indice))
        r = self._executar([bloqueio, *_contar_com_ttl(chave, max(1, math.ceil(janela)))])
        if r is None:
            return None
        restante = _segundos(r[0])
        if int(r[2]) > limite:
            return restante, False, max(1, math.ceil((indice + 1) * janela - agora))
        return restante, True, 0

    def segundos_bloqueado(self, ip: str) -> int | None:
        r = self._executar([["PTTL", self._chave("bloqueio", ip)]])
        return None if r is None else _segundos(r[0])

    def registrar_falha(
        self, tipo: str, ip: str, limite: int, janela_s: float, bloqueio_s: float
    ) -> tuple[bool, int, int] | None:
        """Conta um 401/404 (`tipo`). Passou de `limite` na janela: bloqueia o IP. Devolve (bloqueou_agora, segundos, contagem).

        `bloqueou_agora` só é verdadeiro na instância que criou o bloqueio (SET NX): o evento sai uma vez só.
        """
        chave_bloqueio = self._chave("bloqueio", ip)
        chave = self._chave(tipo, ip)
        r = self._executar([["PTTL", chave_bloqueio], *_contar_com_ttl(chave, max(1, math.ceil(janela_s)))])
        if r is None:
            return None
        if _segundos(r[0]) > 0:
            return False, 0, 0  # já bloqueado: não gera novo evento de bloqueio
        contagem = int(r[2])
        if contagem <= limite:
            return False, 0, contagem
        ttl = max(1, math.ceil(bloqueio_s))
        r = self._executar([["SET", chave_bloqueio, "1", "EX", str(ttl), "NX"], ["DEL", chave]])
        if r is None:
            return None
        return (r[0] == "OK"), ttl, contagem

    def marcar_evento_rate_limit(self, ip: str, janela: float) -> bool | None:
        """Verdadeiro para o primeiro 429 do IP na janela, em qualquer instância (SET NX EX)."""
        ttl = str(max(1, math.ceil(janela)))
        r = self._executar([["SET", self._chave("rlev", ip), "1", "EX", ttl, "NX"]])
        return None if r is None else r[0] == "OK"


def criar_contadores_globais(url: str | None, token: str | None, ativo: bool = True) -> ContadoresRedis | None:
    """Contadores no Redis se houver URL e token (e o switch RATE_LIMIT_GLOBAL ligado); senão None (memória)."""
    if not (ativo and url and token):
        return None
    from app.armazenamento import RedisRest, prefixo_do_ambiente

    return ContadoresRedis(RedisRest(url, token, timeout=TIMEOUT_CONTADORES_S), prefixo_do_ambiente())

"""Segurança da API (V6): detecção de varredura, força bruta, rajada de 404, entrada suspeita e log de eventos.

Contadores de rajada, força bruta e bloqueio ficam no Redis da Upstash quando ele está configurado (X8,
`ratelimit.ContadoresRedis`), compartilhados entre as instâncias. Sem Redis, ou com falha dele, ficam na memória
do processo (valem por instância) e usam relógio injetável para os testes.
Os eventos de segurança vão para o armazenamento (`armazenamento.py`, Redis em produção / `Memoria` local)
e nunca derrubam a requisição em caso de falha.
"""
import logging
import math
import re
import threading
import time
import unicodedata
from collections import deque
from collections.abc import Callable
from urllib.parse import unquote

from app.armazenamento import agora_iso, novo_id, obter_armazenamento
from app.ratelimit import ContadoresRedis, LimitadorJanela

log = logging.getLogger(__name__)

TIPOS_EVENTO = frozenset({"varredura", "rajada_404", "forca_bruta", "bloqueio_ip", "entrada_suspeita", "rate_limit"})
MAX_DETALHE = 200
MAX_AMOSTRA = 120
MAX_ROTA = 200
MAX_CHAVES = 10_000  # teto de IPs guardados em memória; evita crescer sem limite com cabeçalhos forjados

MENSAGEM_BLOQUEIO = "Muitas tentativas inválidas. Acesso temporariamente bloqueado; tente de novo mais tarde."
MENSAGEM_CARACTERE_CONTROLE = "A pergunta contém caracteres de controle não permitidos."


def _limpar_texto(texto: str, maximo: int) -> str:
    limpo = "".join(" " if unicodedata.category(c) == "Cc" else c for c in texto).strip()
    return limpo[:maximo]


def montar_evento(
    tipo: str,
    *,
    ip: str,
    rota: str,
    metodo: str,
    status: int,
    detalhe: str,
    amostra: str | None = None,
) -> dict:
    """Monta um evento de segurança no contrato JSON esperado pela triagem (V7)."""
    if tipo not in TIPOS_EVENTO:
        raise ValueError(f"Tipo de evento de segurança desconhecido: {tipo!r}")
    evento: dict = {
        "id": novo_id(),
        "criado_em": agora_iso(),
        "tipo": tipo,
        "ip": ip or "desconhecido",
        "rota": _limpar_texto(rota, MAX_ROTA),
        "metodo": metodo.upper(),
        "status": int(status),
        "detalhe": _limpar_texto(detalhe, MAX_DETALHE),
    }
    if amostra is not None:
        trecho = _limpar_texto(amostra, MAX_AMOSTRA)
        if trecho:
            evento["amostra"] = trecho
    return evento


def registrar_evento(evento: dict) -> None:
    """Grava um evento de segurança no armazenamento. Nunca levanta exceção."""
    try:
        tipo = evento.get("tipo")
        if tipo not in TIPOS_EVENTO:
            raise ValueError(f"Tipo de evento inválido: {tipo!r}")
        registro = dict(evento)
        registro.setdefault("id", novo_id())
        registro.setdefault("criado_em", agora_iso())
        if "detalhe" in registro and isinstance(registro["detalhe"], str):
            registro["detalhe"] = _limpar_texto(registro["detalhe"], MAX_DETALHE)
        if "rota" in registro and isinstance(registro["rota"], str):
            registro["rota"] = _limpar_texto(registro["rota"], MAX_ROTA)
        if "amostra" in registro:
            if registro["amostra"] is None:
                del registro["amostra"]
            elif isinstance(registro["amostra"], str):
                trecho = _limpar_texto(registro["amostra"], MAX_AMOSTRA)
                if trecho:
                    registro["amostra"] = trecho
                else:
                    del registro["amostra"]
        obter_armazenamento().registrar_evento_seguranca(registro)
    except Exception as e:
        log.warning("Falha ao registrar evento de segurança (%s).", type(e).__name__)


# --- Validação de caracteres de controle -------------------------------------------------------------------------
def contem_caractere_de_controle(texto: str) -> bool:
    """Verdadeiro se `texto` contém caractere de controle (categoria Unicode Cc), exceto \\n e \\t."""
    return any(unicodedata.category(c) == "Cc" and c not in ("\n", "\t") for c in texto)


# --- Detector de varredura de rotas ------------------------------------------------------------------------------
_TRAVERSAL_ROTA = re.compile(r"(?:^|[/\\])\.\.(?:[/\\]|$)|%2e%2e|%252e|\.\.%2f|\.\.%5c")

_PADROES_VARREDURA: tuple[tuple[re.Pattern[str], str], ...] = (
    (_TRAVERSAL_ROTA, "tentativa de path traversal na rota"),
    (re.compile(r"(?:^|/)\.env(?:$|[./_-])"), "arquivo sensível (.env)"),
    (re.compile(r"(?:^|/)\.(?:git|svn|hg)(?:$|/)"), "repositório exposto (.git/.svn/.hg)"),
    (re.compile(r"(?:^|/)\.(?:htaccess|htpasswd|aws|dockerenv|ds_store)(?:$|/)"), "arquivo oculto sensível"),
    (re.compile(r"(?:^|/)wp-(?:admin|login|content|includes)(?:$|[/.])"), "rota de WordPress"),
    (re.compile(r"(?:^|/)(?:wordpress|xmlrpc\.php)(?:$|/)"), "rota de WordPress"),
    (re.compile(r"(?:^|/)(?:phpmyadmin|pma|adminer|phpinfo)(?:$|[/.])"), "painel administrativo/banco"),
    (re.compile(r"(?:^|/)(?:admin|administrator|cpanel|webmail|manager)(?:$|/)"), "rota administrativa"),
    (re.compile(r"(?:^|/)(?:config|configuration|secrets|backup|debug|cgi-bin)(?:$|[/.])"), "rota de configuração/depuração"),
    (re.compile(r"(?:^|/)(?:server-status|server-info|actuator)(?:$|/)"), "endpoint interno de servidor"),
    (re.compile(r"(?:^|/)etc/passwd(?:$|/)"), "arquivo de sistema (/etc/passwd)"),
    (re.compile(r"\.(?:php|asp|aspx|jsp|cgi|sql|bak|old|ini)(?:$|/)"), "extensão típica de varredura"),
)


def detectar_varredura(caminho: str, raw_path: str | None = None) -> str | None:
    """Verifica se o caminho casa com padrões típicos de scanner. Devolve o motivo curto ou None."""
    candidatos: list[str] = []
    for valor in (raw_path, caminho):
        if not valor:
            continue
        sem_query = valor.split("?", 1)[0]
        menor = sem_query.lower()
        candidatos.append(menor)
        decodificado = unquote(menor)
        if decodificado != menor:
            candidatos.append(decodificado)
            duplo = unquote(decodificado)
            if duplo != decodificado:
                candidatos.append(duplo)
    for texto in candidatos:
        for padrao, motivo in _PADROES_VARREDURA:
            if padrao.search(texto):
                return f"Rota típica de varredura ({motivo})."
    return None


# --- Detector de entrada suspeita (SQLi, XSS, path traversal) ----------------------------------------------------
def _normalizar_entrada(texto: str) -> str:
    sem_acento = "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", sem_acento.lower()).strip()


_ASSINATURAS_ENTRADA: tuple[tuple[re.Pattern[str], str], ...] = (
    # SQLi: tautologias, UNION SELECT, comandos encadeados, comentários SQL, funções de atraso/esquema
    (
        re.compile(r"""['"]\s*(?:or|and)\s+(?:\d+\s*=\s*\d+|'[^']*'\s*=\s*'[^']*'?|"[^"]*"\s*=\s*"[^"]*"?|true\b)"""),
        "SQLi (tautologia)",
    ),
    (re.compile(r"\bunion\s+(?:all\s+)?select\b"), "SQLi (union select)"),
    (
        re.compile(
            r";\s*(?:drop|delete|truncate|alter|insert|update|exec|execute)\b"
            r"|\b(?:drop\s+table|delete\s+from|insert\s+into|truncate\s+table)\b"
        ),
        "SQLi (comando DDL/DML)",
    ),
    (re.compile(r"--"), "SQLi (comentário --)"),
    (re.compile(r"/\*"), "SQLi (comentário /*)"),
    (re.compile(r"\b(?:sleep|pg_sleep|benchmark)\s*\(|\bwaitfor\s+delay\b"), "SQLi (atraso)"),
    (re.compile(r"\b(?:information_schema|sqlite_master|xp_cmdshell)\b"), "SQLi (metadados/sistema)"),
    # XSS: tags de script/embed, URIs javascript/vbscript, handlers inline
    (re.compile(r"<\s*/?\s*script\b"), "XSS (tag script)"),
    (re.compile(r"<\s*(?:iframe|object|embed)\b"), "XSS (tag embutida)"),
    (re.compile(r"\b(?:javascript|vbscript)\s*:"), "XSS (URI executável)"),
    (
        re.compile(r"\bon(?:error|load|click|mouseover|mouseenter|focus|blur|submit|input|change)\s*="),
        "XSS (handler inline)",
    ),
    # Path traversal na entrada
    (re.compile(r"(?:\.\.(?:/|\\)|(?:/|\\)\.\.(?:/|\\|$)|%2e%2e|%252e|\.\.%2f|\.\.%5c|/etc/passwd)"), "path traversal"),
)


def detectar_entrada_suspeita(texto: str) -> list[str]:
    """Identifica assinaturas de SQLi, XSS ou path traversal no texto da pergunta (função pura).

    Normaliza (minúsculas, sem acento) antes de casar. Não bloqueia a pergunta (D2): apenas lista
    os motivos para registro do evento `entrada_suspeita`.
    """
    normalizado = _normalizar_entrada(texto)
    if not normalizado:
        return []
    motivos: list[str] = []
    for padrao, rotulo in _ASSINATURAS_ENTRADA:
        if padrao.search(normalizado):
            motivos.append(rotulo)
    return motivos


# --- Contadores (Redis ou memória) e bloqueio temporário por IP ---------------------------------------------------
class MonitorSeguranca:
    """Detecta força bruta no painel, rajada de 404, bloqueio temporário por IP e deduplica eventos de rate limit.

    Com `contadores` (Redis), tudo é global entre instâncias; se o Redis falhar, cada método usa a memória.
    """

    def __init__(
        self,
        forca_bruta_max: int = 5,
        limite_404: int = 20,
        janela_s: float = 300.0,
        bloqueio_s: float = 900.0,
        relogio: Callable[[], float] = time.monotonic,
        contadores: ContadoresRedis | None = None,
    ) -> None:
        self.contadores = contadores
        self.forca_bruta_max = forca_bruta_max
        self.limite_404 = limite_404
        self.janela_s = janela_s
        self.bloqueio_s = bloqueio_s
        self._relogio = relogio
        self._falhas_401: dict[str, deque[float]] = {}
        self._erros_404: dict[str, deque[float]] = {}
        self._bloqueios: dict[str, float] = {}
        self._ultimo_rate_limit: dict[str, float] = {}
        self._trava = threading.Lock()

    @property
    def global_ativo(self) -> bool:
        """Verdadeiro se os contadores vão ao Redis (chamadas com I/O: rodar fora do event loop)."""
        return self.contadores is not None

    def verificar_api(self, ip: str, limitador: LimitadorJanela) -> tuple[bool, int, bool, int]:
        """Bloqueio e rate limit de uma requisição /api/ (uma ida ao Redis, no máximo).

        Devolve (bloqueado, segundos_de_bloqueio, permitido_pelo_limite, espera_do_limite).
        """
        if self.contadores is not None:
            r = self.contadores.verificar_api(ip, limitador.limite, limitador.janela)
            if r is not None:
                restante, permitido, espera = r
                if restante > 0:
                    return True, restante, True, 0
                return False, 0, permitido, espera
        bloqueado, espera = self._esta_bloqueado_memoria(ip)
        if bloqueado:
            return True, espera, True, 0
        permitido, espera = limitador.verificar(ip)
        return False, 0, permitido, espera

    def esta_bloqueado(self, ip: str) -> tuple[bool, int]:
        """Devolve (bloqueado, segundos_restantes). Limpa bloqueios expirados."""
        if self.contadores is not None:
            restante = self.contadores.segundos_bloqueado(ip)
            if restante is not None:
                return restante > 0, restante
        return self._esta_bloqueado_memoria(ip)

    def _esta_bloqueado_memoria(self, ip: str) -> tuple[bool, int]:
        agora = self._relogio()
        with self._trava:
            ate = self._bloqueios.get(ip)
            if ate is None:
                return False, 0
            if agora < ate:
                return True, max(1, math.ceil(ate - agora))
            del self._bloqueios[ip]
            return False, 0

    def registrar_401(self, ip: str) -> tuple[bool, int, int]:
        """Conta um 401 no painel. Devolve (bloqueou_agora, segundos_bloqueio, contagem)."""
        return self._registrar("401", self._falhas_401, ip, self.forca_bruta_max)

    def registrar_404(self, ip: str) -> tuple[bool, int, int]:
        """Conta um 404. Devolve (bloqueou_agora, segundos_bloqueio, contagem)."""
        return self._registrar("404", self._erros_404, ip, self.limite_404)

    def deve_registrar_rate_limit(self, ip: str, janela: float) -> bool:
        """Permite no máximo um evento `rate_limit` por IP a cada `janela` segundos."""
        if self.contadores is not None:
            r = self.contadores.marcar_evento_rate_limit(ip, janela)
            if r is not None:
                return r
        agora = self._relogio()
        with self._trava:
            ultimo = self._ultimo_rate_limit.get(ip)
            if ultimo is not None and (agora - ultimo) < janela:
                return False
            self._ultimo_rate_limit[ip] = agora
            if len(self._ultimo_rate_limit) > MAX_CHAVES:
                self._limpar_mapa_tempo(self._ultimo_rate_limit, agora - janela)
            return True

    def _registrar(self, tipo: str, mapa: dict[str, deque[float]], ip: str, limite: int) -> tuple[bool, int, int]:
        if limite <= 0 or self.bloqueio_s <= 0:
            return False, 0, 0
        if self.contadores is not None:
            r = self.contadores.registrar_falha(tipo, ip, limite, self.janela_s, self.bloqueio_s)
            if r is not None:
                return r
        return self._registrar_contagem(mapa, ip, limite)

    def _registrar_contagem(self, mapa: dict[str, deque[float]], ip: str, limite: int) -> tuple[bool, int, int]:
        if limite <= 0 or self.bloqueio_s <= 0:
            return False, 0, 0
        agora = self._relogio()
        corte = agora - self.janela_s
        with self._trava:
            ate = self._bloqueios.get(ip)
            if ate is not None:
                if agora < ate:
                    return False, 0, 0  # já bloqueado: não gera novo evento de bloqueio
                del self._bloqueios[ip]
            fila = mapa.setdefault(ip, deque())
            while fila and fila[0] <= corte:
                fila.popleft()
            fila.append(agora)
            if len(mapa) > MAX_CHAVES:
                self._limpar_filas(mapa, corte)
            contagem = len(fila)
            if contagem > limite:
                self._bloqueios[ip] = agora + self.bloqueio_s
                fila.clear()
                if len(self._bloqueios) > MAX_CHAVES:
                    self._limpar_mapa_tempo(self._bloqueios, agora)
                return True, max(1, math.ceil(self.bloqueio_s)), contagem
            return False, 0, contagem

    def _limpar_filas(self, mapa: dict[str, deque[float]], corte: float) -> None:
        for chave in [c for c, f in mapa.items() if not f or f[-1] <= corte]:
            del mapa[chave]
        while len(mapa) > MAX_CHAVES:
            del mapa[next(iter(mapa))]

    def _limpar_mapa_tempo(self, mapa: dict[str, float], corte: float) -> None:
        for chave in [c for c, t in mapa.items() if t <= corte]:
            del mapa[chave]
        while len(mapa) > MAX_CHAVES:
            del mapa[next(iter(mapa))]

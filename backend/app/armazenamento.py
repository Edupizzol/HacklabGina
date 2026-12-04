"""Armazenamento do log de respostas e da fila do humano (só biblioteca padrão).

Na Vercel (serverless) arquivo local não persiste, então o destino é o Redis da Upstash pela API REST.
Sem Redis configurado (ou nos testes) cai para a memória do processo.

Regra de ouro: falha do armazenamento NUNCA derruba a resposta ao usuário. Quem registra usa
`registrar_interacao`, que captura qualquer erro, avisa no log (só o tipo do erro, nunca URL, token ou
mensagem da exceção) e segue.
"""
import hashlib
import json
import logging
import os
import secrets
import threading
import urllib.request
from collections import deque
from datetime import datetime, timezone
from typing import Protocol

from app.config import get_settings

log = logging.getLogger(__name__)

TIMEOUT_S = 3

def prefixo_do_ambiente() -> str:
    """Prefixo das chaves do Redis: `lina:<ambiente>:`. O Redis é um só para Production e Preview, então cada
    ambiente (VERCEL_ENV: production, preview, development; ou "local" fora da Vercel) usa as suas chaves."""
    return f"lina:{os.environ.get('VERCEL_ENV') or 'local'}:"
LIMITE_LOG = 500  # registros guardados (LTRIM 0 499)
LIMITE_EVENTOS = 2000  # eventos de segurança guardados (LTRIM 0 1999)
LIMITE_FEEDBACK = 2000  # feedbacks guardados (LTRIM 0 1999)
TTL_RESPOSTA_S = 30 * 24 * 60 * 60  # 30 dias de validade para o id_resposta emitido
TTL_CACHE_RESPOSTA_S = 60 * 24 * 60 * 60  # 60 dias no cache de respostas da API (a banca avalia depois da entrega)
MAX_PERGUNTA_REGISTRADA = 500
MAX_RESPOSTA_REGISTRADA = 2000
MAX_RESPOSTAS_MEMORIA = 5000


def agora_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def novo_id() -> str:
    """Protocolo curto e legível, ex.: L-3fa91c."""
    return "L-" + secrets.token_hex(3)


def novo_codigo_acesso() -> str:
    """Código de acesso devolvido só na criação do encaminhamento (8 bytes aleatórios url-safe)."""
    return secrets.token_urlsafe(8)


def hash_codigo_acesso(codigo: str) -> str:
    """SHA-256 em hex do código de acesso; só o hash é persistido no armazenamento."""
    return hashlib.sha256(codigo.encode("utf-8")).hexdigest()


class Armazenamento(Protocol):
    def registrar_resposta(self, registro: dict) -> None: ...

    def listar_log(self, limite: int) -> list[dict]: ...

    def criar_encaminhamento(self, registro: dict) -> str: ...

    def obter_encaminhamento(self, id: str) -> dict | None: ...

    def listar_fila(self) -> list[dict]: ...

    def responder_encaminhamento(self, id: str, nota: str) -> dict | None:
        """Marca como respondido e guarda a nota. Devolve o item, ou None se o id não existe."""
        ...

    def registrar_evento_seguranca(self, evento: dict) -> None: ...

    def listar_eventos_seguranca(self, limite: int) -> list[dict]: ...

    def registrar_resposta_emitida(self, id_resposta: str, dados: dict) -> None: ...

    def obter_resposta_emitida(self, id_resposta: str) -> dict | None: ...

    def registrar_feedback(self, registro: dict) -> bool:
        """Grava um feedback único por id_resposta. Devolve False se já houver feedback para o mesmo id."""
        ...

    def listar_feedback(self, limite: int) -> list[dict]: ...

    def obter_resposta_cache(self, chave: str) -> dict | None: ...

    def gravar_resposta_cache(self, chave: str, dados: dict) -> None: ...


def _item_da_fila(id: str, registro: dict) -> dict:
    return {**registro, "id": id, "status": "pendente", "criado_em": registro.get("criado_em") or agora_iso()}


def _marcar_respondido(item: dict, nota: str) -> dict:
    return {**item, "status": "respondido", "nota": nota, "respondido_em": agora_iso()}


class Memoria:
    """Em memória do processo: testes e fallback sem Redis (não é compartilhada entre instâncias)."""

    def __init__(self) -> None:
        self._log: deque[dict] = deque(maxlen=LIMITE_LOG)
        self._eventos: deque[dict] = deque(maxlen=LIMITE_EVENTOS)
        self._fila: dict[str, dict] = {}
        self._respostas: dict[str, dict] = {}
        self._cache: dict[str, dict] = {}
        self._feedback: deque[dict] = deque(maxlen=LIMITE_FEEDBACK)
        self._feedback_ids: dict[str, None] = {}
        self._trava = threading.Lock()

    def registrar_resposta(self, registro: dict) -> None:
        with self._trava:
            self._log.appendleft(dict(registro))

    def listar_log(self, limite: int) -> list[dict]:
        with self._trava:
            return list(self._log)[:limite]

    def criar_encaminhamento(self, registro: dict) -> str:
        with self._trava:
            id = novo_id()
            while id in self._fila:
                id = novo_id()
            self._fila[id] = _item_da_fila(id, registro)
            return id

    def obter_encaminhamento(self, id: str) -> dict | None:
        with self._trava:
            item = self._fila.get(id)
            return dict(item) if item is not None else None

    def listar_fila(self) -> list[dict]:
        with self._trava:
            return [dict(i) for i in self._fila.values()]

    def responder_encaminhamento(self, id: str, nota: str) -> dict | None:
        with self._trava:
            item = self._fila.get(id)
            if item is None:
                return None
            self._fila[id] = _marcar_respondido(item, nota)
            return dict(self._fila[id])

    def registrar_evento_seguranca(self, evento: dict) -> None:
        with self._trava:
            self._eventos.appendleft(dict(evento))

    def listar_eventos_seguranca(self, limite: int) -> list[dict]:
        if limite <= 0:
            return []
        with self._trava:
            return list(self._eventos)[:limite]

    def registrar_resposta_emitida(self, id_resposta: str, dados: dict) -> None:
        with self._trava:
            self._respostas[id_resposta] = dict(dados)
            while len(self._respostas) > MAX_RESPOSTAS_MEMORIA:
                del self._respostas[next(iter(self._respostas))]

    def obter_resposta_cache(self, chave: str) -> dict | None:
        with self._trava:
            item = self._cache.get(chave)
            return dict(item) if item is not None else None

    def gravar_resposta_cache(self, chave: str, dados: dict) -> None:
        with self._trava:
            self._cache[chave] = dict(dados)
            while len(self._cache) > MAX_RESPOSTAS_MEMORIA:
                del self._cache[next(iter(self._cache))]

    def obter_resposta_emitida(self, id_resposta: str) -> dict | None:
        with self._trava:
            item = self._respostas.get(id_resposta)
            return dict(item) if item is not None else None

    def registrar_feedback(self, registro: dict) -> bool:
        with self._trava:
            id_resposta = registro["id_resposta"]
            if id_resposta in self._feedback_ids:
                return False
            self._feedback_ids[id_resposta] = None
            while len(self._feedback_ids) > MAX_RESPOSTAS_MEMORIA:
                del self._feedback_ids[next(iter(self._feedback_ids))]
            self._feedback.appendleft(dict(registro))
            return True

    def listar_feedback(self, limite: int) -> list[dict]:
        if limite <= 0:
            return []
        with self._trava:
            return list(self._feedback)[:limite]


class RedisRest:
    """Upstash Redis pela API REST: POST na URL com o comando como lista JSON, e em /pipeline com várias."""

    def __init__(self, url: str, token: str, timeout: float = TIMEOUT_S) -> None:
        self._url = url.rstrip("/")
        self._token = token
        self._timeout = timeout
        self._prefixo = prefixo_do_ambiente()
        self._chave_log = self._prefixo + "log"
        self._chave_fila = self._prefixo + "fila"
        self._chave_eventos = self._prefixo + "eventos"
        self._chave_feedback = self._prefixo + "feedback"

    def _post(self, caminho: str, corpo: list) -> list | dict:
        req = urllib.request.Request(
            self._url + caminho,
            data=json.dumps(corpo, ensure_ascii=False).encode("utf-8"),
            headers={"Authorization": f"Bearer {self._token}", "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self._timeout) as resposta:
            return json.loads(resposta.read().decode("utf-8"))

    def _comando(self, *args: str):
        dados = self._post("", list(args))
        if isinstance(dados, dict) and dados.get("error"):
            raise RuntimeError("erro do Redis")
        return dados["result"]

    def _pipeline(self, comandos: list[list[str]]) -> list:
        dados = self._post("/pipeline", comandos)
        resultados = []
        for item in dados:
            if item.get("error"):
                raise RuntimeError("erro do Redis")
            resultados.append(item["result"])
        return resultados

    def executar_pipeline(self, comandos: list[list[str]]) -> list:
        """Envia vários comandos numa só ida ao Redis (usado pelos contadores globais do X8)."""
        return self._pipeline(comandos)

    def registrar_resposta(self, registro: dict) -> None:
        texto = json.dumps(registro, ensure_ascii=False)
        self._pipeline([["LPUSH", self._chave_log, texto], ["LTRIM", self._chave_log, "0", str(LIMITE_LOG - 1)]])

    def listar_log(self, limite: int) -> list[dict]:
        linhas = self._comando("LRANGE", self._chave_log, "0", str(max(limite, 1) - 1)) or []
        return [json.loads(l) for l in linhas]

    def criar_encaminhamento(self, registro: dict) -> str:
        for _ in range(5):
            id = novo_id()
            item = _item_da_fila(id, registro)
            if self._comando("HSETNX", self._chave_fila, id, json.dumps(item, ensure_ascii=False)) == 1:
                return id
        raise RuntimeError("não consegui gerar um protocolo único")

    def obter_encaminhamento(self, id: str) -> dict | None:
        atual = self._comando("HGET", self._chave_fila, id)
        return json.loads(atual) if atual is not None else None

    def listar_fila(self) -> list[dict]:
        plano = self._comando("HGETALL", self._chave_fila) or []
        return [json.loads(plano[i + 1]) for i in range(0, len(plano), 2)]  # [campo, valor, campo, valor, ...]

    def responder_encaminhamento(self, id: str, nota: str) -> dict | None:
        atual = self._comando("HGET", self._chave_fila, id)
        if atual is None:
            return None
        item = _marcar_respondido(json.loads(atual), nota)
        self._comando("HSET", self._chave_fila, id, json.dumps(item, ensure_ascii=False))
        return item

    def registrar_evento_seguranca(self, evento: dict) -> None:
        texto = json.dumps(evento, ensure_ascii=False)
        self._pipeline(
            [["LPUSH", self._chave_eventos, texto], ["LTRIM", self._chave_eventos, "0", str(LIMITE_EVENTOS - 1)]]
        )

    def listar_eventos_seguranca(self, limite: int) -> list[dict]:
        if limite <= 0:
            return []
        linhas = self._comando("LRANGE", self._chave_eventos, "0", str(limite - 1)) or []
        return [json.loads(l) for l in linhas]

    def registrar_resposta_emitida(self, id_resposta: str, dados: dict) -> None:
        chave = self._prefixo + "resposta:" + id_resposta
        self._comando("SET", chave, json.dumps(dados, ensure_ascii=False), "EX", str(TTL_RESPOSTA_S))

    def obter_resposta_cache(self, chave: str) -> dict | None:
        atual = self._comando("GET", self._prefixo + "cache:" + chave)
        return json.loads(atual) if atual is not None else None

    def gravar_resposta_cache(self, chave: str, dados: dict) -> None:
        texto = json.dumps(dados, ensure_ascii=False)
        self._comando("SET", self._prefixo + "cache:" + chave, texto, "EX", str(TTL_CACHE_RESPOSTA_S))

    def obter_resposta_emitida(self, id_resposta: str) -> dict | None:
        chave = self._prefixo + "resposta:" + id_resposta
        atual = self._comando("GET", chave)
        return json.loads(atual) if atual is not None else None

    def registrar_feedback(self, registro: dict) -> bool:
        id_resposta = registro["id_resposta"]
        chave_unico = self._prefixo + "feedback:unico:" + id_resposta
        criou = self._comando("SET", chave_unico, "1", "NX", "EX", str(TTL_RESPOSTA_S))
        if criou != "OK":
            return False
        texto = json.dumps(registro, ensure_ascii=False)
        try:
            self._pipeline(
                [["LPUSH", self._chave_feedback, texto], ["LTRIM", self._chave_feedback, "0", str(LIMITE_FEEDBACK - 1)]]
            )
        except Exception:
            # Libera a reserva: sem isso, a nova tentativa da pessoa daria 409 e o feedback se perderia.
            try:
                self._comando("DEL", chave_unico)
            except Exception:
                log.warning("Não consegui liberar a reserva de feedback depois de uma falha.")
            raise
        return True

    def listar_feedback(self, limite: int) -> list[dict]:
        if limite <= 0:
            return []
        linhas = self._comando("LRANGE", self._chave_feedback, "0", str(limite - 1)) or []
        return [json.loads(l) for l in linhas]


_instancia: Armazenamento | None = None


def obter_armazenamento() -> Armazenamento:
    """O armazenamento do processo: Redis se houver URL e token configurados, senão a memória (com aviso)."""
    global _instancia
    if _instancia is None:
        s = get_settings()
        if s.redis_rest_url and s.redis_rest_token:
            _instancia = RedisRest(s.redis_rest_url, s.redis_rest_token)
        else:
            log.warning("Redis não configurado (KV_REST_API_URL/KV_REST_API_TOKEN): log e fila ficam só na memória do processo.")
            _instancia = Memoria()
    return _instancia


def registrar_interacao(
    registro: dict,
    encaminhar: bool,
    *,
    codigo_hash: str | None = None,
    resposta_texto: str | None = None,
) -> str | None:
    """Grava o registro no log, registra o id_resposta emitido e, se `encaminhar`, cria o item da fila.

    Devolve o protocolo (ou None). Qualquer falha é capturada: avisa no log (só o tipo da exceção) e segue.
    """
    protocolo = None
    try:
        arm = obter_armazenamento()
    except Exception as e:
        log.warning("Falha ao obter o armazenamento (%s).", type(e).__name__)
        return None
    if encaminhar:
        try:
            item_fila = {**registro, "codigo_hash": codigo_hash} if codigo_hash else registro
            protocolo = arm.criar_encaminhamento(item_fila)
        except Exception as e:
            log.warning("Falha ao criar o encaminhamento (%s).", type(e).__name__)
    try:
        arm.registrar_resposta({**registro, "protocolo": protocolo})
    except Exception as e:
        log.warning("Falha ao registrar a resposta no armazenamento (%s).", type(e).__name__)
    id_resposta = registro.get("id_resposta")
    if id_resposta:
        try:
            arm.registrar_resposta_emitida(
                id_resposta,
                {
                    "id_resposta": id_resposta,
                    "acao": registro.get("acao", ""),
                    "pergunta": registro.get("pergunta", ""),
                    "resposta": (resposta_texto or "")[:MAX_RESPOSTA_REGISTRADA],
                    "criado_em": registro.get("quando") or agora_iso(),
                },
            )
        except Exception as e:
            log.warning("Falha ao registrar a resposta emitida (%s).", type(e).__name__)
    return protocolo

"""Configuração lida das variáveis de ambiente (modelo em `.env.example`).

Chaves de API não têm valor padrão: se faltarem, ficam `None` e quem usar o
provedor correspondente recebe um erro claro (ver `app.llm.create_provider`).
"""
import os
from dataclasses import dataclass, field
from functools import lru_cache

from dotenv import load_dotenv


def _texto(nome: str) -> str | None:
    valor = os.environ.get(nome, "").strip()
    return valor or None


@dataclass(frozen=True)
class Settings:
    llm_provider: str = "gemini"
    llm_model: str | None = None
    llm_temperature: float = 0.0
    llm_thinking: str = "low"
    llm_timeout_s: float = 20.0
    llm_fallback_provider: str | None = None
    llm_fallback_model: str | None = None
    gemini_api_key: str | None = field(default=None, repr=False)
    groq_api_key: str | None = field(default=None, repr=False)
    rate_limit_per_minute: int = 10
    rate_limit_global: bool = True  # X8: rate limit e bloqueios no Redis (se configurado), compartilhados entre instâncias
    cache_respostas: bool = True  # repete a resposta verificada da mesma pergunta com os mesmos trechos (voz de estúdio)
    ip_header: str = "x-forwarded-for"  # cabeçalho com o IP do cliente (usa o 1º endereço); sem ele, o IP da conexão
    data_referencia_padrao: str | None = None
    redis_rest_url: str | None = field(default=None, repr=False)  # Upstash (log e fila do painel)
    redis_rest_token: str | None = field(default=None, repr=False)
    painel_token: str | None = field(default=None, repr=False)  # acesso ao painel do humano
    seg_forca_bruta_max: int = 5  # máximo de 401 no painel na janela antes de bloquear
    seg_404_max: int = 20  # máximo de 404 na janela antes de bloquear
    seg_janela_s: int = 300  # janela deslizante (segundos) para força bruta e rajada de 404
    seg_bloqueio_s: int = 900  # duração do bloqueio temporário por IP (segundos)


NIVEIS_THINKING = ("low", "medium", "high")


def load_settings() -> Settings:
    """Lê o ambiente (e o `.env`, se existir) e monta as configurações."""
    load_dotenv()
    thinking = (_texto("LLM_THINKING") or "low").lower()
    if thinking not in NIVEIS_THINKING:
        raise ValueError(f"LLM_THINKING inválido: '{thinking}'. Use um destes: {', '.join(NIVEIS_THINKING)}.")
    return Settings(
        llm_provider=(_texto("LLM_PROVIDER") or "gemini").lower(),
        llm_model=_texto("LLM_MODEL"),
        llm_temperature=float(_texto("LLM_TEMPERATURE") or 0),
        llm_thinking=thinking,
        llm_timeout_s=float(_texto("LLM_TIMEOUT_S") or 20),
        llm_fallback_provider=(_texto("LLM_FALLBACK_PROVIDER") or "").lower() or None,
        llm_fallback_model=_texto("LLM_FALLBACK_MODEL"),
        gemini_api_key=_texto("GEMINI_API_KEY"),
        groq_api_key=_texto("GROQ_API_KEY"),
        rate_limit_per_minute=int(_texto("RATE_LIMIT_PER_MINUTE") or 10),
        rate_limit_global=(_texto("RATE_LIMIT_GLOBAL") or "1").lower() not in ("0", "false", "nao", "não", "off"),
        cache_respostas=(_texto("CACHE_RESPOSTAS") or "1").lower() not in ("0", "false", "nao", "não", "off"),
        ip_header=(_texto("IP_HEADER") or "x-forwarded-for").lower(),
        data_referencia_padrao=_texto("DATA_REFERENCIA_PADRAO"),
        redis_rest_url=_texto("KV_REST_API_URL") or _texto("UPSTASH_REDIS_REST_URL"),
        redis_rest_token=_texto("KV_REST_API_TOKEN") or _texto("UPSTASH_REDIS_REST_TOKEN"),
        painel_token=_texto("PAINEL_TOKEN"),
        seg_forca_bruta_max=int(_texto("SEG_FORCA_BRUTA_MAX") or 5),
        seg_404_max=int(_texto("SEG_404_MAX") or 20),
        seg_janela_s=int(_texto("SEG_JANELA_S") or 300),
        seg_bloqueio_s=int(_texto("SEG_BLOQUEIO_S") or 900),
    )


@lru_cache
def get_settings() -> Settings:
    return load_settings()

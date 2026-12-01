from app.config import Settings
from app.llm.base import LLMProvider
from app.llm.fake import FakeProvider
from app.llm.reserva import ProvedorComReserva
from app.llm.retentativa import ProvedorComRetentativa

PROVEDORES = ("gemini", "groq", "fake")


def _criar(settings: Settings, nome: str, modelo: str | None, var_provedor: str, var_modelo: str) -> LLMProvider:
    """Cria um provedor (já com retentativa). Erros citam a variável que falta, nunca o valor de uma chave."""
    if nome == "fake":
        return FakeProvider()
    if nome not in PROVEDORES:
        raise ValueError(f"{var_provedor} desconhecido: '{nome}'. Use um destes: {', '.join(PROVEDORES)}.")
    nome_chave = "GEMINI_API_KEY" if nome == "gemini" else "GROQ_API_KEY"
    chave = settings.gemini_api_key if nome == "gemini" else settings.groq_api_key
    if not chave:
        raise ValueError(f"Falta a variável {nome_chave} (necessária para {var_provedor}={nome}).")
    if not modelo:
        raise ValueError(f"Falta a variável {var_modelo} (necessária para {var_provedor}={nome}).")
    if nome == "gemini":
        from app.llm.gemini import GeminiProvider

        return ProvedorComRetentativa(
            GeminiProvider(chave, modelo, settings.llm_temperature, settings.llm_thinking, settings.llm_timeout_s)
        )
    from app.llm.groq import GroqProvider

    return ProvedorComRetentativa(GroqProvider(chave, modelo, settings.llm_temperature, settings.llm_timeout_s))


def create_provider_for(settings: Settings, nome: str, modelo: str | None, var_provedor: str, var_modelo: str) -> LLMProvider:
    """Cria um provedor avulso (com retentativa, sem reserva), por exemplo o do juiz da avaliação.

    As mensagens de erro citam `var_provedor` e `var_modelo`, nunca o valor de uma chave.
    """
    return _criar(settings, nome.lower(), modelo, var_provedor, var_modelo)


def create_provider(settings: Settings) -> LLMProvider:
    """Cria o provedor escolhido por `LLM_PROVIDER`, com reserva se `LLM_FALLBACK_*` estiver preenchido.

    Levanta `ValueError` em português dizendo qual variável falta.
    """
    principal = _criar(settings, settings.llm_provider, settings.llm_model, "LLM_PROVIDER", "LLM_MODEL")
    if not settings.llm_fallback_provider and not settings.llm_fallback_model:
        return principal
    if not (settings.llm_fallback_provider and settings.llm_fallback_model):
        raise ValueError("LLM_FALLBACK_PROVIDER e LLM_FALLBACK_MODEL devem ser preenchidos juntos (ou os dois vazios).")
    reserva = _criar(
        settings, settings.llm_fallback_provider, settings.llm_fallback_model,
        "LLM_FALLBACK_PROVIDER", "LLM_FALLBACK_MODEL",
    )
    return ProvedorComReserva(principal, reserva)


__all__ = [
    "LLMProvider", "FakeProvider", "ProvedorComRetentativa", "ProvedorComReserva", "create_provider", "create_provider_for", "PROVEDORES",
]

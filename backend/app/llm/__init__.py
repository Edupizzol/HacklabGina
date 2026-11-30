from app.config import Settings
from app.llm.base import LLMProvider
from app.llm.fake import FakeProvider
from app.llm.retentativa import ProvedorComRetentativa

PROVEDORES = ("gemini", "groq", "fake")


def create_provider(settings: Settings) -> LLMProvider:
    """Cria o provedor escolhido por `LLM_PROVIDER`.

    Levanta `ValueError` em português dizendo qual variável falta. Nunca inclui
    o valor de uma chave na mensagem.
    """
    nome = settings.llm_provider
    if nome == "fake":
        return FakeProvider()
    if nome not in PROVEDORES:
        raise ValueError(
            f"LLM_PROVIDER desconhecido: '{nome}'. Use um destes: {', '.join(PROVEDORES)}."
        )
    nome_chave = "GEMINI_API_KEY" if nome == "gemini" else "GROQ_API_KEY"
    chave = settings.gemini_api_key if nome == "gemini" else settings.groq_api_key
    if not chave:
        raise ValueError(f"Falta a variável {nome_chave} (necessária para LLM_PROVIDER={nome}).")
    if not settings.llm_model:
        raise ValueError(f"Falta a variável LLM_MODEL (necessária para LLM_PROVIDER={nome}).")
    if nome == "gemini":
        from app.llm.gemini import GeminiProvider

        return ProvedorComRetentativa(
            GeminiProvider(chave, settings.llm_model, settings.llm_temperature, settings.llm_thinking)
        )
    from app.llm.groq import GroqProvider

    return ProvedorComRetentativa(GroqProvider(chave, settings.llm_model, settings.llm_temperature))


__all__ = ["LLMProvider", "FakeProvider", "ProvedorComRetentativa", "create_provider", "PROVEDORES"]

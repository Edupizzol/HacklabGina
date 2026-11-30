from typing import Protocol


class LLMProvider(Protocol):
    """Contrato de qualquer provedor de LLM do projeto."""

    def generate_json(self, system: str, user: str) -> str:
        """Envia as instruções (`system`) e a entrada (`user`); devolve o texto JSON bruto."""
        ...

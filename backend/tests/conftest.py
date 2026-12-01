import pytest

import app.armazenamento as armazenamento
import app.main as main
from app.armazenamento import Memoria
from app.ratelimit import LimitadorJanela


@pytest.fixture(autouse=True)
def limitador_desligado(monkeypatch):
    """Cada teste começa sem rate limit (o limitador global não vaza contagem entre testes).

    Os testes de rate limit trocam por um limitador próprio.
    """
    monkeypatch.setattr(main, "limitador", LimitadorJanela(0))


@pytest.fixture(autouse=True)
def monitor_seguranca_limpo(monkeypatch):
    """Cada teste começa com contadores e bloqueios de segurança zerados."""
    monkeypatch.setattr(main, "monitor_seguranca", None)


@pytest.fixture(autouse=True)
def ambiente_local(monkeypatch):
    """Os testes não dependem de onde rodam: sem VERCEL_ENV as chaves do Redis são `lina:local:*`."""
    monkeypatch.delenv("VERCEL_ENV", raising=False)


@pytest.fixture(autouse=True)
def armazenamento_em_memoria(monkeypatch):
    """Cada teste tem log e fila novos em memória: nada vaza entre testes e nunca se fala com o Redis de verdade."""
    monkeypatch.setattr(armazenamento, "_instancia", Memoria())

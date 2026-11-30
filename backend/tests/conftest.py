import pytest

import app.main as main
from app.ratelimit import LimitadorJanela


@pytest.fixture(autouse=True)
def limitador_desligado(monkeypatch):
    """Cada teste começa sem rate limit (o limitador global não vaza contagem entre testes).

    Os testes de rate limit trocam por um limitador próprio.
    """
    monkeypatch.setattr(main, "limitador", LimitadorJanela(0))

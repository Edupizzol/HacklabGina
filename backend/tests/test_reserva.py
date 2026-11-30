from datetime import date

import pytest

from app.config import Settings
from app.geracao import gerar
from app.llm import FakeProvider, ProvedorComReserva, ProvedorComRetentativa, create_provider
from app.llm.retentativa import eh_transitorio

CHAVE = "chave-secreta-de-teste-123"
VALIDO = '{"acao":"abster_e_encaminhar","resposta":"Vou chamar alguém.","citacoes":[]}'


class ServerError(Exception):
    pass


class Modelo:
    """Provedor de teste: falha com os erros dados (sempre, se `sempre`) ou responde."""

    def __init__(self, nome, erro=None, resposta=VALIDO):
        self.nome, self.erro, self.resposta = nome, erro, resposta
        self.chamadas = 0
        self.ultimo_modelo = None

    def generate_json(self, system, user):
        self.chamadas += 1
        if self.erro:
            raise self.erro
        self.ultimo_modelo = self.nome
        return self.resposta


def _com_retentativa(m, pausas):
    return ProvedorComRetentativa(m, dormir=pausas.append)


def test_principal_esgota_com_erro_transitorio_e_o_reserva_responde():
    pausas = []
    principal, reserva = Modelo("gemini:principal", ServerError()), Modelo("gemini:reserva")
    p = ProvedorComReserva(_com_retentativa(principal, pausas), _com_retentativa(reserva, pausas))
    assert p.ultimo_modelo is None
    assert p.generate_json("s", "u") == VALIDO
    assert principal.chamadas == 3 and reserva.chamadas == 1
    assert p.ultimo_modelo == "gemini:reserva"


def test_principal_responde_e_o_reserva_nao_e_chamado():
    principal, reserva = Modelo("gemini:principal"), Modelo("gemini:reserva")
    p = ProvedorComReserva(_com_retentativa(principal, []), _com_retentativa(reserva, []))
    p.generate_json("s", "u")
    assert reserva.chamadas == 0 and p.ultimo_modelo == "gemini:principal"


def test_erro_nao_transitorio_do_principal_nao_vai_para_o_reserva():
    principal, reserva = Modelo("a", ValueError("x")), Modelo("b")
    p = ProvedorComReserva(_com_retentativa(principal, []), _com_retentativa(reserva, []))
    with pytest.raises(ValueError):
        p.generate_json("s", "u")
    assert principal.chamadas == 1 and reserva.chamadas == 0


def test_reserva_tambem_falha_relanca_o_erro_do_reserva():
    principal, reserva = Modelo("a", ServerError("p")), Modelo("b", ServerError("r"))
    p = ProvedorComReserva(_com_retentativa(principal, []), _com_retentativa(reserva, []))
    with pytest.raises(ServerError, match="r"):
        p.generate_json("s", "u")


def test_sem_reserva_configurada_comportamento_atual():
    p = create_provider(Settings(llm_provider="gemini", llm_model="m", gemini_api_key=CHAVE))
    assert isinstance(p, ProvedorComRetentativa)
    assert not isinstance(p, ProvedorComReserva)


def test_com_reserva_configurada_a_fabrica_devolve_provedor_com_reserva():
    p = create_provider(
        Settings(
            llm_provider="gemini", llm_model="principal", gemini_api_key=CHAVE,
            llm_fallback_provider="gemini", llm_fallback_model="reserva",
        )
    )
    assert isinstance(p, ProvedorComReserva)
    assert p.principal.provider._model == "principal" and p.reserva.provider._model == "reserva"


def test_reserva_com_chave_ausente_levanta_valueerror_claro():
    with pytest.raises(ValueError, match="GROQ_API_KEY") as e:
        create_provider(
            Settings(
                llm_provider="gemini", llm_model="m", gemini_api_key=CHAVE,
                llm_fallback_provider="groq", llm_fallback_model="x",
            )
        )
    assert CHAVE not in str(e.value)


def test_reserva_pela_metade_levanta_valueerror():
    with pytest.raises(ValueError, match="juntos"):
        create_provider(Settings(llm_provider="fake", llm_fallback_provider="gemini"))


def test_resposta_traz_o_modelo_que_respondeu():
    fake = FakeProvider(VALIDO)
    assert gerar(fake, "pergunta", date(2026, 10, 28), []).modelo == "fake"
    principal, reserva = Modelo("gemini:principal", ServerError()), Modelo("gemini:reserva")
    p = ProvedorComReserva(_com_retentativa(principal, []), _com_retentativa(reserva, []))
    assert gerar(p, "pergunta", date(2026, 10, 28), []).modelo == "gemini:reserva"


def test_resposta_de_falha_nao_traz_modelo():
    r = gerar(_com_retentativa(Modelo("x", ValueError("y")), []), "pergunta", date(2026, 10, 28), [])
    assert r.erro and r.modelo is None


def test_timeout_conta_como_transitorio():
    class ReadTimeout(Exception):
        pass

    assert eh_transitorio(TimeoutError())
    assert eh_transitorio(ReadTimeout())
    assert not eh_transitorio(ValueError())


def test_timeout_chega_aos_clientes():
    gemini = create_provider(Settings(llm_provider="gemini", llm_model="m", gemini_api_key=CHAVE, llm_timeout_s=7.5))
    assert gemini.provider._client._api_client._http_options.timeout == 7500  # SDK usa milissegundos
    groq = create_provider(Settings(llm_provider="groq", llm_model="m", groq_api_key=CHAVE, llm_timeout_s=7.5))
    assert groq.provider._client.timeout == 7.5 and groq.provider._client.max_retries == 0


def test_configuracao_le_as_variaveis_novas(monkeypatch):
    from app.config import load_settings

    monkeypatch.setenv("LLM_TIMEOUT_S", "12")
    monkeypatch.setenv("LLM_FALLBACK_PROVIDER", "Gemini")
    monkeypatch.setenv("LLM_FALLBACK_MODEL", "flash-x")
    s = load_settings()
    assert (s.llm_timeout_s, s.llm_fallback_provider, s.llm_fallback_model) == (12.0, "gemini", "flash-x")
    monkeypatch.setenv("LLM_TIMEOUT_S", "")
    monkeypatch.setenv("LLM_FALLBACK_PROVIDER", "")
    monkeypatch.setenv("LLM_FALLBACK_MODEL", "")
    s = load_settings()
    assert (s.llm_timeout_s, s.llm_fallback_provider, s.llm_fallback_model) == (20.0, None, None)

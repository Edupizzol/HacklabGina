import logging

import pytest

from app.llm.retentativa import ProvedorComRetentativa, eh_transitorio


class ServerError(Exception):  # mesmo nome da classe do SDK do Gemini
    pass


class ErroComCodigo(Exception):
    def __init__(self, code=None, status_code=None):
        super().__init__("detalhe-sigiloso")
        self.code = code
        self.status_code = status_code


class Sequencia:
    """Provedor que falha com as exceções dadas, na ordem, e depois devolve 'ok'."""

    def __init__(self, *erros):
        self.erros = list(erros)
        self.chamadas = 0

    def generate_json(self, system, user):
        self.chamadas += 1
        if self.erros:
            raise self.erros.pop(0)
        return "ok"


def _embrulhar(provedor, pausas):
    return ProvedorComRetentativa(provedor, dormir=pausas.append)


def test_falha_transitoria_duas_vezes_e_depois_sucesso():
    pausas = []
    provedor = Sequencia(ServerError(), ServerError())
    assert _embrulhar(provedor, pausas).generate_json("s", "u") == "ok"
    assert provedor.chamadas == 3
    assert pausas == [2, 4]


def test_erro_nao_transitorio_relanca_sem_dormir():
    pausas = []
    provedor = Sequencia(ValueError("x"))
    with pytest.raises(ValueError):
        _embrulhar(provedor, pausas).generate_json("s", "u")
    assert provedor.chamadas == 1 and pausas == []


def test_tres_falhas_transitorias_relanca_a_ultima():
    pausas = []
    ultima = ServerError("terceira")
    provedor = Sequencia(ServerError("primeira"), ServerError("segunda"), ultima)
    with pytest.raises(ServerError) as erro:
        _embrulhar(provedor, pausas).generate_json("s", "u")
    assert erro.value is ultima
    assert provedor.chamadas == 3 and pausas == [2, 4]


def test_excecao_com_code_503_conta_como_transitoria():
    pausas = []
    provedor = Sequencia(ErroComCodigo(code=503))
    assert _embrulhar(provedor, pausas).generate_json("s", "u") == "ok"
    assert pausas == [2]


@pytest.mark.parametrize("erro", [ErroComCodigo(code=429), ErroComCodigo(status_code=502), ErroComCodigo(code=500), ErroComCodigo(status_code=504)])
def test_codigos_transitorios(erro):
    assert eh_transitorio(erro)


@pytest.mark.parametrize("erro", [ErroComCodigo(code=400), ErroComCodigo(status_code=401), ErroComCodigo(code=403), ValueError(), KeyError()])
def test_codigos_e_classes_nao_transitorios(erro):
    assert not eh_transitorio(erro)


@pytest.mark.parametrize("nome", ["ServerError", "InternalServerError", "RateLimitError", "APIConnectionError", "APITimeoutError"])
def test_classes_transitorias_pelo_nome(nome):
    assert eh_transitorio(type(nome, (Exception,), {})())


def test_log_traz_so_o_tipo_nunca_a_mensagem(caplog):
    provedor = Sequencia(ErroComCodigo(code=503))
    with caplog.at_level(logging.WARNING):
        _embrulhar(provedor, []).generate_json("s", "u")
    assert "nova tentativa 1 após ErroComCodigo" in caplog.text
    assert "detalhe-sigiloso" not in caplog.text

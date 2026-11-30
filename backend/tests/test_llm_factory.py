import pytest

from app.config import Settings
from app.llm import FakeProvider, create_provider

CHAVE = "chave-secreta-de-teste-123"


def test_fake_nao_precisa_de_chave_nem_modelo():
    provedor = create_provider(Settings(llm_provider="fake"))
    assert isinstance(provedor, FakeProvider)
    saida = provedor.generate_json("instrucoes", "pergunta")
    assert "abster_e_encaminhar" in saida
    assert provedor.last_call == {"system": "instrucoes", "user": "pergunta"}


@pytest.mark.parametrize(
    "provedor,variavel",
    [("gemini", "GEMINI_API_KEY"), ("groq", "GROQ_API_KEY")],
)
def test_sem_chave_diz_qual_variavel_falta(provedor, variavel):
    with pytest.raises(ValueError, match=variavel):
        create_provider(Settings(llm_provider=provedor, llm_model="modelo-x"))


@pytest.mark.parametrize(
    "provedor,chaves",
    [("gemini", {"gemini_api_key": CHAVE}), ("groq", {"groq_api_key": CHAVE})],
)
def test_sem_modelo_diz_que_falta_llm_model(provedor, chaves):
    with pytest.raises(ValueError, match="LLM_MODEL"):
        create_provider(Settings(llm_provider=provedor, **chaves))


def test_provedor_desconhecido():
    with pytest.raises(ValueError, match="desconhecido"):
        create_provider(Settings(llm_provider="inexistente"))


@pytest.mark.parametrize(
    "settings",
    [
        Settings(llm_provider="gemini", gemini_api_key=CHAVE),
        Settings(llm_provider="groq", groq_api_key=CHAVE),
        Settings(llm_provider="inexistente", gemini_api_key=CHAVE, groq_api_key=CHAVE),
    ],
)
def test_mensagem_de_erro_nao_contem_a_chave(settings):
    with pytest.raises(ValueError) as erro:
        create_provider(settings)
    assert CHAVE not in str(erro.value)

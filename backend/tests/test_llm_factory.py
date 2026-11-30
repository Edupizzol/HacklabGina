import pytest

from app.config import Settings
from app.llm import FakeProvider, ProvedorComRetentativa, create_provider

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


def test_gemini_recebe_o_nivel_de_raciocinio():
    provedor = create_provider(Settings(llm_provider="gemini", llm_model="m", gemini_api_key=CHAVE, llm_thinking="medium"))
    assert isinstance(provedor, ProvedorComRetentativa)
    assert provedor.provider._thinking == "medium"
    assert Settings().llm_thinking == "low"


def test_llm_thinking_invalido_na_configuracao(monkeypatch):
    from app.config import load_settings

    monkeypatch.setenv("LLM_THINKING", "altissimo")
    with pytest.raises(ValueError, match="LLM_THINKING"):
        load_settings()


def test_gemini_e_groq_vem_embrulhados_e_o_fake_nao():
    assert isinstance(create_provider(Settings(llm_provider="gemini", llm_model="m", gemini_api_key=CHAVE)), ProvedorComRetentativa)
    assert isinstance(create_provider(Settings(llm_provider="groq", llm_model="m", groq_api_key=CHAVE)), ProvedorComRetentativa)
    assert type(create_provider(Settings(llm_provider="fake"))) is FakeProvider

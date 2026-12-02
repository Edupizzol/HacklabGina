"""Cenário E2E de erros HTTP (429 rate limit e 503 provedor indisponível)."""
import re

from playwright.sync_api import Page, expect


def test_erro_429_rate_limit_mostra_mensagem_clara(
    page: Page,
    subprocess_server,
    permitir_erro_console: list[re.Pattern[str]],
) -> None:
    """Cenário 8a: rate limit baixo via env dispara 429 e mostra aviso claro ao usuário."""
    permitir_erro_console.append(re.compile(r"status of 429"))

    url = subprocess_server({"RATE_LIMIT_PER_MINUTE": "1", "LLM_PROVIDER": "fake"})
    page.goto(url)

    # 1ª pergunta consome a cota de 1 requisição por minuto
    page.get_by_role("textbox", name="Sua pergunta").fill("Primeira pergunta de teste")
    page.get_by_role("button", name="Perguntar").click()
    expect(page.get_by_role("article", name=re.compile(r"^Resposta da Lina:"))).to_be_visible()

    # 2ª pergunta estoura o rate limit (429)
    page.get_by_role("textbox", name="Sua pergunta").fill("Segunda pergunta logo em seguida")
    page.get_by_role("button", name="Perguntar").click()

    aviso = page.get_by_role("article", name="Aviso da Lina: Aguarde um pouco")
    expect(aviso).to_be_visible()
    expect(aviso).to_contain_text("Muitas perguntas em pouco tempo")


def test_erro_503_provedor_quebrado_mostra_mensagem_clara(
    page: Page,
    subprocess_server,
    permitir_erro_console: list[re.Pattern[str]],
) -> None:
    """Cenário 8b: provedor sem chave configurada devolve 503 e mostra mensagem clara sem vazar detalhes."""
    permitir_erro_console.append(re.compile(r"status of 503"))

    # LLM_PROVIDER=gemini sem GEMINI_API_KEY faz create_provider levantar ValueError -> HTTP 503
    url = subprocess_server({"LLM_PROVIDER": "gemini", "GEMINI_API_KEY": "", "LLM_MODEL": ""})
    page.goto(url)

    page.get_by_role("textbox", name="Sua pergunta").fill("Posso pedir resgate com 20 dias?")
    page.get_by_role("button", name="Perguntar").click()

    aviso = page.get_by_role("article", name="Aviso da Lina: Indisponível")
    expect(aviso).to_be_visible()
    expect(aviso).to_contain_text("A Lina está indisponível no momento. Tente de novo em instantes.")

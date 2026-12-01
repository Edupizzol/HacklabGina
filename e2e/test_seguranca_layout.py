"""Cenários E2E de segurança na UI (XSS) e responsividade em viewport mobile (390 px)."""
import re

from playwright.sync_api import Browser, Page, expect


def test_injecao_html_na_ui_renderiza_como_texto_sem_executar(page: Page, server_url: str) -> None:
    """Cenário 9: payload com <img onerror=...> aparece como texto e window.__xss fica indefinido."""
    payload = "<img src=x onerror=window.__xss=1>"

    page.goto(server_url)
    page.get_by_role("textbox", name="Sua pergunta").fill(payload)
    page.get_by_role("button", name="Perguntar").click()

    conversa = page.get_by_role("log", name="Conversa com a Lina")
    expect(conversa.get_by_text(payload, exact=True)).to_be_visible()
    expect(page.get_by_role("article", name=re.compile(r"^Resposta da Lina:"))).to_be_visible()

    assert page.evaluate("() => window.__xss") is None
    assert conversa.get_by_role("img").count() == 0


def test_viewport_mobile_390px_sem_scroll_horizontal(browser: Browser, server_url: str) -> None:
    """Cenário 10: em viewport 390 px, o chat não tem scroll horizontal (scrollWidth <= innerWidth)."""
    erros_console: list[str] = []
    erros_pagina: list[str] = []

    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    try:
        page = ctx.new_page()
        page.set_default_timeout(10000)
        page.on("console", lambda msg: erros_console.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda exc: erros_pagina.append(str(exc)))

        page.goto(server_url)
        assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth")

        # Também verifica após enviar uma pergunta com citação e aviso de mudança
        page.get_by_role("textbox", name="Data de referência").fill("2026-11-15")
        page.get_by_role("textbox", name="Sua pergunta").fill("Posso pedir resgate com 20 dias?")
        page.get_by_role("button", name="Perguntar").click()

        expect(page.get_by_role("article", name="Resposta da Lina: Resposta com fonte")).to_be_visible()
        medidas = page.evaluate(
            "() => ({scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth})"
        )
        assert medidas["scrollWidth"] <= medidas["innerWidth"], (
            f"Scroll horizontal detectado em 390 px: {medidas}"
        )

        assert not erros_pagina, f"Exceções JS no viewport mobile: {erros_pagina}"
        assert not erros_console, f"Erros de console no viewport mobile: {erros_console}"
    finally:
        ctx.close()

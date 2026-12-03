"""Cenários E2E do chat principal: citação, mudança, histórico, abstenção/protocolo e feedback."""
import re

from playwright.sync_api import Page, expect

from conftest import PAINEL_TOKEN_TESTE


def _perguntar(page: Page, texto: str, data_ref: str | None = None) -> None:
    if data_ref is not None:
        page.get_by_role("textbox", name="Data de referência").fill(data_ref)
    page.get_by_role("textbox", name="Sua pergunta").fill(texto)
    page.get_by_role("button", name="Perguntar").click()


def test_resposta_com_citacao_e_painel_teclado(page: Page, server_url: str) -> None:
    """Cenário 1: pergunta de resgate mostra resposta, item 7.2 e trecho abre/fecha pelo teclado."""
    page.goto(server_url)
    _perguntar(page, "Posso pedir resgate com 20 dias?", data_ref="2026-11-15")

    resposta = page.get_by_role("article", name="Resposta da Lina: Resposta com fonte")
    expect(resposta).to_be_visible()
    expect(resposta).to_contain_text("30 dias corridos")

    botao_citacao = resposta.get_by_role("button", name=re.compile(r"^(?!.*histórico).*item 7\.2"))
    expect(botao_citacao).to_be_visible()
    expect(botao_citacao).to_have_attribute("aria-expanded", "false")

    trecho_titulo = resposta.get_by_text("Item 7.2 · Resgate")
    expect(trecho_titulo).to_be_hidden()

    # Abre pelo teclado (Enter)
    botao_citacao.focus()
    page.keyboard.press("Enter")
    expect(botao_citacao).to_have_attribute("aria-expanded", "true")
    expect(trecho_titulo).to_be_visible()
    expect(resposta).to_contain_text("O pedido de resgate pode ser apresentado a partir de 30 dias corridos")

    # Fecha pelo teclado (Space)
    botao_citacao.focus()
    page.keyboard.press("Space")
    expect(botao_citacao).to_have_attribute("aria-expanded", "false")
    expect(trecho_titulo).to_be_hidden()


def test_aviso_de_mudanca_em_15_11_2026(page: Page, server_url: str) -> None:
    """Cenário 2: em 15/11/2026, aparece 'Esta regra mudou' com 'Antes' e 'Agora'."""
    page.goto(server_url)
    _perguntar(page, "Posso pedir resgate com 20 dias?", data_ref="2026-11-15")

    aviso = page.get_by_role("group", name="Regra alterada, item 7.2")
    expect(aviso).to_be_visible()
    expect(aviso).to_contain_text("Esta regra mudou")
    expect(aviso).to_contain_text("Antes (v1.0, 01/01/2026 a 30/09/2026):")
    expect(aviso).to_contain_text("60 dias corridos")
    expect(aviso).to_contain_text("Agora (desde 01/10/2026):")
    expect(aviso).to_contain_text("30 dias corridos")


def test_historico_do_item_7_2_mostra_v2_vigente_e_v3_futura(page: Page, server_url: str) -> None:
    """Cenário 3 (X2): 'Ver histórico' do item 7.2 mostra v2 vigente e v3 futura."""
    page.goto(server_url)
    _perguntar(page, "Posso pedir resgate com 20 dias?", data_ref="2026-11-15")

    resposta = page.get_by_role("article", name="Resposta da Lina: Resposta com fonte")
    resposta.get_by_role("button", name=re.compile(r"^(?!.*histórico).*item 7\.2")).click()

    botao_historico = resposta.get_by_role("button", name="Ver histórico")
    expect(botao_historico).to_be_visible()
    botao_historico.click()

    expect(resposta.get_by_role("button", name="Ocultar histórico")).to_be_visible()
    expect(resposta).to_contain_text("Histórico de versões · Item 7.2")

    item_v2 = resposta.get_by_role("listitem").filter(has_text="v2.0").filter(has_text="Vigente na data da pergunta")
    expect(item_v2).to_be_visible()
    expect(item_v2).to_contain_text("30 dias corridos")

    item_v3 = resposta.get_by_role("listitem").filter(has_text="v3.0").filter(has_text="Futura (ainda não vale)")
    expect(item_v3).to_be_visible()
    expect(item_v3).to_contain_text("15 dias corridos")


def test_abstencao_protocolo_e_resposta_humana(page: Page, server_url: str) -> None:
    """Cenário 4 (X1): abstenção gera protocolo; link 'Acompanhar' mostra aguardando; após resposta via API, mostra a nota."""
    page.goto(server_url)
    _perguntar(page, "Quanto vou pagar de imposto de renda?", data_ref="2026-11-15")

    resposta = page.get_by_role("article", name="Resposta da Lina: Encaminhado para a equipe")
    expect(resposta).to_be_visible()

    texto_protocolo = resposta.get_by_text(re.compile(r"Protocolo:\s*L-[0-9a-f]{6}")).inner_text()
    m = re.search(r"(L-[0-9a-f]{6})", texto_protocolo)
    assert m, f"Protocolo não encontrado em: {texto_protocolo}"
    protocolo = m.group(1)

    resposta.get_by_role("link", name="Acompanhar este protocolo").click()

    secao_protocolo = page.get_by_role("region", name="Acompanhar protocolo")
    expect(secao_protocolo).to_be_visible()
    expect(secao_protocolo).to_contain_text(f"Protocolo {protocolo}")
    expect(secao_protocolo).to_contain_text("Aguardando resposta")
    expect(secao_protocolo).to_contain_text("aguardando resposta da equipe")

    # Humano responde via API do painel
    nota_humana = "A tributação depende do regime fiscal aplicável. Consulte o assessor."
    resp_api = page.request.post(
        f"{server_url}/api/painel/fila/{protocolo}/responder",
        headers={"Authorization": f"Bearer {PAINEL_TOKEN_TESTE}"},
        data={"nota": nota_humana},
    )
    assert resp_api.status == 200, f"Falha ao responder protocolo via API: {resp_api.status} {resp_api.text()}"

    secao_protocolo.get_by_role("button", name="Atualizar status").click()
    expect(secao_protocolo).to_contain_text("Respondido pela equipe")
    expect(secao_protocolo).to_contain_text(nota_humana)


def test_feedback_negativo_com_comentario_aparece_no_painel(page: Page, server_url: str) -> None:
    """Cenário 5 (X3): 'Não ajudou' com comentário mostra 'Obrigado' e o painel lista o comentário."""
    comentario = "Faltou explicar o prazo de liquidação do resgate."

    page.goto(server_url)
    _perguntar(page, "Posso pedir resgate com 20 dias?", data_ref="2026-11-15")

    resposta = page.get_by_role("article", name="Resposta da Lina: Resposta com fonte")
    resposta.get_by_role("button", name="Não ajudou").click()

    campo = resposta.get_by_label("O que faltou? (opcional)")
    expect(campo).to_be_visible()
    campo.fill(comentario)
    resposta.get_by_role("button", name="Enviar retorno").click()

    expect(resposta).to_contain_text("Obrigado pelo retorno")

    # Confere no painel que o comentário foi listado
    page.goto(f"{server_url}/painel")
    page.get_by_label("Token de acesso").fill(PAINEL_TOKEN_TESTE)
    page.get_by_role("button", name="Entrar").click()

    aba_feedback = page.get_by_role("tab", name=re.compile(r"^Retornos"))
    expect(aba_feedback).to_be_visible()
    aba_feedback.click()

    painel_feedback = page.get_by_role("tabpanel", name=re.compile(r"^Retornos"))
    expect(painel_feedback).to_be_visible()
    expect(painel_feedback).to_contain_text(comentario)


def test_reperguntar_em_nova_data_e_limpar_conversa(page: Page, server_url: str) -> None:
    """Trocar a data oferece repetir a última pergunta em 1 clique e 'Limpar conversa' restaura o início."""
    page.goto(server_url)
    _perguntar(page, "Posso pedir resgate com 20 dias?", data_ref="2026-11-15")

    respostas = page.get_by_role("article", name="Resposta da Lina: Resposta com fonte")
    expect(respostas).to_have_count(1)
    expect(respostas.first).to_contain_text("30 dias corridos")
    expect(page.get_by_role("article", name="Sua pergunta").first).to_contain_text("Consulta em 15/11/2026")
    expect(page.locator("#boas-vindas")).to_be_hidden()

    # Clica no atalho da regra antiga (15/09/2026) -> aparece barra para reperguntar em 1 clique
    page.get_by_role("button", name="Regra antiga 15/09/2026").click()
    botao_reperguntar = page.get_by_role("button", name="Repetir última pergunta nesta data")
    expect(botao_reperguntar).to_be_in_viewport()
    botao_reperguntar.click()

    expect(respostas).to_have_count(2)
    expect(respostas.nth(1)).to_contain_text("60 dias corridos")
    expect(botao_reperguntar).to_be_hidden()

    # Limpar conversa restaura as boas-vindas com os exemplos visíveis
    botao_limpar = page.get_by_role("button", name="Limpar conversa")
    expect(botao_limpar).to_be_visible()
    botao_limpar.click()

    expect(respostas).to_have_count(0)
    expect(botao_limpar).to_be_hidden()
    expect(page.get_by_role("button", name=re.compile(r"Posso pedir resgate com 20 dias\?"))).to_be_visible()


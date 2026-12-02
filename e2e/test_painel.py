"""Cenários E2E do painel do humano (/painel): autenticação, fila, resposta e abas."""
import re

from playwright.sync_api import Page, expect

from conftest import PAINEL_TOKEN_TESTE


def test_painel_autenticacao_fila_e_abas(
    page: Page,
    server_url: str,
    permitir_erro_console: list[re.Pattern[str]],
) -> None:
    """Cenário 6: token errado mostra erro; token certo mostra a fila e carrega Incidentes, Uso e Feedback."""
    # O teste testa explicitamente um token inválido (HTTP 401), que o Chromium registra no console.
    permitir_erro_console.append(re.compile(r"status of 401"))

    # Garante ao menos um item pendente na fila antes de abrir o painel
    pergunta_pendente = "Existe isenção de imposto para investidor estrangeiro?"
    resp = page.request.post(
        f"{server_url}/api/perguntar",
        data={"pergunta": pergunta_pendente, "data_referencia": "2026-11-15"},
    )
    assert resp.status == 200
    dados_pergunta = resp.json()
    protocolo = dados_pergunta["protocolo"]
    assert protocolo and protocolo.startswith("L-")

    page.goto(f"{server_url}/painel")

    # 1. Token errado -> mensagem de erro
    page.get_by_label("Token de acesso").fill("token-errado-123")
    page.get_by_role("button", name="Entrar").click()
    expect(page.get_by_role("status")).to_contain_text("Token inválido")
    expect(page.get_by_role("tablist", name="Seções do painel")).to_be_hidden()

    # 2. Token certo -> mostra a fila (Pendentes)
    page.get_by_label("Token de acesso").fill(PAINEL_TOKEN_TESTE)
    page.get_by_role("button", name="Entrar").click()

    expect(page.get_by_role("tablist", name="Seções do painel")).to_be_visible()
    painel_pendentes = page.get_by_role("tabpanel", name=re.compile(r"^Pendentes"))
    expect(painel_pendentes).to_be_visible()

    cartao = painel_pendentes.get_by_role("article", name=f"Encaminhamento {protocolo}")
    expect(cartao).to_be_visible()
    expect(cartao).to_contain_text(pergunta_pendente)

    # 3. Responder um item pela UI muda o status para Respondidos
    nota_teste = "Essa regra não está no regulamento fictício; encaminhado ao especialista."
    expect(page.locator("#n-pendentes")).to_have_class(re.compile(r"\bativa\b"))
    cartao.get_by_label("Nota").fill(nota_teste)
    expect(cartao).to_contain_text(f"{len(nota_teste)}/1000")
    cartao.get_by_role("button", name="Marcar como respondido").click()
    expect(page.get_by_role("status")).to_contain_text(f"Protocolo {protocolo} marcado como respondido.")
    expect(page.locator("#n-pendentes")).not_to_have_class(re.compile(r"\bativa\b"))

    page.get_by_role("tab", name=re.compile(r"^Respondidos")).click()
    painel_respondidos = page.get_by_role("tabpanel", name=re.compile(r"^Respondidos"))
    expect(painel_respondidos).to_be_visible()
    expect(painel_respondidos.get_by_role("article", name=f"Encaminhamento {protocolo}")).to_contain_text(nota_teste)

    # 4. Aba Últimas respostas (log) carrega e filtra por ação
    page.get_by_role("tab", name="Últimas respostas").click()
    painel_log = page.get_by_role("tabpanel", name="Últimas respostas")
    expect(painel_log).to_be_visible()
    expect(painel_log.get_by_role("table")).to_be_visible()
    filtros_log = painel_log.get_by_role("group", name="Filtrar respostas por ação")
    expect(filtros_log).to_be_visible()
    filtros_log.get_by_role("button", name=re.compile(r"^Fora das regras")).click()
    expect(painel_log).to_contain_text("Nenhuma resposta registrada nesta ação.")
    filtros_log.get_by_role("button", name=re.compile(r"^Encaminhado")).click()
    expect(painel_log.get_by_role("table")).to_contain_text(pergunta_pendente)

    # 5. Aba Feedback carrega
    page.get_by_role("tab", name=re.compile(r"^Feedback")).click()
    painel_feedback = page.get_by_role("tabpanel", name=re.compile(r"^Feedback"))
    expect(painel_feedback).to_be_visible()

    # 6. Aba Uso carrega
    page.get_by_role("tab", name="Uso").click()
    painel_uso = page.get_by_role("tabpanel", name="Uso")
    expect(painel_uso).to_be_visible()
    expect(painel_uso.get_by_role("heading", name="Métricas de uso")).to_be_visible()
    expect(painel_uso).to_contain_text("Total de perguntas")

    # 7. Aba Incidentes carrega
    page.get_by_role("tab", name=re.compile(r"^Incidentes")).click()
    painel_incidentes = page.get_by_role("tabpanel", name=re.compile(r"^Incidentes"))
    expect(painel_incidentes).to_be_visible()
    expect(painel_incidentes.get_by_role("heading", name="Triagem de incidentes")).to_be_visible()
    painel_incidentes.get_by_role("button", name="Gerar triagem").click()
    expect(painel_incidentes).to_contain_text(re.compile(r"evento analisado|eventos analisados"))

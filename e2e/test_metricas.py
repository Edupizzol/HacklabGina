"""Cenário E2E da página de métricas (/metricas)."""
import re

from playwright.sync_api import Page, expect


def test_pagina_metricas_mostra_n_sobre_N_e_holdout(page: Page, server_url: str) -> None:
    """Cenário 7: /metricas carrega, mostra n/N e exibe o holdout como 'Ainda não executado'."""
    page.goto(f"{server_url}/metricas")

    expect(page.get_by_role("heading", name="Como a Lina é avaliada")).to_be_visible()
    expect(page.get_by_role("heading", name="Avaliação no desenvolvimento")).to_be_visible()

    tabela_geral = page.get_by_role("table", name="Geral").first
    expect(tabela_geral).to_be_visible()
    expect(tabela_geral).to_contain_text(re.compile(r"\b\d+/\d+\b"))

    secao_holdout = page.get_by_role("region", name="Holdout (perguntas reservadas)")
    expect(secao_holdout).to_be_visible()
    expect(secao_holdout).to_contain_text("Ainda não executado")

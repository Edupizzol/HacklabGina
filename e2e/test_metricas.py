"""Cenário E2E da página de métricas (/metricas)."""
import re

from playwright.sync_api import Page, expect


def test_pagina_metricas_mostra_n_sobre_N_e_holdout(page: Page, server_url: str) -> None:
    """Cenário 7: /metricas carrega, mostra n/N e exibe o holdout (executado uma vez no congelamento, 02/12)."""
    page.goto(f"{server_url}/metricas")

    expect(page.get_by_role("heading", name="Como a Lina é avaliada")).to_be_visible()
    expect(page.get_by_role("heading", name="Avaliação no desenvolvimento")).to_be_visible()

    tabela_geral = page.get_by_role("table", name="Geral").first
    expect(tabela_geral).to_be_visible()
    expect(tabela_geral).to_contain_text(re.compile(r"\b\d+/\d+\b"))

    secao_holdout = page.get_by_role("region", name="Holdout (perguntas reservadas)")
    expect(secao_holdout).to_be_visible()
    expect(secao_holdout).not_to_contain_text("Ainda não executado")
    expect(secao_holdout).to_contain_text(re.compile(r"15/15"))
    expect(page.get_by_role("region", name="Segunda bateria de prompt injection")).to_contain_text(re.compile(r"\d+/19"))

    resumo = page.get_by_role("region", name="Resumo dos indicadores em acertos sobre o total")
    expect(resumo).to_be_visible()
    expect(resumo).to_contain_text(re.compile(r"\b\d+/\d+\b"))

    pipeline = page.get_by_role("region", name="Como o pipeline evita regra inventada")
    expect(pipeline).to_be_visible()
    expect(pipeline).to_contain_text("Verificador em código")

    nav = page.get_by_role("navigation", name="Ir para seção")
    expect(nav.get_by_role("link", name="Holdout")).to_be_visible()


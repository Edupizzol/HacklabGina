from pathlib import Path


FRONTEND = Path(__file__).resolve().parents[2] / "frontend"


def test_painel_tem_resumo_de_acesso_contador_de_nota_filtro_log_e_janela_eventos():
    html = (FRONTEND / "painel.html").read_text(encoding="utf-8")
    js = (FRONTEND / "painel.js").read_text(encoding="utf-8")
    css = (FRONTEND / "painel.css").read_text(encoding="utf-8")

    # Tela de acesso orienta avaliadores e aponta para a avaliação pública
    assert "O que a equipe acompanha neste painel:" in html
    assert 'href="/metricas">Como a Lina é avaliada</a>' in html
    assert 'href="/metricas">Como é avaliada</a>' in html

    # Contador 0/1000 na nota, filtro por ação no log e sincronização da janela de eventos
    assert "0/1000" in js and "${tam}/1000" in js
    assert "Filtrar respostas por ação" in js
    assert "filtrarEventosPorJanela" in js
    assert "seletorJanela.addEventListener('change', atualizarTabelaEventos)" in js

    # Destaque âmbar quando há itens pendentes
    assert ".contagem.ativa" in css

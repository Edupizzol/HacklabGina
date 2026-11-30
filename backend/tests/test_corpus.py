from datetime import date

import pytest

from app.corpus import Item, carregar_corpus, carregar_pasta, resolver_base

BASES = ["oficial", "conflito-com-prioridade", "conflito-sem-prioridade", "fonte-removida"]


@pytest.fixture(scope="module")
def oficial():
    return carregar_corpus("oficial")


def _item(corpus, data, familia, item_id):
    achados = [i for i in corpus.vigentes(data) if i.familia == familia and i.item_id == item_id]
    assert len(achados) <= 1, "mais de uma versão vigente do mesmo item"
    return achados[0] if achados else None


@pytest.mark.parametrize(
    "dia,arquivo,dias",
    [
        (date(2026, 9, 15), "regulamento-v1.md", "60 dias"),
        (date(2026, 9, 30), "regulamento-v1.md", "60 dias"),
        (date(2026, 10, 1), "regulamento-v2.md", "30 dias"),
        (date(2026, 10, 28), "regulamento-v2.md", "30 dias"),
        (date(2026, 12, 31), "regulamento-v2.md", "30 dias"),
        (date(2027, 1, 1), "regulamento-v3.md", "15 dias"),
        (date(2027, 2, 10), "regulamento-v3.md", "15 dias"),
    ],
)
def test_item_7_2_vigente_por_data(oficial, dia, arquivo, dias):
    item = _item(oficial, dia, "regulamento", "7.2")
    assert item.arquivo == arquivo
    assert dias in item.texto


def test_v3_nunca_aparece_antes_de_2027(oficial):
    for dia in (date(2026, 1, 1), date(2026, 9, 30), date(2026, 11, 30), date(2026, 12, 31)):
        assert all(i.arquivo != "regulamento-v3.md" for i in oficial.vigentes(dia))


def test_fim_efetivo_vem_da_proxima_versao(oficial):
    v2 = _item(oficial, date(2026, 10, 28), "regulamento", "7.2")
    assert (v2.inicio, v2.fim) == (date(2026, 10, 1), date(2026, 12, 31))
    v3 = _item(oficial, date(2027, 1, 1), "regulamento", "7.2")
    assert v3.fim is None


def test_faq_por_data(oficial):
    assert [i for i in oficial.vigentes(date(2026, 9, 30)) if i.familia == "faq"] == []
    assert {i.arquivo for i in oficial.vigentes(date(2026, 10, 28)) if i.familia == "faq"} == {"faq-v1.md"}
    assert {i.arquivo for i in oficial.vigentes(date(2027, 2, 10)) if i.familia == "faq"} == {"faq-v2.md"}


def test_versao_anterior(oficial):
    ant = oficial.versao_anterior("regulamento", "7.2", date(2026, 10, 28))
    assert (ant.arquivo, ant.versao) == ("regulamento-v1.md", "1.0")
    assert oficial.versao_anterior("regulamento", "7.2", date(2027, 2, 10)).arquivo == "regulamento-v2.md"
    assert oficial.versao_anterior("regulamento", "7.2", date(2026, 9, 15)) is None
    assert oficial.versao_anterior("regulamento", "9.1", date(2026, 10, 28)) is None  # v1 não tem o 9.1
    assert oficial.versao_anterior("taxas", "2.1", date(2026, 10, 28)) is None
    assert oficial.versao_anterior("faq", "4.1", date(2026, 9, 30)) is None  # nada vigente


def test_itens_tem_titulo_e_texto_sem_a_linha_do_titulo(oficial):
    item = _item(oficial, date(2026, 10, 28), "taxas", "2.1")
    assert isinstance(item, Item)
    assert item.titulo == "Taxa fixa"
    assert item.titulo_documento == "Tabela de taxas da Estrutura Horizonte — FICTÍCIO"
    assert item.texto.startswith("Há uma taxa fixa")
    assert "##" not in item.texto


def test_fonte_removida_nao_tem_taxas():
    corpus = carregar_corpus("fonte-removida")
    assert all(i.familia != "taxas" for i in corpus.itens)
    assert any(i.familia == "regulamento" for i in corpus.itens)


def test_conflito_sem_prioridade_tem_5_1_e_6_1():
    corpus = carregar_corpus("conflito-sem-prioridade")
    vig = {(i.arquivo, i.item_id) for i in corpus.vigentes(date(2026, 10, 28))}
    assert ("atendimento-v1.md", "5.1") in vig
    assert ("guia-assessor-v1.md", "6.1") in vig


@pytest.mark.parametrize("base", BASES)
def test_nunca_carrega_readme_nem_gabarito(base):
    corpus = carregar_corpus(base)
    assert corpus.itens
    assert all(i.arquivo.lower() != "readme.md" for i in corpus.itens)
    assert "gabarito" not in str(resolver_base(base))


def test_pasta_sem_documentos_da_erro_claro(tmp_path):
    (tmp_path / "README.md").write_text("# só README\n", encoding="utf-8")
    with pytest.raises(FileNotFoundError, match="Nenhum documento"):
        carregar_pasta(tmp_path)


def test_base_inexistente_e_nome_malicioso():
    with pytest.raises(FileNotFoundError):
        resolver_base("nao-existe")
    with pytest.raises(FileNotFoundError):
        resolver_base("../gabarito")


def test_cabecalho_invalido_levanta_valueerror_citando_o_arquivo(tmp_path):
    (tmp_path / "regulamento-v1.md").write_text(
        "# Doc — FICTÍCIO\n\nVersão: 1.0. Vigência quando der.\n\n## 1.1 A\ntexto\n", encoding="utf-8"
    )
    with pytest.raises(ValueError, match="regulamento-v1.md"):
        carregar_pasta(tmp_path)


def test_pasta_temporaria_com_fim_explicito_e_readme(tmp_path):
    (tmp_path / "README.md").write_text("# nada\n## 1.1 Não é corpus\nx\n", encoding="utf-8")
    (tmp_path / "doc-v1.md").write_text(
        "# Doc — FICTÍCIO\n\nVersão: 1.0. Vigência no cenário: 01/01/2026 a 31/03/2026.\n\n"
        "## 1.1 Um\n  texto um  \n\n## 1.2 Dois\ntexto dois\n",
        encoding="utf-8",
    )
    corpus = carregar_pasta(tmp_path)
    assert [(i.item_id, i.texto) for i in corpus.itens] == [("1.1", "texto um"), ("1.2", "texto dois")]
    assert corpus.itens[0].fim == date(2026, 3, 31)
    assert corpus.vigentes(date(2026, 4, 1)) == []


def test_titulo_do_documento_vem_da_primeira_linha(oficial):
    titulos = {i.arquivo: i.titulo_documento for i in oficial.itens}
    assert titulos["regulamento-v2.md"] == "Regulamento da Estrutura Horizonte — FICTÍCIO"
    assert titulos["kyc-v1.md"] == "Política de documentos de teste — FICTÍCIO"
    assert all("FICTÍCIO" in t for t in titulos.values())

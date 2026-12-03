"""Voz da Lina: escolha da voz, texto preparado para a fala e botão "Ouvir" com speechSynthesis simulado."""
import json
import re

from playwright.sync_api import Page, expect

FRANCISCA = "Microsoft Francisca Online (Natural) - Portuguese (Brazil)"
ANTONIO = "Microsoft Antonio Online (Natural) - Portuguese (Brazil)"
MARIA = "Microsoft Maria - Portuguese (Brazil)"
GOOGLE = "Google português do Brasil"

VOZES_EDGE = [
    {"name": ANTONIO, "lang": "pt-BR", "localService": False},
    {"name": MARIA, "lang": "pt-BR", "localService": True},
    {"name": FRANCISCA, "lang": "pt-BR", "localService": False},
    {"name": "Microsoft Aria Online (Natural) - English (United States)", "lang": "en-US", "localService": False},
]
VOZES_CHROME = [
    {"name": "Google US English", "lang": "en-US", "localService": False},
    {"name": GOOGLE, "lang": "pt-BR", "localService": False},
]
VOZES_LINUX = [
    {"name": "eSpeak Portuguese (Portugal)", "lang": "pt-PT", "localService": True},
    {"name": "espeak-ng Portuguese (Brazil)", "lang": "pt_BR", "localService": True},
    {"name": "eSpeak English", "lang": "en", "localService": True},
]
VOZES_SEM_PT = [{"name": "Google US English", "lang": "en-US", "localService": False}]

# Mock do speechSynthesis: registra as falas e só termina quando o teste manda.
MOCK_SINTESE = """
(() => {
  const config = %s;
  const registro = { faladas: [], pendentes: [], cancelamentos: 0 };
  window.__vozTeste = registro;
  let vozes = config.atrasar ? [] : config.vozes;
  const ouvintes = [];
  const sintese = {
    speaking: false,
    getVoices: () => vozes.map((v) => Object.assign({ voiceURI: v.name, default: false }, v)),
    speak(u) {
      registro.faladas.push({
        texto: u.text, voz: u.voice ? u.voice.name : null,
        lang: u.lang, rate: u.rate, pitch: u.pitch, volume: u.volume,
      });
      registro.pendentes.push(u);
    },
    cancel() { registro.cancelamentos += 1; registro.pendentes = []; },
    pause() {},
    resume() {},
    addEventListener(tipo, fn) { if (tipo === 'voiceschanged') ouvintes.push(fn); },
  };
  registro.liberarVozes = () => { vozes = config.vozes; ouvintes.forEach((fn) => fn(new Event('voiceschanged'))); };
  registro.terminar = () => {
    const pendentes = registro.pendentes; registro.pendentes = [];
    pendentes.forEach((u) => { if (u.onend) u.onend(); });
  };
  Object.defineProperty(window, 'speechSynthesis', { value: sintese, configurable: true });
  window.SpeechSynthesisUtterance = function SpeechSynthesisUtterance(texto) {
    this.text = texto; this.lang = ''; this.voice = null; this.rate = 1; this.pitch = 1; this.volume = 1;
  };
})();
"""


def _simular_vozes(page: Page, vozes: list[dict], atrasar: bool = False) -> None:
    page.add_init_script(MOCK_SINTESE % json.dumps({"vozes": vozes, "atrasar": atrasar}))


def _perguntar_resgate(page: Page) -> None:
    page.get_by_role("textbox", name="Data de referência").fill("2026-11-15")
    page.get_by_role("textbox", name="Sua pergunta").fill("Posso pedir resgate com 20 dias?")
    page.get_by_role("button", name="Perguntar").click()
    expect(page.get_by_role("article", name="Resposta da Lina: Resposta com fonte")).to_be_visible()


def _escolher(page: Page, vozes: list[dict], preferida: str = "") -> str | None:
    return page.evaluate(
        "([vozes, preferida]) => { const v = window.LinaVoz.escolherVoz(vozes, preferida); return v ? v.name : null; }",
        [vozes, preferida],
    )


def test_escolher_voz_por_navegador(page: Page, server_url: str) -> None:
    page.goto(server_url)
    # Edge: Francisca (neural) vence; Antonio é masculino e vai para o fim mesmo sendo "Natural".
    assert _escolher(page, VOZES_EDGE) == FRANCISCA
    # Chrome: a voz Google pt-BR.
    assert _escolher(page, VOZES_CHROME) == GOOGLE
    # Linux só com eSpeak: aceita "pt_BR" e prefere pt-BR a pt-PT; é baixa qualidade.
    assert _escolher(page, VOZES_LINUX) == "espeak-ng Portuguese (Brazil)"
    assert page.evaluate("(v) => window.LinaVoz.soVozesBaixaQualidade(v)", VOZES_LINUX) is True
    assert page.evaluate("(v) => window.LinaVoz.soVozesBaixaQualidade(v)", VOZES_EDGE) is False
    # Preferida salva vence; preferida que não existe é ignorada.
    assert _escolher(page, VOZES_EDGE, MARIA) == MARIA
    assert _escolher(page, VOZES_EDGE, "Voz que não existe") == FRANCISCA
    # Sem nenhuma voz pt: não há voz.
    assert _escolher(page, VOZES_SEM_PT) is None
    assert _escolher(page, []) is None
    # "pt-br" minúsculo, masculino rebaixado, voz online antes de local desconhecida.
    assert _escolher(page, [
        {"name": "Daniel", "lang": "pt-BR", "localService": True},
        {"name": "Luciana", "lang": "pt-br", "localService": True},
    ]) == "Luciana"
    assert _escolher(page, [
        {"name": "Voz local", "lang": "pt-BR", "localService": True},
        {"name": "Voz online", "lang": "pt-BR", "localService": False},
        {"name": "Ricardo", "lang": "pt-BR", "localService": False},
    ]) == "Voz online"
    # Sem pt-BR: cai para outra variante de pt.
    assert _escolher(page, [
        {"name": "Joana", "lang": "pt-PT", "localService": True},
        {"name": "Google US English", "lang": "en-US", "localService": False},
    ]) == "Joana"


def test_texto_para_fala_normaliza_e_cita_fonte(page: Page, server_url: str) -> None:
    page.goto(server_url)
    texto = page.evaluate(
        """() => window.LinaVoz.textoParaFala({
          acao: 'responder',
          resposta: 'A taxa é de US$ 10 por operação · ou R$ 5,50 — e sobe 15% em 03/12/2026 (v2.0).',
          citacoes: [
            { doc: 'regulamento-v2.md', documento: 'Regulamento da Estrutura Horizonte — FICTÍCIO', versao: '2.0', item: '7.2' },
            { doc: 'faq-v1.md', documento: 'Perguntas frequentes da Estrutura Horizonte — FICTÍCIO', versao: '1.0', item: '3' },
          ],
        })"""
    )
    assert "10 dólares" in texto
    assert "5 reais e 50 centavos" in texto
    assert "15 por cento" in texto
    assert "3 de dezembro de 2026" in texto
    assert "versão 2" in texto and "v2.0" not in texto
    for simbolo in ("·", "—", "US$", "R$", "%", "/"):
        assert simbolo not in texto, simbolo
    # Só a fonte principal, em frase curta, sem o trecho.
    assert texto.endswith("Fonte: Regulamento, item 7 ponto 2.")
    assert "Perguntas frequentes" not in texto

    normalizado = page.evaluate(
        "() => window.LinaVoz.normalizarParaFala('- US$ 1.000\\n* item 7.2.1 → 1º de 01/10/2026 & v3.1 · FICTÍCIO')"
    )
    assert normalizado == "1000 dólares. item 7 ponto 2 ponto 1 para 1º de primeiro de outubro de 2026 e versão 3 ponto 1, fictício"

    # Encaminhamento não lê "Fonte" (não há regra citada como resposta).
    abstencao = page.evaluate(
        """() => window.LinaVoz.textoParaFala({
          acao: 'abster_e_encaminhar', resposta: 'Não encontrei essa regra. Encaminhei para a equipe',
          citacoes: [{ doc: 'faq-v1.md', versao: '1.0', item: '2' }],
        })"""
    )
    assert abstencao == "Não encontrei essa regra. Encaminhei para a equipe."


def test_dividir_em_frases_respeita_limite(page: Page, server_url: str) -> None:
    page.goto(server_url)
    curtas = page.evaluate("() => window.LinaVoz.dividirEmFrases('Primeira frase. Segunda? Terceira!')")
    assert curtas == ["Primeira frase.", "Segunda?", "Terceira!"]

    longa = ", ".join(f"parte {i} de uma frase comprida sobre resgate" for i in range(1, 15)) + "."
    frases = page.evaluate("(t) => window.LinaVoz.dividirEmFrases(t)", longa)
    assert len(frases) > 1
    assert all(len(f) <= 200 for f in frases)
    assert " ".join(frases) == longa

    sem_virgula = " ".join(["palavra"] * 80) + "."
    frases = page.evaluate("(t) => window.LinaVoz.dividirEmFrases(t)", sem_virgula)
    assert all(len(f) <= 200 for f in frases) and len(frases) >= 3


def test_ouvir_usa_voz_escolhida_e_parar_cancela(page: Page, server_url: str) -> None:
    _simular_vozes(page, VOZES_EDGE)
    page.goto(server_url)

    seletor = page.get_by_role("combobox", name="Voz da Lina")
    expect(seletor).to_be_visible()
    expect(seletor).to_have_value(FRANCISCA)
    # Só vozes pt-BR no seletor, a melhor primeiro.
    opcoes = seletor.locator("option").all_text_contents()
    assert opcoes[0].startswith("Francisca") and len(opcoes) == 3

    _perguntar_resgate(page)
    resposta = page.get_by_role("article", name="Resposta da Lina: Resposta com fonte")
    texto_exibido = resposta.locator("p.texto").all_inner_texts()

    ouvir = resposta.get_by_role("button", name="Ouvir")
    ouvir.click()
    parar = resposta.get_by_role("button", name="Parar leitura")
    expect(parar).to_have_attribute("aria-pressed", "true")

    faladas = page.evaluate("() => window.__vozTeste.faladas")
    assert faladas, "nenhuma fala enviada ao speechSynthesis"
    for fala in faladas:
        assert fala["voz"] == FRANCISCA
        assert fala["lang"] == "pt-BR"
        assert fala["rate"] == 1 and fala["pitch"] == 1.05 and fala["volume"] == 1
        assert len(fala["texto"]) <= 200
    assert faladas[-1]["texto"] == "Fonte: Regulamento, item 7 ponto 2."
    assert "30 dias corridos" in " ".join(f["texto"] for f in faladas)
    # O texto exibido não muda.
    assert resposta.locator("p.texto").all_inner_texts() == texto_exibido
    assert any("30 dias corridos" in t for t in texto_exibido)

    # "Parar" cancela a fila inteira.
    cancelamentos = page.evaluate("() => window.__vozTeste.cancelamentos")
    parar.click()
    expect(resposta.get_by_role("button", name="Ouvir")).to_have_attribute("aria-pressed", "false")
    assert page.evaluate("() => window.__vozTeste.cancelamentos") > cancelamentos
    assert page.evaluate("() => window.__vozTeste.pendentes.length") == 0

    # Escolher outra voz salva a preferência e a próxima leitura usa essa voz.
    seletor.select_option(MARIA)
    assert page.evaluate("() => localStorage.getItem('lina_voz_preferida')") == MARIA
    page.evaluate("() => { window.__vozTeste.faladas = []; }")
    resposta.get_by_role("button", name="Ouvir").click()
    assert {f["voz"] for f in page.evaluate("() => window.__vozTeste.faladas")} == {MARIA}
    # Ao terminar a última frase, o botão volta a "Ouvir".
    page.evaluate("() => window.__vozTeste.terminar()")
    expect(resposta.get_by_role("button", name="Ouvir")).to_have_attribute("aria-pressed", "false")


def test_vozes_assincronas_nao_travam_o_clique(page: Page, server_url: str) -> None:
    _simular_vozes(page, VOZES_EDGE, atrasar=True)
    page.goto(server_url)
    expect(page.locator("#voz-escolha")).to_be_hidden()
    _perguntar_resgate(page)
    resposta = page.get_by_role("article", name="Resposta da Lina: Resposta com fonte")
    resposta.get_by_role("button", name="Ouvir").click()
    expect(resposta.get_by_role("button", name="Parar leitura")).to_be_visible()
    assert page.evaluate("() => window.__vozTeste.faladas.length") == 0

    page.evaluate("() => window.__vozTeste.liberarVozes()")
    expect(page.get_by_role("combobox", name="Voz da Lina")).to_be_visible()
    page.wait_for_function("() => window.__vozTeste.faladas.length > 0")
    assert {f["voz"] for f in page.evaluate("() => window.__vozTeste.faladas")} == {FRANCISCA}


def test_so_espeak_mostra_dica_uma_vez(page: Page, server_url: str) -> None:
    _simular_vozes(page, VOZES_LINUX)
    page.goto(server_url)
    # Linux: duas vozes pt (pt-BR e pt-PT), mas só uma pt-BR -> sem seletor.
    expect(page.locator("#voz-escolha")).to_be_hidden()
    _perguntar_resgate(page)
    resposta = page.get_by_role("article", name="Resposta da Lina: Resposta com fonte")
    aviso = page.locator("#voz-aviso")

    resposta.get_by_role("button", name="Ouvir").click()
    expect(aviso).to_have_text("Para uma voz mais natural, use o Edge ou o Chrome.")
    assert {f["voz"] for f in page.evaluate("() => window.__vozTeste.faladas")} == {"espeak-ng Portuguese (Brazil)"}

    # Segunda leitura: a dica não se repete.
    resposta.get_by_role("button", name="Parar leitura").click()
    page.evaluate("() => { document.getElementById('voz-aviso').textContent = ''; }")
    resposta.get_by_role("button", name="Ouvir").click()
    expect(resposta.get_by_role("button", name="Parar leitura")).to_be_visible()
    expect(aviso).to_have_text("")


def test_sem_voz_em_portugues_nao_fala_e_avisa(page: Page, server_url: str) -> None:
    _simular_vozes(page, VOZES_SEM_PT)
    page.goto(server_url)
    _perguntar_resgate(page)
    resposta = page.get_by_role("article", name="Resposta da Lina: Resposta com fonte")
    resposta.get_by_role("button", name="Ouvir").click()
    expect(page.locator("#voz-aviso")).to_have_text(re.compile(r"não tem voz em português.*Edge ou o Chrome"))
    expect(resposta.get_by_role("button", name="Ouvir")).to_have_attribute("aria-pressed", "false")
    assert page.evaluate("() => window.__vozTeste.faladas.length") == 0

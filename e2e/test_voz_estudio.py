"""Voz de estúdio: o "Ouvir" toca o áudio pré-gerado quando o texto falado está no manifesto; senão, voz do navegador."""
import hashlib
import json

from playwright.sync_api import Page, expect

from test_voz import VOZES_EDGE, _perguntar_resgate, _simular_vozes

# Mock do Audio: registra src, play e pause; o teste dispara o fim ou o erro.
MOCK_AUDIO = """
(() => {
  const registro = { criados: [] };
  window.__audioTeste = registro;
  window.Audio = function Audio(src) {
    const a = { src, tocou: false, pausou: false, onended: null, onerror: null,
      play() { a.tocou = true; return Promise.resolve(); },
      pause() { a.pausou = true; },
      removeAttribute() {} };
    registro.criados.push(a);
    return a;
  };
  registro.terminar = () => { const a = registro.criados[registro.criados.length - 1]; if (a && a.onended) a.onended(); };
  registro.falhar = () => { const a = registro.criados[registro.criados.length - 1]; if (a && a.onerror) a.onerror(); };
})();
"""


def _texto_falado(page: Page, server_url: str) -> str:
    """O texto que o "Ouvir" mandaria falar para a resposta do resgate (a mesma função do frontend)."""
    page.goto(server_url)
    with page.expect_response("**/api/perguntar") as info:
        _perguntar_resgate(page)
    dados = info.value.json()
    return page.evaluate("(d) => window.LinaVoz.textoParaFala(d)", dados)


def _servir_manifesto(page: Page, manifesto: dict) -> None:
    page.route("**/voz/manifest.json", lambda rota: rota.fulfill(
        status=200, content_type="application/json", body=json.dumps(manifesto)))


def test_ouvir_toca_audio_de_estudio_e_parar_pausa(page: Page, server_url: str) -> None:
    _simular_vozes(page, VOZES_EDGE)
    page.add_init_script(MOCK_AUDIO)
    texto = _texto_falado(page, server_url)
    sha = hashlib.sha256(texto.encode("utf-8")).hexdigest()
    _servir_manifesto(page, {sha: {"arquivo": f"{sha}.mp3", "pergunta": "Posso pedir resgate com 20 dias?"}})

    page.goto(server_url)  # recarrega com o manifesto; o cache da API repete o mesmo texto
    _perguntar_resgate(page)
    resposta = page.get_by_role("article", name="Resposta da Lina: Resposta com fonte")
    resposta.get_by_role("button", name="Ouvir").click()

    parar = resposta.get_by_role("button", name="Parar leitura")
    expect(parar).to_have_attribute("aria-pressed", "true")
    expect(parar).to_have_attribute("title", "Voz sintética da Lina, gravada em estúdio")
    page.wait_for_function("() => window.__audioTeste.criados.length === 1")
    audio = page.evaluate("() => window.__audioTeste.criados[0]")
    assert audio["src"] == f"/voz/{sha}.mp3" and audio["tocou"]
    assert page.evaluate("() => window.__vozTeste.faladas.length") == 0  # não usou a voz do navegador

    parar.click()
    expect(resposta.get_by_role("button", name="Ouvir")).to_have_attribute("aria-pressed", "false")
    assert page.evaluate("() => window.__audioTeste.criados[0].pausou")

    # Ao terminar o áudio, o botão volta a "Ouvir".
    resposta.get_by_role("button", name="Ouvir").click()
    page.wait_for_function("() => window.__audioTeste.criados.length === 2")
    page.evaluate("() => window.__audioTeste.terminar()")
    expect(resposta.get_by_role("button", name="Ouvir")).to_have_attribute("aria-pressed", "false")


def test_texto_fora_do_manifesto_usa_a_voz_do_navegador(page: Page, server_url: str) -> None:
    _simular_vozes(page, VOZES_EDGE)
    page.add_init_script(MOCK_AUDIO)
    outro = "a" * 64
    _servir_manifesto(page, {outro: {"arquivo": f"{outro}.mp3"}})
    page.goto(server_url)
    _perguntar_resgate(page)
    resposta = page.get_by_role("article", name="Resposta da Lina: Resposta com fonte")
    resposta.get_by_role("button", name="Ouvir").click()
    page.wait_for_function("() => window.__vozTeste.faladas.length > 0")
    assert page.evaluate("() => window.__audioTeste.criados.length") == 0
    assert resposta.get_by_role("button", name="Parar leitura").get_attribute("title") is None


def test_falha_do_arquivo_cai_na_voz_do_navegador(page: Page, server_url: str) -> None:
    _simular_vozes(page, VOZES_EDGE)
    page.add_init_script(MOCK_AUDIO)
    texto = _texto_falado(page, server_url)
    sha = hashlib.sha256(texto.encode("utf-8")).hexdigest()
    _servir_manifesto(page, {sha: {"arquivo": f"{sha}.mp3"}})
    page.goto(server_url)
    _perguntar_resgate(page)
    resposta = page.get_by_role("article", name="Resposta da Lina: Resposta com fonte")
    resposta.get_by_role("button", name="Ouvir").click()
    page.wait_for_function("() => window.__audioTeste.criados.length === 1")
    page.evaluate("() => window.__audioTeste.falhar()")
    page.wait_for_function("() => window.__vozTeste.faladas.length > 0")
    assert page.evaluate("() => window.__vozTeste.faladas.slice(-1)[0].texto") == "Fonte: Regulamento, item 7 ponto 2."


def test_manifesto_com_arquivo_suspeito_e_ignorado(page: Page, server_url: str) -> None:
    _simular_vozes(page, VOZES_EDGE)
    page.add_init_script(MOCK_AUDIO)
    texto = _texto_falado(page, server_url)
    sha = hashlib.sha256(texto.encode("utf-8")).hexdigest()
    _servir_manifesto(page, {sha: {"arquivo": "../../api/painel/log"}})
    page.goto(server_url)
    _perguntar_resgate(page)
    resposta = page.get_by_role("article", name="Resposta da Lina: Resposta com fonte")
    resposta.get_by_role("button", name="Ouvir").click()
    page.wait_for_function("() => window.__vozTeste.faladas.length > 0")
    assert page.evaluate("() => window.__audioTeste.criados.length") == 0

"""Fixtures da suíte E2E (Playwright + uvicorn local com provedor fake)."""
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Generator
from pathlib import Path

import pytest
import uvicorn
from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright

RAIZ = Path(__file__).resolve().parents[1]
BACKEND_DIR = RAIZ / "backend"

PAINEL_TOKEN_TESTE = "token-e2e-lina-teste"

# Exceções conhecidas e justificadas de console (casadas contra "<texto> [<url>]"):
# - /favicon.ico: `painel.html` e `metricas.html` não declaram `<link rel="icon">` (só `index.html` declara),
#   então o Chromium faz GET /favicon.ico e registra 404.
# Testes que provocam 401/429/503 explicitamente autorizam o status esperado via `permitir_erro_console`.
EXCECOES_CONSOLE_CONHECIDAS: tuple[re.Pattern[str], ...] = (
    re.compile(r"status of 404.*\[.*/favicon\.ico\]"),
)


def _porta_livre() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _aguardar_saude(url_base: str, timeout_s: float = 15.0) -> None:
    fim = time.monotonic() + timeout_s
    ultimo_erro: Exception | None = None
    while time.monotonic() < fim:
        try:
            with urllib.request.urlopen(f"{url_base}/health", timeout=1.0) as resp:
                if resp.status == 200:
                    return
        except Exception as exc:  # noqa: BLE001
            ultimo_erro = exc
        time.sleep(0.1)
    raise RuntimeError(f"Servidor E2E não respondeu em {url_base}/health: {ultimo_erro}")


class FakeProviderE2E:
    """Provedor fake determinístico para os cenários E2E (sem rede nem segredo).

    Inspeciona `<pergunta>` e `<trechos>` na mensagem montada pelo pipeline:
    - pergunta de resgate -> responde citando item 7.2 da versão vigente recuperada
      (o `mudanca` em 15/11/2026 é calculado automaticamente pelo pipeline);
    - demais perguntas -> abstenção (`abster_e_encaminhar`), gerando protocolo e fila.
    """

    def __init__(self) -> None:
        self.ultimo_modelo: str | None = None

    def generate_json(self, system: str, user: str) -> str:
        self.ultimo_modelo = "fake:e2e"
        pergunta_m = re.search(r"<pergunta>(.*?)</pergunta>", user, re.DOTALL)
        pergunta = (pergunta_m.group(1) if pergunta_m else "").lower()

        if "resgate" in pergunta:
            trecho_m = re.search(
                r'<trecho\s+doc="(regulamento-v\d+\.md)"\s+versao="([^"]+)"\s+item="7\.2"',
                user,
            )
            if trecho_m:
                doc, versao = trecho_m.group(1), trecho_m.group(2)
                if versao.startswith("1"):
                    texto = (
                        "Pelo regulamento vigente nessa data, o pedido de resgate pode ser apresentado "
                        "a partir de 60 dias corridos após a aquisição."
                    )
                elif versao.startswith("3"):
                    texto = (
                        "Pelo regulamento vigente nessa data, o pedido de resgate pode ser apresentado "
                        "a partir de 15 dias corridos após a aquisição."
                    )
                else:
                    texto = (
                        "Pelo regulamento vigente, o pedido de resgate pode ser apresentado a partir "
                        "de 30 dias corridos após a aquisição. Com 20 dias ainda não é possível solicitar."
                    )
                return json.dumps(
                    {
                        "acao": "responder",
                        "resposta": texto,
                        "citacoes": [{"doc": doc, "versao": versao, "item": "7.2"}],
                    },
                    ensure_ascii=False,
                )

        return json.dumps(
            {
                "acao": "abster_e_encaminhar",
                "resposta": (
                    "Não encontrei essa regra nos documentos oficiais, então vou encaminhar "
                    "sua dúvida para uma pessoa da equipe."
                ),
                "citacoes": [],
            },
            ensure_ascii=False,
        )


def _env_isolado(extras: dict[str, str] | None = None) -> dict[str, str]:
    """Monta ambiente sem chaves reais de LLM nem Redis (impede `load_dotenv` de vazar `.env`)."""
    env = os.environ.copy()
    env.update(
        {
            "LLM_PROVIDER": "fake",
            "LLM_MODEL": "",
            "LLM_FALLBACK_PROVIDER": "",
            "LLM_FALLBACK_MODEL": "",
            "GEMINI_API_KEY": "",
            "GROQ_API_KEY": "",
            "KV_REST_API_URL": "",
            "KV_REST_API_TOKEN": "",
            "UPSTASH_REDIS_REST_URL": "",
            "UPSTASH_REDIS_REST_TOKEN": "",
            "VERCEL_ENV": "",
            "DATA_REFERENCIA_PADRAO": "",
            "RATE_LIMIT_PER_MINUTE": "0",
            "RATE_LIMIT_GLOBAL": "0",
            "PAINEL_TOKEN": PAINEL_TOKEN_TESTE,
        }
    )
    if extras:
        env.update(extras)
    return env


@pytest.fixture(scope="session")
def server_url() -> Generator[str, None, None]:
    """Sobe o FastAPI real em thread (porta livre), com FakeProviderE2E e armazenamento em memória."""
    chaves_limpas = {
        "LLM_PROVIDER": "fake",
        "LLM_MODEL": "",
        "LLM_FALLBACK_PROVIDER": "",
        "LLM_FALLBACK_MODEL": "",
        "GEMINI_API_KEY": "",
        "GROQ_API_KEY": "",
        "KV_REST_API_URL": "",
        "KV_REST_API_TOKEN": "",
        "UPSTASH_REDIS_REST_URL": "",
        "UPSTASH_REDIS_REST_TOKEN": "",
        "VERCEL_ENV": "",
        "DATA_REFERENCIA_PADRAO": "",
        "RATE_LIMIT_PER_MINUTE": "0",
        "RATE_LIMIT_GLOBAL": "0",
        "PAINEL_TOKEN": PAINEL_TOKEN_TESTE,
    }
    originais = {k: os.environ.get(k) for k in chaves_limpas}
    os.environ.update(chaves_limpas)

    import app.armazenamento as armazenamento
    import app.config as config
    import app.main as main
    from app.armazenamento import Memoria
    from app.ratelimit import LimitadorJanela

    config.get_settings.cache_clear()
    armazenamento._instancia = Memoria()
    main.limitador = LimitadorJanela(0)
    main.monitor_seguranca = None

    create_provider_original = main.create_provider
    main.create_provider = lambda _settings: FakeProviderE2E()

    porta = _porta_livre()
    url_base = f"http://127.0.0.1:{porta}"
    servidor = uvicorn.Server(
        uvicorn.Config(main.app, host="127.0.0.1", port=porta, log_level="warning")
    )
    servidor.install_signal_handlers = lambda: None  # type: ignore[method-assign]
    thread = threading.Thread(target=servidor.run, daemon=True)
    thread.start()
    try:
        _aguardar_saude(url_base)
        yield url_base
    finally:
        servidor.should_exit = True
        thread.join(timeout=5.0)
        main.create_provider = create_provider_original
        config.get_settings.cache_clear()
        for k, valor in originais.items():
            if valor is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = valor


@pytest.fixture
def subprocess_server():
    """Fábrica para subir um servidor uvicorn isolado em subprocesso com variáveis de ambiente próprias."""
    processos: list[subprocess.Popen[str]] = []

    def _iniciar(extras_env: dict[str, str]) -> str:
        porta = _porta_livre()
        url_base = f"http://127.0.0.1:{porta}"
        env = _env_isolado(extras_env)
        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(porta),
                "--log-level",
                "warning",
            ],
            cwd=str(BACKEND_DIR),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        processos.append(proc)
        try:
            _aguardar_saude(url_base)
        except Exception:
            proc.terminate()
            stdout, stderr = proc.communicate(timeout=5)
            raise RuntimeError(f"Falha ao subir uvicorn isolado.\nstdout: {stdout}\nstderr: {stderr}")
        return url_base

    yield _iniciar

    for proc in processos:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


@pytest.fixture(scope="session")
def browser() -> Generator[Browser, None, None]:
    """Instância única do Chromium para a sessão E2E."""
    with sync_playwright() as pw:
        launch_kwargs: dict[str, object] = {"headless": True}
        exe = os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH", "").strip()
        if exe:
            launch_kwargs["executable_path"] = exe
        navegador = pw.chromium.launch(**launch_kwargs)
        try:
            yield navegador
        finally:
            navegador.close()


@pytest.fixture
def permitir_erro_console() -> list[re.Pattern[str]]:
    """Lista por teste de padrões de erro de console esperados (ex.: 401, 429, 503)."""
    return []


@pytest.fixture
def context(browser: Browser) -> Generator[BrowserContext, None, None]:
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    try:
        yield ctx
    finally:
        ctx.close()


@pytest.fixture
def page(
    context: BrowserContext,
    permitir_erro_console: list[re.Pattern[str]],
) -> Generator[Page, None, None]:
    """Página Playwright com verificação automática de erros de console e exceções JS."""
    erros_console: list[str] = []
    erros_pagina: list[str] = []

    pagina = context.new_page()
    pagina.set_default_timeout(10000)

    pagina.on(
        "console",
        lambda msg: erros_console.append(f"{msg.text} [{msg.location.get('url', '')}]")
        if msg.type == "error"
        else None,
    )
    pagina.on("pageerror", lambda exc: erros_pagina.append(str(exc)))

    yield pagina

    assert not erros_pagina, f"Exceções JavaScript não tratadas: {erros_pagina}"

    permitidos = (*EXCECOES_CONSOLE_CONHECIDAS, *permitir_erro_console)
    inesperados = [
        texto for texto in erros_console if not any(padrao.search(texto) for padrao in permitidos)
    ]
    assert not inesperados, f"Erros inesperados no console do navegador: {inesperados}"

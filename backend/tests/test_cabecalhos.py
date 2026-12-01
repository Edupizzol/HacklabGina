from fastapi.testclient import TestClient

from app.main import app


CABECALHOS = {
    "content-security-policy": (
        "default-src 'self'; script-src 'self'; style-src 'self'; "
        "img-src 'self' data:; connect-src 'self'; media-src 'self'; "
        "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    ),
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "permissions-policy": "microphone=(self), camera=(), geolocation=()",
    "strict-transport-security": "max-age=31536000",
    "x-frame-options": "DENY",
}


def test_paginas_e_api_tem_headers_de_seguranca():
    cliente = TestClient(app)
    respostas = [
        cliente.get("/"),
        cliente.get("/painel"),
        cliente.get("/metricas"),
        cliente.post("/api/perguntar", json={}),
    ]

    for resposta in respostas:
        for nome, valor in CABECALHOS.items():
            assert resposta.headers[nome] == valor
        assert "cache-control" not in resposta.headers


def test_api_do_painel_nao_armazena_em_cache():
    resposta = TestClient(app).get("/api/painel/fila")

    assert resposta.status_code == 503
    assert resposta.headers["cache-control"] == "no-store"
    for nome, valor in CABECALHOS.items():
        assert resposta.headers[nome] == valor

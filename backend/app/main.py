import logging
import re
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.config import get_settings
from app.llm import create_provider
from app.painel import router as painel_router
from app.pipeline import responder
from app.ratelimit import MENSAGEM_LIMITE, LimitadorJanela, ip_do_cliente

MAX_PERGUNTA = 500
MENSAGEM_INDISPONIVEL = "A Lina está indisponível no momento. Tente de novo em instantes."

log = logging.getLogger(__name__)
FRONTEND = Path(__file__).resolve().parents[2] / "frontend"

app = FastAPI(title="Lina Responde")

# Limite por IP nas rotas /api/*; "/", o frontend e /health ficam de fora. Criado na primeira chamada
# (para ler RATE_LIMIT_PER_MINUTE da configuração); os testes colocam um limitador próprio aqui.
limitador: LimitadorJanela | None = None


def obter_limitador() -> LimitadorJanela:
    global limitador
    if limitador is None:
        limitador = LimitadorJanela(get_settings().rate_limit_per_minute)
    return limitador


@app.middleware("http")
async def limitar_requisicoes(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        ip = ip_do_cliente(request.headers.get("x-forwarded-for"), request.client.host if request.client else None)
        permitido, espera = obter_limitador().verificar(ip)
        if not permitido:
            return JSONResponse(status_code=429, content={"detail": MENSAGEM_LIMITE}, headers={"Retry-After": str(espera)})
    return await call_next(request)


class PerguntaIn(BaseModel):
    pergunta: str
    data_referencia: str | None = None


@app.exception_handler(RequestValidationError)
async def requisicao_invalida(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"detail": 'Requisição inválida: envie {"pergunta": "texto", "data_referencia": "AAAA-MM-DD"} (a data é opcional).'},
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/perguntar", response_model=None)
def perguntar(corpo: PerguntaIn) -> dict | JSONResponse:
    try:
        return _perguntar(corpo)
    except HTTPException:
        raise  # 422 de validação e 503 de configuração mantêm o formato {"detail": ...}
    except Exception:
        # Erro inesperado: o traceback vai para o log e a pessoa recebe uma mensagem clara, sem detalhes.
        log.exception("Erro inesperado em /api/perguntar")
        return JSONResponse(status_code=503, content={"erro": MENSAGEM_INDISPONIVEL})


def _perguntar(corpo: PerguntaIn) -> dict:
    pergunta = corpo.pergunta.strip()
    if not pergunta:
        raise HTTPException(422, "Escreva uma pergunta.")
    if len(pergunta) > MAX_PERGUNTA:
        raise HTTPException(422, f"A pergunta deve ter no máximo {MAX_PERGUNTA} caracteres.")
    data = None
    if corpo.data_referencia is not None:
        try:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", corpo.data_referencia):
                raise ValueError
            data = date.fromisoformat(corpo.data_referencia)
        except ValueError:
            raise HTTPException(422, "Data de referência inválida: use o formato AAAA-MM-DD.") from None
    try:
        provider = create_provider(get_settings())  # um por requisição: ultimo_modelo não é compartilhado
    except ValueError:
        raise HTTPException(503, "Assistente indisponível no momento.") from None
    return responder(pergunta, data, provider, base="oficial")  # a base é sempre a oficial


app.include_router(painel_router)  # /api/painel/*: protegido por PAINEL_TOKEN e também sujeito ao rate limit (/api/)


@app.get("/painel", include_in_schema=False)
def pagina_do_painel() -> FileResponse:
    return FileResponse(FRONTEND / "painel.html")


@app.get("/metricas", include_in_schema=False)
def pagina_de_metricas() -> FileResponse:
    return FileResponse(FRONTEND / "metricas.html")


# O frontend (HTML/CSS/JS puros, sem build) é servido em "/". Fica por último para não encobrir /api/* nem /health.
if FRONTEND.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")

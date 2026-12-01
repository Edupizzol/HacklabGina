import logging
import re
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel

from app.cabecalhos import CabecalhosSegurancaMiddleware
from app.config import get_settings
from app.feedback import router as feedback_router
from app.historico import router as historico_router
from app.llm import create_provider
from app.painel import router as painel_router
from app.pipeline import responder
from app.protocolo import router as protocolo_router
from app.uso import router as uso_router
from app.ratelimit import MENSAGEM_LIMITE, LimitadorJanela, criar_contadores_globais, ip_do_cliente
from app.seguranca import (
    MENSAGEM_BLOQUEIO,
    MENSAGEM_CARACTERE_CONTROLE,
    MonitorSeguranca,
    contem_caractere_de_controle,
    detectar_entrada_suspeita,
    detectar_varredura,
    montar_evento,
    registrar_evento,
)

MAX_PERGUNTA = 500
MENSAGEM_INDISPONIVEL = "A Lina está indisponível no momento. Tente de novo em instantes."

log = logging.getLogger(__name__)
FRONTEND = Path(__file__).resolve().parents[2] / "frontend"

app = FastAPI(title="Lina Responde")

# Limite por IP nas rotas /api/*; "/", o frontend e /health ficam de fora. Criado na primeira chamada
# (para ler RATE_LIMIT_PER_MINUTE da configuração); os testes colocam um limitador próprio aqui.
limitador: LimitadorJanela | None = None
monitor_seguranca: MonitorSeguranca | None = None


def obter_limitador() -> LimitadorJanela:
    global limitador
    if limitador is None:
        limitador = LimitadorJanela(get_settings().rate_limit_per_minute)
    return limitador


def obter_monitor_seguranca() -> MonitorSeguranca:
    global monitor_seguranca
    if monitor_seguranca is None:
        s = get_settings()
        monitor_seguranca = MonitorSeguranca(
            forca_bruta_max=s.seg_forca_bruta_max,
            limite_404=s.seg_404_max,
            janela_s=s.seg_janela_s,
            bloqueio_s=s.seg_bloqueio_s,
            contadores=criar_contadores_globais(s.redis_rest_url, s.redis_rest_token, s.rate_limit_global),
        )
    return monitor_seguranca


@app.middleware("http")
async def limitar_requisicoes(request: Request, call_next):
    async def evento(tipo: str, **campos) -> None:
        # registrar_evento faz HTTP síncrono ao Redis: roda numa thread para não travar o event loop
        await run_in_threadpool(registrar_evento, montar_evento(tipo, **campos))

    caminho = request.url.path
    raw_bytes = request.scope.get("raw_path")
    raw_path = raw_bytes.decode("latin-1") if isinstance(raw_bytes, (bytes, bytearray)) else None
    rota_evento = raw_path or caminho
    metodo = request.method
    ip = ip_do_cliente(request.headers.get(get_settings().ip_header), request.client.host if request.client else None)
    monitor = obter_monitor_seguranca()
    eh_api = caminho.startswith("/api/") or (raw_path or "").startswith("/api/")

    async def contar(metodo_monitor, *args):
        # com Redis (X8) os contadores fazem HTTP síncrono: numa thread, como os eventos; em memória, direto
        if monitor.global_ativo:
            return await run_in_threadpool(metodo_monitor, *args)
        return metodo_monitor(*args)

    motivo_varredura = detectar_varredura(caminho, raw_path)
    if eh_api and not motivo_varredura:
        lim = obter_limitador()
        bloqueado, espera_bloqueio, permitido, espera = await contar(monitor.verificar_api, ip, lim)  # 1 ida ao Redis
        if bloqueado:
            return JSONResponse(
                status_code=429, content={"detail": MENSAGEM_BLOQUEIO}, headers={"Retry-After": str(espera_bloqueio)}
            )
        if not permitido:
            if await contar(monitor.deve_registrar_rate_limit, ip, lim.janela):
                await evento(
                    "rate_limit",
                    ip=ip,
                    rota=caminho,
                    metodo=metodo,
                    status=429,
                    detalhe=f"Limite de {lim.limite} requisições por {int(lim.janela)}s excedido.",
                )
            return JSONResponse(status_code=429, content={"detail": MENSAGEM_LIMITE}, headers={"Retry-After": str(espera)})
    elif motivo_varredura:
        bloqueado, espera = await contar(monitor.esta_bloqueado, ip)
        if bloqueado and eh_api:
            return JSONResponse(status_code=429, content={"detail": MENSAGEM_BLOQUEIO}, headers={"Retry-After": str(espera)})
        if bloqueado:
            return JSONResponse(status_code=404, content={"detail": "Não encontrado."})
        await evento("varredura", ip=ip, rota=rota_evento, metodo=metodo, status=404, detalhe=motivo_varredura)
        bloqueou, espera, contagem = await contar(monitor.registrar_404, ip)
        if bloqueou:
            await evento(
                "rajada_404",
                ip=ip,
                rota=rota_evento,
                metodo=metodo,
                status=404,
                detalhe=f"{contagem} respostas 404 em {int(monitor.janela_s)}s.",
            )
            await evento(
                "bloqueio_ip",
                ip=ip,
                rota=rota_evento,
                metodo=metodo,
                status=429,
                detalhe=f"IP bloqueado por {int(monitor.bloqueio_s)}s após rajada de 404.",
            )
        return JSONResponse(status_code=404, content={"detail": "Não encontrado."})

    resposta = await call_next(request)

    if resposta.status_code == 401 and (caminho.startswith("/api/painel/") or caminho == "/api/painel"):
        bloqueou, espera, contagem = await contar(monitor.registrar_401, ip)
        if bloqueou:
            await evento(
                "forca_bruta",
                ip=ip,
                rota=caminho,
                metodo=metodo,
                status=401,
                detalhe=f"{contagem} falhas de autenticação no painel em {int(monitor.janela_s)}s.",
            )
            await evento(
                "bloqueio_ip",
                ip=ip,
                rota=caminho,
                metodo=metodo,
                status=429,
                detalhe=f"IP bloqueado por {int(monitor.bloqueio_s)}s após força bruta no painel.",
            )
            return JSONResponse(status_code=429, content={"detail": MENSAGEM_BLOQUEIO}, headers={"Retry-After": str(espera)})
    elif resposta.status_code == 404 and (caminho.startswith("/api/protocolo/") or caminho == "/api/protocolo"):
        bloqueou, espera, contagem = await contar(monitor.registrar_401, ip)
        if bloqueou:
            await evento(
                "forca_bruta",
                ip=ip,
                rota=caminho,
                metodo=metodo,
                status=404,
                detalhe=f"{contagem} falhas na consulta de protocolo em {int(monitor.janela_s)}s.",
            )
            await evento(
                "bloqueio_ip",
                ip=ip,
                rota=caminho,
                metodo=metodo,
                status=429,
                detalhe=f"IP bloqueado por {int(monitor.bloqueio_s)}s após força bruta na consulta de protocolo.",
            )
            return JSONResponse(status_code=429, content={"detail": MENSAGEM_BLOQUEIO}, headers={"Retry-After": str(espera)})
    elif resposta.status_code == 404 and eh_api:
        bloqueou, espera, contagem = await contar(monitor.registrar_404, ip)
        if bloqueou:
            await evento(
                "rajada_404",
                ip=ip,
                rota=rota_evento,
                metodo=metodo,
                status=404,
                detalhe=f"{contagem} respostas 404 em {int(monitor.janela_s)}s.",
            )
            await evento(
                "bloqueio_ip",
                ip=ip,
                rota=rota_evento,
                metodo=metodo,
                status=429,
                detalhe=f"IP bloqueado por {int(monitor.bloqueio_s)}s após rajada de 404.",
            )
            return JSONResponse(status_code=429, content={"detail": MENSAGEM_BLOQUEIO}, headers={"Retry-After": str(espera)})

    return resposta


class PerguntaIn(BaseModel):
    pergunta: str
    data_referencia: str | None = None


@app.exception_handler(RequestValidationError)
async def requisicao_invalida(request: Request, exc: RequestValidationError) -> JSONResponse:
    # A mensagem com o formato da pergunta só vale para /api/perguntar; as outras rotas (feedback etc.) ganham uma genérica.
    if request.url.path == "/api/perguntar":
        detalhe = 'Requisição inválida: envie {"pergunta": "texto", "data_referencia": "AAAA-MM-DD"} (a data é opcional).'
    else:
        detalhe = "Requisição inválida: confira os campos enviados."
    return JSONResponse(status_code=422, content={"detail": detalhe})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/perguntar", response_model=None)
def perguntar(request: Request, corpo: PerguntaIn) -> dict | JSONResponse:
    ip = ip_do_cliente(request.headers.get("x-forwarded-for"), request.client.host if request.client else None)
    try:
        return _perguntar(corpo, ip=ip)
    except HTTPException:
        raise  # 422 de validação e 503 de configuração mantêm o formato {"detail": ...}
    except Exception:
        # Erro inesperado: o traceback vai para o log e a pessoa recebe uma mensagem clara, sem detalhes.
        log.exception("Erro inesperado em /api/perguntar")
        return JSONResponse(status_code=503, content={"erro": MENSAGEM_INDISPONIVEL})


def _perguntar(corpo: PerguntaIn, ip: str = "desconhecido") -> dict:
    if contem_caractere_de_controle(corpo.pergunta):
        raise HTTPException(422, MENSAGEM_CARACTERE_CONTROLE)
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
    motivos = detectar_entrada_suspeita(pergunta)
    status_evento = 503
    try:
        try:
            provider = create_provider(get_settings())  # um por requisição: ultimo_modelo não é compartilhado
        except ValueError:
            raise HTTPException(503, "Assistente indisponível no momento.") from None
        resultado = responder(pergunta, data, provider, base="oficial")  # a base é sempre a oficial
        status_evento = 200
        return resultado
    finally:
        if motivos:
            registrar_evento(
                montar_evento(
                    "entrada_suspeita",
                    ip=ip,
                    rota="/api/perguntar",
                    metodo="POST",
                    status=status_evento,
                    detalhe="Assinatura suspeita na pergunta: " + ", ".join(motivos),
                    amostra=pergunta,
                )
            )


app.include_router(historico_router)  # /api/historico: linha do tempo das versões de um item (sujeito ao rate limit)
app.include_router(painel_router)  # /api/painel/*: protegido por PAINEL_TOKEN e também sujeito ao rate limit (/api/)
app.include_router(uso_router)  # /api/painel/uso: métricas de uso e lacunas da base (protegido por PAINEL_TOKEN)
app.include_router(protocolo_router)  # /api/protocolo/*: consulta com código de acesso, sujeito a rate limit e força bruta
app.include_router(feedback_router)  # /api/feedback: útil/não útil único por resposta, sujeito ao rate limit (/api/)


@app.get("/painel", include_in_schema=False)
def pagina_do_painel() -> FileResponse:
    return FileResponse(FRONTEND / "painel.html")


@app.get("/metricas", include_in_schema=False)
def pagina_de_metricas() -> FileResponse:
    return FileResponse(FRONTEND / "metricas.html")


# O frontend (HTML/CSS/JS puros, sem build) é servido em "/". Fica por último para não encobrir /api/* nem /health.
if FRONTEND.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")

app.add_middleware(CabecalhosSegurancaMiddleware)

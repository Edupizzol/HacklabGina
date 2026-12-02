"""Métricas de uso e lacunas da base para o painel do humano (X13, issue #58).

Transforma os registros recentes do log de respostas em indicadores operacionais
(distribuição por ação em n/N, latência p50/p95, modelos, bloqueios do verificador)
e agrupa perguntas abstidas por termos normalizados (sem LLM), mascarando dados
pessoais (CPF, e-mail e telefone) antes de devolver os exemplos.
"""
import logging
import math
import re
from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query

from app.armazenamento import obter_armazenamento
from app.busca import normalizar
from app.painel import exigir_token

log = logging.getLogger(__name__)

JANELA_PADRAO_H = 24
JANELA_MIN_H = 1
JANELA_MAX_H = 168
LIMITE_LOG_USO = 2000

MAX_LACUNAS = 10
MAX_EXEMPLOS_LACUNA = 3
MAX_TERMOS_LACUNA = 5

ACOES_CONHECIDAS = ("responder", "abster_e_encaminhar", "manter_fontes")

_RE_EMAIL = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b")
_RE_CPF_FORMATADO = re.compile(r"(?<!\d)\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)")
_RE_TELEFONE = re.compile(
    r"(?<!\d)(?:"
    r"(?:\+?55\s*)?(?:\(\d{2}\)|\b\d{2})\s*9?\d{4}[-\s]\d{4}"
    r"|(?:\+?55\s*)?\(\d{2}\)\s*9?\d{8}"
    r"|\+55\s*\d{2}\s*9?\d{8}"
    r"|\b9?\d{4}-\d{4}"
    r")(?!\d)"
)
_RE_CPF_DIGITOS = re.compile(r"(?<!\d)\d{11}(?!\d)")
# Qualquer outra sequência longa de dígitos (telefone fixo ou celular sem separador, documento): 8 ou mais.
_RE_DIGITOS_LONGOS = re.compile(r"(?<!\d)\d{8,}(?!\d)")
_RE_MASCARAS = re.compile(r"\[(?:CPF|e-mail|telefone)\]")

# Palavras muito genéricas de pergunta (já normalizadas por `busca.normalizar`) que não distinguem o tema da lacuna.
_TERMOS_GENERICOS = frozenset(
    {
        "qual", "quai", "como", "onde", "quand", "quant", "posso", "pode", "podem",
        "tem", "sobre", "fazer", "vou", "vai", "ou", "nao", "sim", "ser", "ter",
        "isso", "esse", "essa", "esta", "este", "aqui", "mai", "muito", "quero",
        "saber", "voce", "exist", "preci", "gosta", "queri", "regra", "funci",
    }
)

router = APIRouter(prefix="/api/painel", dependencies=[Depends(exigir_token)])


def mascarar_dados_pessoais(texto: str) -> str:
    """Mascara CPF, e-mail e telefone em texto livre antes de expor no painel."""
    mascarado = _RE_EMAIL.sub("[e-mail]", texto)
    mascarado = _RE_CPF_FORMATADO.sub("[CPF]", mascarado)
    mascarado = _RE_TELEFONE.sub("[telefone]", mascarado)
    mascarado = _RE_CPF_DIGITOS.sub("[CPF]", mascarado)
    mascarado = _RE_DIGITOS_LONGOS.sub("[telefone]", mascarado)
    return mascarado


def _normalizar_agora(agora: datetime | None) -> datetime:
    if agora is None:
        return datetime.now(timezone.utc)
    if agora.tzinfo is None:
        return agora.replace(tzinfo=timezone.utc)
    return agora.astimezone(timezone.utc)


def _parse_iso(valor: object) -> datetime | None:
    if not isinstance(valor, str) or not valor.strip():
        return None
    texto = valor.strip()
    if texto.endswith("Z"):
        texto = texto[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(texto)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _percentil(valores_ordenados: list[float], p: float) -> float | None:
    if not valores_ordenados:
        return None
    if len(valores_ordenados) == 1:
        return round(valores_ordenados[0], 2)
    k = (len(valores_ordenados) - 1) * (p / 100.0)
    baixo = math.floor(k)
    alto = math.ceil(k)
    if baixo == alto:
        return round(valores_ordenados[baixo], 2)
    valor = valores_ordenados[baixo] + (valores_ordenados[alto] - valores_ordenados[baixo]) * (k - baixo)
    return round(valor, 2)


def _motivo_categoria(motivo: object) -> str | None:
    if not isinstance(motivo, str):
        return None
    limpo = motivo.strip()
    if not limpo:
        return None
    return limpo.split(":", 1)[0].strip() or limpo


def _termos_da_pergunta(pergunta_mascarada: str) -> list[str]:
    sem_mascaras = _RE_MASCARAS.sub(" ", pergunta_mascarada)
    brutos = [t for t in normalizar(sem_mascaras) if len(t) >= 2 and not t.isdigit()]
    filtrados = [t for t in brutos if t not in _TERMOS_GENERICOS]
    return filtrados or brutos


def _agrupar_lacunas(perguntas_abstidas: list[str]) -> list[dict]:
    """Agrupa perguntas abstidas por sobreposição de termos normalizados (sem LLM)."""
    grupos: list[dict] = []

    for bruta in perguntas_abstidas:
        if not isinstance(bruta, str):
            continue
        limpa = " ".join(bruta.split())
        if not limpa:
            continue
        exemplo = mascarar_dados_pessoais(limpa)
        termos = set(_termos_da_pergunta(exemplo))

        melhor_idx: int | None = None
        melhor_score: tuple[int, float] = (0, 0.0)

        for idx, g in enumerate(grupos):
            min_freq = 1 if g["n"] <= 2 else (g["n"] + 1) // 2
            termos_g = {t for t, c in g["contagem"].items() if c >= min_freq}
            if not termos and not termos_g:
                melhor_idx = idx
                break
            if not termos or not termos_g:
                continue
            intersecao = len(termos & termos_g)
            if intersecao == 0:
                continue
            uniao = len(termos | termos_g)
            jaccard = intersecao / uniao
            casa = intersecao >= 2 or len(termos) <= 2 or len(termos_g) <= 2 or jaccard >= 0.25
            if casa and (intersecao, jaccard) > melhor_score:
                melhor_score = (intersecao, jaccard)
                melhor_idx = idx

        if melhor_idx is None:
            grupos.append(
                {
                    "contagem": Counter(termos),
                    "n": 1,
                    "exemplos": [exemplo],
                }
            )
        else:
            g = grupos[melhor_idx]
            g["contagem"].update(termos)
            g["n"] += 1
            if exemplo not in g["exemplos"] and len(g["exemplos"]) < MAX_EXEMPLOS_LACUNA:
                g["exemplos"].append(exemplo)

    saida = []
    for g in grupos:
        termos_ordenados = [
            t for t, _ in sorted(g["contagem"].items(), key=lambda par: (-par[1], par[0]))[:MAX_TERMOS_LACUNA]
        ]
        saida.append(
            {
                "termos": termos_ordenados,
                "n": g["n"],
                "exemplos": g["exemplos"],
            }
        )

    saida.sort(key=lambda item: (-item["n"], item["termos"]))
    return saida[:MAX_LACUNAS]


def calcular_metricas_uso(
    registros: list[dict],
    *,
    agora: datetime | None = None,
    janela_h: int = JANELA_PADRAO_H,
    feedbacks: list[dict] | None = None,
) -> dict:
    """Calcula métricas de uso e lacunas da base a partir de registros do log (função pura)."""
    janela = min(max(int(janela_h), JANELA_MIN_H), JANELA_MAX_H)
    ref = _normalizar_agora(agora)
    corte = ref - timedelta(hours=janela)

    filtrados: list[dict] = []
    for reg in registros:
        if not isinstance(reg, dict):
            continue
        dt = _parse_iso(reg.get("quando") or reg.get("criado_em"))
        if dt is None or dt < corte or dt > ref:
            continue
        filtrados.append(reg)

    total = len(filtrados)
    cont_acao: Counter[str] = Counter()
    latencias: list[float] = []
    cont_modelo: Counter[str] = Counter()
    cont_bloqueio: Counter[str] = Counter()
    abstidas: list[str] = []

    for reg in filtrados:
        acao = reg.get("acao")
        if isinstance(acao, str) and acao.strip():
            acao_limpa = acao.strip()
            cont_acao[acao_limpa] += 1
            if acao_limpa == "abster_e_encaminhar":
                abstidas.append(str(reg.get("pergunta") or ""))

        lat = reg.get("latencia_s")
        if isinstance(lat, (int, float)) and not isinstance(lat, bool) and lat >= 0:
            latencias.append(float(lat))

        modelo = reg.get("modelo")
        nome_modelo = modelo.strip() if isinstance(modelo, str) and modelo.strip() else "desconhecido"
        cont_modelo[nome_modelo] += 1

        motivo = _motivo_categoria(reg.get("motivo_verificador"))
        if motivo:
            cont_bloqueio[motivo] += 1

    por_acao: dict[str, dict[str, int]] = {
        acao: {"n": cont_acao.get(acao, 0), "N": total} for acao in ACOES_CONHECIDAS
    }
    for acao, n in sorted(cont_acao.items()):
        if acao not in por_acao:
            por_acao[acao] = {"n": n, "N": total}

    latencias.sort()
    modelos = dict(sorted(cont_modelo.items(), key=lambda par: (-par[1], par[0])))
    bloqueios = dict(sorted(cont_bloqueio.items(), key=lambda par: (-par[1], par[0])))
    lacunas = _agrupar_lacunas(abstidas)

    return {
        "janela_h": janela,
        "total": total,
        "por_acao": por_acao,
        "latencia_s": {
            "p50": _percentil(latencias, 50),
            "p95": _percentil(latencias, 95),
        },
        "modelos": modelos,
        "bloqueios_verificador": bloqueios,
        "lacunas": lacunas,
        "feedback": _feedback_na_janela(feedbacks, corte, ref),
    }


def _feedback_na_janela(feedbacks: list[dict] | None, corte: datetime, ref: datetime) -> dict | None:
    """Taxa de "ajudou" (X3) na mesma janela do log; None quando o feedback não foi lido."""
    if feedbacks is None:
        return None
    na_janela = [
        f for f in feedbacks
        if isinstance(f, dict) and (dt := _parse_iso(f.get("criado_em"))) is not None and corte <= dt <= ref
    ]
    return {"n": sum(1 for f in na_janela if f.get("util") is True), "N": len(na_janela)}


@router.get("/uso")
def metricas_uso(janela_h: int = Query(default=JANELA_PADRAO_H)) -> dict:
    janela = min(max(janela_h, JANELA_MIN_H), JANELA_MAX_H)
    try:
        arm = obter_armazenamento()
        registros = arm.listar_log(LIMITE_LOG_USO)
        feedbacks = arm.listar_feedback(LIMITE_LOG_USO)
    except HTTPException:
        raise
    except Exception as e:
        log.warning("Falha do armazenamento no painel (%s).", type(e).__name__)
        raise HTTPException(503, "Armazenamento indisponível no momento. Tente de novo em instantes.") from None
    return calcular_metricas_uso(registros, janela_h=janela, feedbacks=feedbacks)

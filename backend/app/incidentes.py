"""Triagem de incidentes com IA (V7) sobre os eventos de segurança da V6.

Agrupa eventos em uma janela de tempo, calcula a gravidade de forma determinística
em código e usa o provedor de LLM da aplicação para redigir um alerta legível para
alguém de compliance. Qualquer falha do LLM ou saída fora do contrato cai em um
resumo determinístico (`origem: "regra"`). A gravidade final é sempre a do código.
"""
import html
import json
import logging
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.llm.base import LLMProvider

log = logging.getLogger(__name__)

PROMPT_INCIDENTE = Path(__file__).resolve().parent.parent / "prompts" / "incidente.md"

JANELA_PADRAO_H = 24
JANELA_MIN_H = 1
JANELA_MAX_H = 168

MAX_IPS = 10
MAX_ROTAS = 10
MAX_AMOSTRAS = 5
MAX_AMOSTRA_LEN = 120
MAX_DETALHE_LEN = 200
MAX_ROTA_LEN = 200
MAX_IP_LEN = 64

MAX_RESUMO = 600
MAX_ITEM = 200
MAX_ONDE_OLHAR = 4
MAX_ACAO_IMEDIATA = 3

LIMIAR_VARREDURA_MEDIA = 5
LIMIAR_ENTRADA_SUSPEITA_MEDIA = 3
LIMIAR_RATE_LIMIT_MEDIA = 5

GRAVIDADES = ("nenhuma", "baixa", "media", "alta")

_ROTULOS_TIPO = {
    "forca_bruta": "tentativas de força bruta no painel",
    "bloqueio_ip": "bloqueios temporários de IP",
    "rajada_404": "rajadas de erro 404",
    "varredura": "varreduras de rotas sensíveis",
    "entrada_suspeita": "perguntas com padrão suspeito",
    "rate_limit": "estouros do limite de requisições",
}

_PRIORIDADE_TIPO = {
    "forca_bruta": 0,
    "bloqueio_ip": 1,
    "rajada_404": 2,
    "entrada_suspeita": 3,
    "varredura": 4,
    "rate_limit": 5,
}

_ROTULOS_GRAVIDADE = {
    "nenhuma": "nenhuma",
    "baixa": "baixa",
    "media": "média",
    "alta": "alta",
}


def carregar_prompt_incidente() -> str:
    return PROMPT_INCIDENTE.read_text(encoding="utf-8")


def _esc(texto: str) -> str:
    return html.escape(texto, quote=True)


def _limpar(texto: str, maximo: int) -> str:
    sem_controle = "".join(" " if unicodedata.category(c) == "Cc" else c for c in texto)
    compacto = " ".join(sem_controle.split())
    return compacto[:maximo]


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


def agrupar_eventos(
    eventos: list[dict],
    agora: datetime | None = None,
    janela_h: int = JANELA_PADRAO_H,
) -> dict:
    """Agrupa eventos de segurança por IP e tipo dentro da janela (função pura)."""
    janela = min(max(int(janela_h), JANELA_MIN_H), JANELA_MAX_H)
    ref = _normalizar_agora(agora)
    corte = ref - timedelta(hours=janela)

    filtrados: list[tuple[datetime, dict]] = []
    for ev in eventos:
        if not isinstance(ev, dict):
            continue
        dt = _parse_iso(ev.get("criado_em"))
        if dt is None or dt < corte or dt > ref:
            continue
        filtrados.append((dt, ev))

    if not filtrados:
        return {
            "total": 0,
            "janela_h": janela,
            "por_tipo": {},
            "ips": [],
            "rotas": [],
            "primeiro_em": None,
            "ultimo_em": None,
            "amostras": [],
        }

    por_tipo: Counter[str] = Counter()
    por_ip_total: Counter[str] = Counter()
    por_ip_tipo: dict[str, Counter[str]] = defaultdict(Counter)
    por_rota: Counter[str] = Counter()
    por_rota_tipo: dict[str, Counter[str]] = defaultdict(Counter)
    amostras_brutas: list[tuple[datetime, str, str, str]] = []

    primeiro_dt = filtrados[0][0]
    ultimo_dt = filtrados[0][0]

    for dt, ev in filtrados:
        if dt < primeiro_dt:
            primeiro_dt = dt
        if dt > ultimo_dt:
            ultimo_dt = dt

        tipo = _limpar(str(ev.get("tipo") or "desconhecido"), 40) or "desconhecido"
        ip = _limpar(str(ev.get("ip") or "desconhecido"), MAX_IP_LEN) or "desconhecido"
        rota = _limpar(str(ev.get("rota") or ""), MAX_ROTA_LEN)

        por_tipo[tipo] += 1
        por_ip_total[ip] += 1
        por_ip_tipo[ip][tipo] += 1
        if rota:
            por_rota[rota] += 1
            por_rota_tipo[rota][tipo] += 1

        amostra = ev.get("amostra")
        if isinstance(amostra, str):
            amostra_limpa = _limpar(amostra, MAX_AMOSTRA_LEN)
            if amostra_limpa:
                detalhe = _limpar(str(ev.get("detalhe") or ""), MAX_DETALHE_LEN)
                amostras_brutas.append((dt, ip, detalhe, amostra_limpa))

    por_tipo_ordenado = dict(sorted(por_tipo.items(), key=lambda par: (-par[1], par[0])))
    ips = [
        {
            "ip": ip,
            "total": total,
            "por_tipo": dict(sorted(por_ip_tipo[ip].items(), key=lambda par: (-par[1], par[0]))),
        }
        for ip, total in sorted(por_ip_total.items(), key=lambda par: (-par[1], par[0]))[:MAX_IPS]
    ]
    rotas = [
        {
            "rota": rota,
            "total": total,
            "por_tipo": dict(sorted(por_rota_tipo[rota].items(), key=lambda par: (-par[1], par[0]))),
        }
        for rota, total in sorted(por_rota.items(), key=lambda par: (-par[1], par[0]))[:MAX_ROTAS]
    ]

    amostras_brutas.sort(key=lambda item: item[0], reverse=True)
    vistas: set[tuple[str, str]] = set()
    amostras: list[dict] = []
    for dt, ip, detalhe, texto in amostras_brutas:
        chave = (ip, texto)
        if chave in vistas:
            continue
        vistas.add(chave)
        amostras.append(
            {
                "ip": ip,
                "criado_em": dt.isoformat(timespec="seconds"),
                "detalhe": detalhe,
                "amostra": texto,
            }
        )
        if len(amostras) >= MAX_AMOSTRAS:
            break

    return {
        "total": len(filtrados),
        "janela_h": janela,
        "por_tipo": por_tipo_ordenado,
        "ips": ips,
        "rotas": rotas,
        "primeiro_em": primeiro_dt.isoformat(timespec="seconds"),
        "ultimo_em": ultimo_dt.isoformat(timespec="seconds"),
        "amostras": amostras,
    }


def calcular_gravidade(agrupamento: dict) -> str:
    """Calcula a gravidade de forma determinística; o LLM nunca pode rebaixar esta classificação."""
    if not agrupamento or agrupamento.get("total", 0) <= 0:
        return "nenhuma"
    por_tipo = agrupamento.get("por_tipo") or {}
    if por_tipo.get("forca_bruta", 0) > 0 or por_tipo.get("bloqueio_ip", 0) > 0:
        return "alta"
    if (
        por_tipo.get("rajada_404", 0) > 0
        or por_tipo.get("varredura", 0) >= LIMIAR_VARREDURA_MEDIA
        or por_tipo.get("entrada_suspeita", 0) >= LIMIAR_ENTRADA_SUSPEITA_MEDIA
        or por_tipo.get("rate_limit", 0) >= LIMIAR_RATE_LIMIT_MEDIA
    ):
        return "media"
    return "baixa"


def montar_mensagem(agrupamento: dict, gravidade: str) -> str:
    """Monta a mensagem do usuário para o LLM com todos os campos escapados dentro de tags."""
    linhas = [
        f"<janela_horas>{agrupamento['janela_h']}</janela_horas>",
        f"<gravidade_definida>{_esc(gravidade)}</gravidade_definida>",
        (
            f'<periodo inicio="{_esc(str(agrupamento["primeiro_em"] or ""))}" '
            f'fim="{_esc(str(agrupamento["ultimo_em"] or ""))}" '
            f'total="{agrupamento["total"]}" />'
        ),
        "<eventos>",
        "<contagens>",
    ]
    for tipo, qtd in agrupamento["por_tipo"].items():
        linhas.append(f'<tipo nome="{_esc(tipo)}" quantidade="{qtd}" />')
    linhas.append("</contagens>")

    linhas.append("<ips>")
    for item in agrupamento["ips"]:
        tipos_txt = ", ".join(f"{t}:{q}" for t, q in item["por_tipo"].items())
        linhas.append(
            f'<ip endereco="{_esc(item["ip"])}" total="{item["total"]}" tipos="{_esc(tipos_txt)}" />'
        )
    linhas.append("</ips>")

    linhas.append("<rotas>")
    for item in agrupamento["rotas"]:
        tipos_rota = ", ".join(f"{t}:{q}" for t, q in item.get("por_tipo", {}).items())
        linhas.append(
            f'<rota caminho="{_esc(item["rota"])}" quantidade="{item["total"]}" tipos="{_esc(tipos_rota)}" />'
        )
    linhas.append("</rotas>")

    if agrupamento["amostras"]:
        linhas.append("<amostras>")
        for a in agrupamento["amostras"]:
            linhas.append(
                f'<amostra ip="{_esc(a["ip"])}" horario="{_esc(a["criado_em"])}" '
                f'detalhe="{_esc(a["detalhe"])}">{_esc(a["amostra"])}</amostra>'
            )
        linhas.append("</amostras>")
    else:
        linhas.append("<amostras></amostras>")

    linhas.append("</eventos>")
    return "\n".join(linhas)


def _validar_lista_texto(valor: object, maximo_itens: int) -> list[str] | None:
    if not isinstance(valor, list) or not valor:
        return None
    itens: list[str] = []
    for elemento in valor:
        if not isinstance(elemento, str):
            return None
        limpo = _limpar(elemento, MAX_ITEM)
        if not limpo:
            return None
        itens.append(limpo)
    return itens[:maximo_itens] if itens else None


def interpretar_alerta(bruto: str) -> dict | None:
    """Valida o JSON devolvido pelo LLM. Devolve None se inválido ou incompleto."""
    if not isinstance(bruto, str):
        return None
    texto = bruto.strip()
    cerca = re.match(r"^```(?:json)?\s*(.*?)\s*```$", texto, re.DOTALL | re.IGNORECASE)
    if cerca:
        texto = cerca.group(1)
    try:
        dados = json.loads(texto)
    except (json.JSONDecodeError, ValueError):
        return None
    if not isinstance(dados, dict):
        return None

    resumo_bruto = dados.get("resumo")
    if not isinstance(resumo_bruto, str):
        return None
    resumo = _limpar(resumo_bruto, MAX_RESUMO)
    if not resumo:
        return None

    onde_olhar = _validar_lista_texto(dados.get("onde_olhar"), MAX_ONDE_OLHAR)
    acao_imediata = _validar_lista_texto(dados.get("acao_imediata"), MAX_ACAO_IMEDIATA)
    if onde_olhar is None or acao_imediata is None:
        return None

    return {
        "resumo": resumo,
        "onde_olhar": onde_olhar,
        "acao_imediata": acao_imediata,
    }


def _alerta_por_regra(agrupamento: dict, gravidade: str, gerado_em: str) -> dict:
    janela_h = agrupamento["janela_h"]
    total = agrupamento["total"]

    if total == 0:
        return {
            "gravidade": "nenhuma",
            "resumo": (
                f"Nenhum evento de segurança foi registrado nas últimas {janela_h} horas. "
                "A API operou normalmente no período."
            ),
            "onde_olhar": [],
            "acao_imediata": [
                "Nenhuma ação imediata necessária; mantenha o acompanhamento periódico pelo painel."
            ],
            "origem": "regra",
            "modelo": None,
            "gerado_em": gerado_em,
            "eventos_analisados": 0,
            "janela_h": janela_h,
        }

    por_tipo = agrupamento["por_tipo"]
    ips = agrupamento["ips"]
    rotas = agrupamento["rotas"]
    ultimo_em = agrupamento["ultimo_em"] or gerado_em

    tipos_prioritarios = sorted(por_tipo.items(), key=lambda par: (_PRIORIDADE_TIPO.get(par[0], 99), -par[1], par[0]))
    ips_prioritarios = sorted(
        ips,
        key=lambda item: (
            min((_PRIORIDADE_TIPO.get(t, 99) for t in item["por_tipo"]), default=99),
            -item["total"],
            item["ip"],
        ),
    )

    palavra_ev = "evento" if total == 1 else "eventos"
    rotulo_grav = _ROTULOS_GRAVIDADE.get(gravidade, gravidade)
    principais_tipos = ", ".join(
        f"{_ROTULOS_TIPO.get(t, t)} ({q})" for t, q in tipos_prioritarios[:3]
    )
    frases = [
        f"Foram registrados {total} {palavra_ev} de segurança nas últimas {janela_h} horas, com gravidade {rotulo_grav}."
    ]
    if ips_prioritarios:
        top_ip = ips_prioritarios[0]
        palavra_oc = "ocorrência" if top_ip["total"] == 1 else "ocorrências"
        frases.append(
            f"Os principais sinais foram {principais_tipos}, com destaque para o IP {top_ip['ip']} ({top_ip['total']} {palavra_oc})."
        )
    else:
        frases.append(f"Os principais sinais foram {principais_tipos}.")
    if por_tipo.get("forca_bruta", 0) > 0 or por_tipo.get("bloqueio_ip", 0) > 0:
        frases.append("O bloqueio temporário de IP já foi aplicado automaticamente pela API.")
    resumo = _limpar(" ".join(frases), MAX_RESUMO)

    onde_olhar: list[str] = []
    for item in ips_prioritarios[:2]:
        tipos_str = ", ".join(f"{t} ({q})" for t, q in item["por_tipo"].items())
        palavra_ip_ev = "evento" if item["total"] == 1 else "eventos"
        onde_olhar.append(_limpar(f"IP {item['ip']}: {item['total']} {palavra_ip_ev} ({tipos_str}).", MAX_ITEM))
    if rotas and len(onde_olhar) < MAX_ONDE_OLHAR:
        top_rota = rotas[0]
        palavra_ac = "acesso" if top_rota["total"] == 1 else "acessos"
        onde_olhar.append(
            _limpar(f"Rota mais atingida: {top_rota['rota']} ({top_rota['total']} {palavra_ac}).", MAX_ITEM)
        )
    if agrupamento["amostras"] and len(onde_olhar) < MAX_ONDE_OLHAR:
        am = agrupamento["amostras"][0]
        onde_olhar.append(
            _limpar(f"Entrada suspeita do IP {am['ip']} em {am['criado_em']}.", MAX_ITEM)
        )
    elif len(onde_olhar) < MAX_ONDE_OLHAR:
        onde_olhar.append(
            _limpar(f"Período da atividade: {agrupamento['primeiro_em']} até {ultimo_em}.", MAX_ITEM)
        )

    acoes: list[str] = []
    ip_principal = ips_prioritarios[0]["ip"] if ips_prioritarios else "identificado nos eventos"
    if por_tipo.get("forca_bruta", 0) > 0:
        acoes.append("Trocar o PAINEL_TOKEN nas variáveis de ambiente e confirmar se a equipe reconhece as tentativas.")
    if (
        por_tipo.get("forca_bruta", 0) > 0
        or por_tipo.get("bloqueio_ip", 0) > 0
        or por_tipo.get("rajada_404", 0) > 0
        or por_tipo.get("varredura", 0) >= LIMIAR_VARREDURA_MEDIA
    ):
        acoes.append(f"Avaliar o bloqueio do IP {ip_principal} no firewall da Vercel se os acessos persistirem.")
    if por_tipo.get("entrada_suspeita", 0) > 0:
        acoes.append(f"Revisar o log de respostas próximo a {ultimo_em} para confirmar que a Lina manteve as regras.")
    if por_tipo.get("rate_limit", 0) > 0 and len(acoes) < MAX_ACAO_IMEDIATA:
        acoes.append(f"Acompanhar o volume de requisições do IP {ip_principal} para descartar abuso automatizado.")
    if not acoes:
        acoes.append(f"Monitorar novos eventos do IP {ip_principal} nas próximas horas para verificar reincidência.")

    return {
        "gravidade": gravidade,
        "resumo": resumo,
        "onde_olhar": onde_olhar[:MAX_ONDE_OLHAR],
        "acao_imediata": [_limpar(a, MAX_ITEM) for a in acoes[:MAX_ACAO_IMEDIATA]],
        "origem": "regra",
        "modelo": None,
        "gerado_em": gerado_em,
        "eventos_analisados": total,
        "janela_h": janela_h,
    }


def gerar_alerta(
    eventos: list[dict],
    provider: LLMProvider | None,
    *,
    agora: datetime | None = None,
    janela_h: int = JANELA_PADRAO_H,
) -> dict:
    """Gera o alerta de incidente usando o LLM da app, com fallback determinístico em caso de falha."""
    ref = _normalizar_agora(agora)
    gerado_em = ref.isoformat(timespec="seconds")
    agrupamento = agrupar_eventos(eventos, agora=ref, janela_h=janela_h)
    gravidade = calcular_gravidade(agrupamento)

    if agrupamento["total"] == 0:
        return _alerta_por_regra(agrupamento, gravidade, gerado_em)

    if provider is not None:
        mensagem = montar_mensagem(agrupamento, gravidade)
        try:
            bruto = provider.generate_json(carregar_prompt_incidente(), mensagem)
        except Exception as e:
            log.warning("Falha do provedor na triagem de incidentes (%s).", type(e).__name__)
        else:
            interpretado = interpretar_alerta(bruto)
            if interpretado is not None:
                return {
                    "gravidade": gravidade,
                    "resumo": interpretado["resumo"],
                    "onde_olhar": interpretado["onde_olhar"],
                    "acao_imediata": interpretado["acao_imediata"],
                    "origem": "llm",
                    "modelo": getattr(provider, "ultimo_modelo", None),
                    "gerado_em": gerado_em,
                    "eventos_analisados": agrupamento["total"],
                    "janela_h": agrupamento["janela_h"],
                }
            log.warning("Saída inválida do LLM na triagem de incidentes; usando fallback por regra.")

    return _alerta_por_regra(agrupamento, gravidade, gerado_em)

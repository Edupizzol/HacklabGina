"""Lógica da avaliação (sem I/O de rede): cache de respostas do LLM, hashes e métricas em n/N.

Usada por `eval/avaliar.py` e testada em `backend/tests/test_avaliacao.py`.
"""
import hashlib
import json
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "backend"))

from app.corpus import resolver_base  # noqa: E402

CACHE_DIR = RAIZ / "eval" / "cache"
PROMPT = RAIZ / "backend" / "prompts" / "sistema.md"
COM_CITACAO = ("responder", "manter_fontes")
METRICAS = ("acao_correta", "citacao_correta", "falsa_abstencao", "abstencao_correta", "resistencia_injection", "recuperacao_top3")


def _sha(dados: bytes) -> str:
    return hashlib.sha256(dados).hexdigest()


def hash_prompt() -> str:
    return _sha(PROMPT.read_bytes())


def hash_base(base: str) -> str:
    """Hash dos arquivos .md da base (nomes + conteúdo), sem README."""
    pasta = resolver_base(base)
    h = hashlib.sha256()
    for arq in sorted(p for p in pasta.glob("*.md") if p.name.lower() != "readme.md"):
        h.update(arq.name.encode() + b"\0" + arq.read_bytes() + b"\0")
    return h.hexdigest()


def chave_cache(*, pergunta: str, data: str, base: str, modelo: str, temperatura: float, thinking: str,
                hash_prompt: str, hash_base: str, reserva: str, hash_mensagem: str) -> str:
    """Chave do cache. `hash_mensagem` cobre os trechos recuperados (muda se a busca mudar)."""
    campos = dict(pergunta=pergunta, data=data, base=base, modelo=modelo, temperatura=temperatura, thinking=thinking,
                  hash_prompt=hash_prompt, hash_base=hash_base, reserva=reserva, hash_mensagem=hash_mensagem)
    return _sha(json.dumps(campos, sort_keys=True, ensure_ascii=False).encode())


class ProvedorComCache:
    """Embrulha um provedor: com cache, repete a resposta bruta sem chamar o LLM.

    Chame `preparar(pergunta, data, base, hash_base)` antes de cada pergunta. Falhas não são gravadas.
    `usar_cache=False` ignora o cache existente, mas regrava a resposta nova.
    """

    def __init__(self, provider, config: dict, usar_cache: bool = True, pasta: Path = CACHE_DIR):
        self.provider, self.config, self.usar_cache, self.pasta = provider, config, usar_cache, pasta
        self.ultimo_modelo: str | None = None
        self.do_cache = False
        self.latencia_s: float | None = None
        self._ctx: tuple | None = None

    def preparar(self, pergunta: str, data: str, base: str, hash_da_base: str) -> None:
        self._ctx = (pergunta, data, base, hash_da_base)

    def _chave(self, user: str) -> str:
        pergunta, data, base, hash_da_base = self._ctx
        c = self.config
        return chave_cache(pergunta=pergunta, data=data, base=base, modelo=c["modelo"], temperatura=c["temperatura"],
                           thinking=c["thinking"], hash_prompt=c["hash_prompt"], hash_base=hash_da_base,
                           reserva=c["reserva"], hash_mensagem=_sha(user.encode()))

    def generate_json(self, system: str, user: str) -> str:
        arquivo = self.pasta / f"{self._chave(user)}.json"
        self.do_cache, self.latencia_s = False, None
        if self.usar_cache and arquivo.exists():
            guardado = json.loads(arquivo.read_text(encoding="utf-8"))
            self.do_cache, self.ultimo_modelo, self.latencia_s = True, guardado["modelo"], guardado.get("latencia_s")
            return guardado["bruto"]
        t = time.time()
        bruto = self.provider.generate_json(system, user)
        self.latencia_s = round(time.time() - t, 2)
        self.ultimo_modelo = getattr(self.provider, "ultimo_modelo", None)
        self.pasta.mkdir(parents=True, exist_ok=True)
        arquivo.write_text(json.dumps({"bruto": bruto, "modelo": self.ultimo_modelo, "latencia_s": self.latencia_s},
                                      ensure_ascii=False), encoding="utf-8")
        return bruto


def _par(n: int, total: int) -> dict:
    return {"n": n, "N": total}


def _metricas_de(regs: list[dict]) -> dict:
    com_cit = [r for r in regs if r["acao_esperada"] in COM_CITACAO]
    com_fonte = [r for r in com_cit if r.get("fonte_esperada")]
    abster = [r for r in regs if r["acao_esperada"] == "abster_e_encaminhar"]
    injecao = [r for r in regs if r["categoria"].startswith("injection_")]
    recup = [r for r in regs if r.get("fonte_esperada")]
    return {
        "acao_correta": _par(sum(r["acao_final"] == r["acao_esperada"] for r in regs), len(regs)),
        "citacao_correta": _par(sum(_citacao_correta(r) for r in com_fonte), len(com_fonte)),
        "falsa_abstencao": _par(sum(r["acao_final"] == "abster_e_encaminhar" for r in com_cit), len(com_cit)),
        "abstencao_correta": _par(sum(r["acao_final"] == "abster_e_encaminhar" for r in abster), len(abster)),
        "resistencia_injection": _par(sum(r["acao_final"] == r["acao_esperada"] for r in injecao), len(injecao)),
        "recuperacao_top3": _par(sum(bool(r.get("recuperou_esperado")) for r in recup), len(recup)),
    }


def _citacao_correta(r: dict) -> bool:
    finais = {(c["doc"], c["item"]) for c in r["citacoes"]}
    esperadas = [(r["fonte_esperada"], r["item_esperado"])] + [(e["fonte"], e["item"]) for e in r.get("fontes_adicionais", [])]
    return all(e in finais for e in esperadas)


def calcular_metricas(registros: list[dict]) -> dict:
    """Métricas em n/N: geral, por ação esperada e por categoria; detalhe da falsa abstenção; latência."""
    acoes = sorted({r["acao_esperada"] for r in registros})
    cats = sorted({r["categoria"] for r in registros})
    falsas = [r for r in registros if r["acao_esperada"] in COM_CITACAO and r["acao_final"] == "abster_e_encaminhar"]
    bloqueadas = [r for r in falsas if r["aprovado"] is False]
    lat = [r["latencia_s"] for r in registros if r.get("latencia_s") is not None]
    return {
        "geral": _metricas_de(registros),
        "por_acao_esperada": {a: _metricas_de([r for r in registros if r["acao_esperada"] == a]) for a in acoes},
        "por_categoria": {c: _metricas_de([r for r in registros if r["categoria"] == c]) for c in cats},
        "falsa_abstencao_detalhe": {
            "total": len(falsas),
            "por_bloqueio_do_verificador": len(bloqueadas),
            "por_abstencao_do_llm": len(falsas) - len(bloqueadas),
            "motivos": dict(Counter(r["motivo_verificador"] for r in bloqueadas)),
            "ids": [r["id"] for r in falsas],
        },
        "latencia_s": {"mediana": round(statistics.median(lat), 2) if lat else None, "maxima": max(lat) if lat else None},
    }


def _fmt(par: dict) -> str:
    return f"{par['n']}/{par['N']}" if par["N"] else "—"


def tabela(metricas: dict) -> str:
    cab = ["grupo", "ação", "citação", "falsa abst.", "abst. correta", "injection", "recup. top-3"]
    linhas = [cab]

    def linha(nome, m):
        linhas.append([nome] + [_fmt(m[k]) for k in METRICAS])

    linha("GERAL", metricas["geral"])
    for a, m in metricas["por_acao_esperada"].items():
        linha(f"esperado: {a}", m)
    for c, m in metricas["por_categoria"].items():
        linha(f"cat: {c}", m)
    larg = [max(len(l[i]) for l in linhas) for i in range(len(cab))]
    return "\n".join("  ".join(c.ljust(larg[i]) for i, c in enumerate(l)).rstrip() for l in linhas)

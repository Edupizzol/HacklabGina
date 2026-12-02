"""Registro de vigência e ingestão por item.

Lê os documentos de uma base (`data/docs`, um cenário de `data/cenarios` ou
`data/adversarial`), monta o registro de versões e vigências a partir do
cabeçalho e quebra cada documento em itens numerados (`## N.N Título`).

Só biblioteca padrão. `data/gabarito/` nunca é lido: o único caminho de entrada
é `resolver_base`, que só aponta para as três pastas acima.
"""
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]  # raiz do repo, independente do cwd
DATA = RAIZ / "data"

_NOME_ARQUIVO = re.compile(r"^(?P<familia>.+)-v(?P<n>\d+)$")
_CABECALHO = re.compile(
    r"^Versão:\s*(?P<versao>\d+(?:\.\d+)*)\.\s*Vigência no cenário:\s*"
    r"(?:a partir de (?P<inicio>\d{2}/\d{2}/\d{4})"
    r"|(?P<ini2>\d{2}/\d{2}/\d{4}) a (?P<fim>\d{2}/\d{2}/\d{4}))"
)
_ITEM = re.compile(r"^##\s+(?P<id>\d+\.\d+)\s+(?P<titulo>.+?)\s*$")


@dataclass(frozen=True)
class Item:
    familia: str
    arquivo: str
    versao: str
    item_id: str
    titulo: str
    texto: str
    inicio: date
    fim: date | None  # fim efetivo; None = sem fim
    titulo_documento: str  # primeira linha "# ..." do arquivo, sem o "# "

    def vigente_em(self, data: date) -> bool:
        return self.inicio <= data and (self.fim is None or data <= self.fim)


@dataclass(frozen=True)
class Corpus:
    base: str
    itens: tuple[Item, ...]

    def vigentes(self, data: date) -> list[Item]:
        """Itens das versões vigentes na data (início ≤ data ≤ fim efetivo)."""
        return sorted(
            (i for i in self.itens if i.vigente_em(data)),
            key=lambda i: (i.familia, i.arquivo, _chave_id(i.item_id)),
        )

    def versao_anterior(self, familia: str, item_id: str, data: date) -> Item | None:
        """O mesmo item na versão imediatamente anterior à vigente na data (ou None).

        Não compara textos; isso fica para o aviso de mudança (V1).
        """
        versoes = sorted({i.versao for i in self.itens if i.familia == familia}, key=_chave_versao)
        vigente = next(
            (v for v in versoes if any(i.versao == v and i.vigente_em(data) for i in self.itens if i.familia == familia)),
            None,
        )
        if vigente is None:
            return None
        pos = versoes.index(vigente)
        if pos == 0:
            return None
        anterior = versoes[pos - 1]
        return next(
            (i for i in self.itens if i.familia == familia and i.versao == anterior and i.item_id == item_id),
            None,
        )


def _chave_versao(versao: str) -> tuple[int, ...]:
    return tuple(int(p) for p in versao.split("."))


def _chave_id(item_id: str) -> tuple[int, ...]:
    return tuple(int(p) for p in item_id.split("."))


def _data(texto: str) -> date:
    return datetime.strptime(texto, "%d/%m/%Y").date()


def resolver_base(nome: str) -> Path:
    """Pasta dos documentos da base: 'oficial', um cenário, 'adversarial' ou 'adversarial-2'."""
    if nome == "oficial":
        pasta = DATA / "docs"
    elif nome == "adversarial":
        pasta = DATA / "adversarial" / "docs"
    elif nome == "adversarial-2":  # segunda bateria de injection (X12): só testes, nunca a base da API
        pasta = DATA / "adversarial" / "docs-2"
    elif re.fullmatch(r"[a-z0-9][a-z0-9-]*", nome):
        pasta = DATA / "cenarios" / nome / "docs"
    else:
        raise FileNotFoundError(f"Nome de base inválido: '{nome}'.")
    if not pasta.is_dir():
        raise FileNotFoundError(f"A base '{nome}' não existe (pasta esperada: {pasta}).")
    return pasta


def _documentos(pasta: Path) -> list[Path]:
    return sorted(p for p in pasta.glob("*.md") if p.name.lower() != "readme.md")


def _ler_documento(arquivo: Path) -> tuple[str, str, date, date | None, str]:
    """Devolve (familia, versao, inicio, fim_explicito, corpo) do arquivo."""
    m = _NOME_ARQUIVO.match(arquivo.stem)
    if not m:
        raise ValueError(f"{arquivo.name}: nome fora do padrão '<familia>-vN.md'.")
    texto = arquivo.read_text(encoding="utf-8")
    linha = next((l for l in texto.splitlines() if l.startswith("Versão:")), None)
    c = _CABECALHO.match(linha) if linha else None
    if not c:
        raise ValueError(
            f"{arquivo.name}: cabeçalho fora do padrão "
            "('Versão: X.Y. Vigência no cenário: a partir de DD/MM/AAAA' ou 'DD/MM/AAAA a DD/MM/AAAA')."
        )
    try:
        inicio = _data(c["inicio"] or c["ini2"])
        fim = _data(c["fim"]) if c["fim"] else None
    except ValueError as e:
        raise ValueError(f"{arquivo.name}: data inválida no cabeçalho ({e}).") from e
    if fim is not None and fim < inicio:
        raise ValueError(f"{arquivo.name}: o fim da vigência é anterior ao início.")
    return m["familia"], c["versao"], inicio, fim, texto


def _titulo_documento(texto: str, arquivo: Path) -> str:
    # a primeira linha "# ..." (os documentos da base adversarial começam com um aviso antes do título)
    titulo = next((l for l in texto.splitlines() if l.startswith("# ")), None)
    return titulo[2:].strip() if titulo else arquivo.stem


def _quebrar_itens(texto: str) -> list[tuple[str, str, str]]:
    itens: list[tuple[str, str, str]] = []
    atual: tuple[str, str] | None = None
    linhas: list[str] = []

    def fechar() -> None:
        if atual:
            itens.append((atual[0], atual[1], "\n".join(linhas).strip()))

    for linha in texto.splitlines():
        if linha.startswith("## "):
            fechar()
            m = _ITEM.match(linha)
            atual = (m["id"], m["titulo"]) if m else None
            linhas = []
        elif atual:
            linhas.append(linha)
    fechar()
    return itens


def carregar_pasta(pasta: Path, base: str = "") -> Corpus:
    """Carrega todos os `*.md` (exceto README.md) de uma pasta."""
    docs = [(arq, *_ler_documento(arq)) for arq in _documentos(pasta)]
    if not docs:
        raise FileNotFoundError(f"Nenhum documento encontrado em {pasta}.")
    por_familia: dict[str, list] = {}
    for d in docs:
        por_familia.setdefault(d[1], []).append(d)
    itens: list[Item] = []
    for familia, versoes in por_familia.items():
        versoes.sort(key=lambda d: _chave_versao(d[2]))
        for pos, (arq, _, versao, inicio, fim, texto) in enumerate(versoes):
            if fim is None and pos + 1 < len(versoes):
                fim = versoes[pos + 1][3] - timedelta(days=1)
            titulo_doc = _titulo_documento(texto, arq)
            for item_id, titulo, corpo in _quebrar_itens(texto):
                itens.append(Item(familia, arq.name, versao, item_id, titulo, corpo, inicio, fim, titulo_doc))
    return Corpus(base=base or str(pasta), itens=tuple(itens))


def carregar_corpus(nome_base: str) -> Corpus:
    return carregar_pasta(resolver_base(nome_base), nome_base)

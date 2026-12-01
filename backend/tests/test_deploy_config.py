import importlib.util
import json
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]


def _requisitos(linhas):
    return {l.split("[")[0].strip() for l in linhas if l.strip() and not l.startswith("#")}


def test_index_py_expoe_o_app_do_backend():
    spec = importlib.util.spec_from_file_location("ponto_de_entrada_vercel", RAIZ / "index.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    import app.main as principal

    assert modulo.app is principal.app  # a Vercel procura uma variável "app"


def test_requirements_da_vercel_batem_com_o_pyproject_do_backend():
    backend = tomllib.loads((RAIZ / "backend" / "pyproject.toml").read_text(encoding="utf-8"))["project"]["dependencies"]
    raiz = (RAIZ / "requirements.txt").read_text(encoding="utf-8").splitlines()
    esperado = {d.split("[")[0] for d in backend} - {"uvicorn"}  # a Vercel dispensa o uvicorn
    assert _requisitos(raiz) == esperado
    assert not {"pytest", "httpx"} & _requisitos(raiz)


def test_python_3_12():
    assert (RAIZ / ".python-version").read_text(encoding="utf-8").strip() == "3.12"


def test_vercel_json_inclui_o_necessario_e_exclui_o_resto():
    conf = json.loads((RAIZ / "vercel.json").read_text(encoding="utf-8"))["functions"]["index.py"]
    for caminho in ("data/docs/", "frontend/", "backend/prompts/", "backend/app/"):
        assert caminho in conf["includeFiles"], caminho
    for caminho in ("data/gabarito/", "data/cenarios/", "data/adversarial/", "eval/"):
        assert caminho in conf["excludeFiles"], caminho
    for arquivo in (".env", ".env.*", "AGENTS.md", "DESIGN.md", "PRODUCT.md", "Dockerfile"):
        assert arquivo in conf["excludeFiles"], arquivo  # segredos e arquivos de projeto da raiz ficam fora do pacote
    assert "data/gabarito" not in conf["includeFiles"]
    assert 0 < conf["maxDuration"] <= 300  # Hobby: no máximo 300 s


def test_arquivos_de_ignore_protegem_segredos_e_gabarito():
    for nome in (".vercelignore", ".dockerignore"):
        texto = (RAIZ / nome).read_text(encoding="utf-8")
        for item in (".env*", "data/gabarito", "data/cenarios", "data/adversarial", "eval/"):
            assert item in texto, (nome, item)


# --- O pacote enviado à Vercel tem tudo o que o app lê em tempo de execução? -------------------------------------
# A Vercel aplica o .vercelignore (sintaxe do gitignore: "docs/" casa com QUALQUER pasta docs, inclusive data/docs)
# ao enviar o código e depois o includeFiles/excludeFiles do vercel.json ao montar a função. O `vercel build` local
# não reproduz o .vercelignore, então um erro aqui só aparecia em produção (FileNotFoundError em /var/task/data/docs).
import fnmatch
import re


def _ignorado_pelo_gitignore(caminho: str, padroes: list[str]) -> bool:
    """Subconjunto do gitignore usado no .vercelignore (sem negação): nome solto casa em qualquer pasta,
    barra no começo ou no meio ancora na raiz, barra no fim só vale para pastas."""
    partes = caminho.split("/")
    for padrao in padroes:
        so_pasta = padrao.endswith("/")
        p = padrao.rstrip("/")
        ancorado = p.startswith("/") or "/" in p
        p = p.lstrip("/")
        for i in range(len(partes)):
            eh_pasta = i < len(partes) - 1
            if so_pasta and not eh_pasta:
                continue
            alvo = "/".join(partes[: i + 1]) if ancorado else partes[i]
            if fnmatch.fnmatchcase(alvo, p):
                return True
    return False


def _padroes_do_vercelignore() -> list[str]:
    linhas = (RAIZ / ".vercelignore").read_text(encoding="utf-8").splitlines()
    return [l.strip() for l in linhas if l.strip() and not l.startswith("#")]


def _glob_para_regex(glob: str) -> re.Pattern:
    saida, i = "", 0
    while i < len(glob):
        if glob.startswith("**/", i):
            saida += "(?:.*/)?"
            i += 3
        elif glob.startswith("**", i):
            saida += ".*"
            i += 2
        elif glob[i] == "*":
            saida += "[^/]*"
            i += 1
        else:
            saida += re.escape(glob[i])
            i += 1
    return re.compile(saida + r"\Z")


def _expande(chaves: str) -> list[str]:
    """'{a,b/**,c}' -> ['a', 'b/**', 'c']"""
    return [p.strip() for p in chaves.strip().removeprefix("{").removesuffix("}").split(",") if p.strip()]


def _casa_algum(caminho: str, globs: list[str]) -> bool:
    return any(_glob_para_regex(g).match(caminho) for g in globs)


def _lidos_em_tempo_de_execucao() -> list[str]:
    """Caminhos (relativos à raiz) que o app abre quando roda: corpus oficial, prompt, frontend e o próprio código."""
    from app.corpus import carregar_corpus, resolver_base
    from app.geracao import PROMPT_SISTEMA
    from app.main import FRONTEND

    caminhos = {"index.py", "requirements.txt"}
    pasta_docs = resolver_base("oficial")
    caminhos |= {str(pasta_docs.relative_to(RAIZ) / item.arquivo) for item in carregar_corpus("oficial").itens}
    caminhos.add(str(PROMPT_SISTEMA.relative_to(RAIZ)))
    caminhos |= {str(p.relative_to(RAIZ)) for p in FRONTEND.rglob("*") if p.is_file()}
    caminhos |= {str(p.relative_to(RAIZ)) for p in (RAIZ / "backend" / "app").rglob("*.py")}
    return sorted(caminhos)


def test_o_que_o_app_le_em_tempo_de_execucao_chega_a_funcao_na_vercel():
    conf = json.loads((RAIZ / "vercel.json").read_text(encoding="utf-8"))["functions"]["index.py"]
    incluir, excluir = _expande(conf["includeFiles"]), _expande(conf["excludeFiles"])
    padroes = _padroes_do_vercelignore()
    lidos = _lidos_em_tempo_de_execucao()
    assert any(c.startswith("data/docs/") for c in lidos) and any(c.startswith("frontend/") for c in lidos)
    assert "backend/prompts/sistema.md" in lidos
    for arquivo in ("frontend/painel.html", "frontend/painel.js", "frontend/painel.css",
                    "frontend/metricas.html", "frontend/metricas.js", "frontend/metricas.css", "frontend/metricas.json"):
        assert arquivo in lidos, arquivo  # o painel e a página de métricas precisam estar no pacote enviado
    assert "backend/app/armazenamento.py" in lidos and "backend/app/painel.py" in lidos
    for caminho in lidos:
        assert not _ignorado_pelo_gitignore(caminho, padroes), f".vercelignore impede o envio de {caminho}"
        assert not _casa_algum(caminho, excluir), f"excludeFiles remove {caminho} da função"
        if caminho not in ("index.py", "requirements.txt"):
            assert _casa_algum(caminho, incluir), f"includeFiles não inclui {caminho}"


def test_o_que_nao_deve_ir_para_a_vercel_fica_de_fora():
    conf = json.loads((RAIZ / "vercel.json").read_text(encoding="utf-8"))["functions"]["index.py"]
    excluir = _expande(conf["excludeFiles"])
    padroes = _padroes_do_vercelignore()
    for caminho in (
        ".env", ".env.local", "data/gabarito/perguntas-gabarito.json", "data/gabarito/README-kit.md",
        "data/cenarios/fonte-removida/docs/faq-v1.md", "data/adversarial/README.md",
        "eval/avaliar.py", "eval/results/holdout-2026-12-02T1000-x.json", "eval/gerar_metricas.py", "docs/estado-atual.md", "backend/tests/test_x.py", ".impeccable/design.json",
    ):
        assert _ignorado_pelo_gitignore(caminho, padroes) or _casa_algum(caminho, excluir), f"{caminho} iria para a função"


def test_o_matcher_do_teste_pega_o_erro_de_producao():
    # o erro real: "docs/" sem âncora também ignorava data/docs/
    assert _ignorado_pelo_gitignore("data/docs/regulamento-v2.md", ["docs/"])
    assert not _ignorado_pelo_gitignore("data/docs/regulamento-v2.md", ["/docs/"])
    assert _ignorado_pelo_gitignore("docs/estado-atual.md", ["/docs/"])
    assert _ignorado_pelo_gitignore("backend/app/__pycache__/x.pyc", ["__pycache__"])
    assert _ignorado_pelo_gitignore("a/b/.env.local", [".env*"])
    assert not _ignorado_pelo_gitignore("frontend/app.js", ["*.pyc", "eval/"])

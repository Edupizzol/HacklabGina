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

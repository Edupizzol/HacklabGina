import os
import subprocess
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[2]


def test_workflow_tem_gatilhos_permissoes_e_validacoes():
    workflow = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")

    assert "pull_request:" in workflow
    assert "branches: [main]" in workflow
    assert "permissions:\n  contents: read" in workflow
    assert "actions/checkout@v4" in workflow
    assert "actions/setup-python@v5" in workflow
    assert 'python-version: "3.12"' in workflow
    assert "LLM_PROVIDER: fake" in workflow
    assert "python -m pytest -q" in workflow
    assert "python eval/validar_gabarito.py" in workflow
    assert "python eval/validar_corpus.py" in workflow
    assert "python eval/medir_recuperacao.py --split dev" in workflow


def test_scanner_e_executavel_e_tem_sintaxe_bash_valida():
    scanner = RAIZ / "scripts" / "checar_segredos.sh"

    assert os.access(scanner, os.X_OK)
    resultado = subprocess.run(
        ["bash", "-n", str(scanner)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert resultado.returncode == 0, resultado.stderr

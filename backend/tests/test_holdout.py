import json
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "eval"))
import avaliar  # noqa: E402


class GuardaPassou(Exception):
    """Levantada no lugar de criar o provedor: prova que a trava deixou a execução seguir, sem chamar nada."""


@pytest.fixture
def pasta(tmp_path, monkeypatch):
    monkeypatch.setattr(avaliar, "RESULTADOS", tmp_path)

    def sem_provedor(*a, **k):
        raise GuardaPassou

    monkeypatch.setattr(avaliar, "create_provider", sem_provedor)
    return tmp_path


def rodar(monkeypatch, *argumentos):
    monkeypatch.setattr(sys, "argv", ["avaliar.py", *argumentos])
    return avaliar.main()


# --- a regra, sem I/O -------------------------------------------------------------------------------------------------
def test_dev_nao_tem_trava(tmp_path):
    assert avaliar.checar_holdout("dev", False, None, tmp_path) is None
    (tmp_path / "holdout-x.json").write_text("{}")
    assert avaliar.checar_holdout("dev", False, 3, tmp_path) is None


@pytest.mark.parametrize("split", ["holdout", "todos"])
def test_holdout_sem_congelado_e_recusado(tmp_path, split):
    msg = avaliar.checar_holdout(split, False, None, tmp_path)
    assert msg and "--congelado" in msg and "congelamento" in msg


@pytest.mark.parametrize("split", ["holdout", "todos"])
def test_holdout_congelado_e_sem_resultado_anterior_pode_rodar(tmp_path, split):
    assert avaliar.checar_holdout(split, True, None, tmp_path) is None


@pytest.mark.parametrize("split", ["holdout", "todos"])
def test_holdout_ja_executado_e_recusado_mesmo_com_congelado(tmp_path, split):
    (tmp_path / "holdout-2026-12-03T1000-groq-openai-gpt-oss-120b.json").write_text("{}")
    msg = avaliar.checar_holdout(split, True, None, tmp_path)
    assert msg and "já foi executado" in msg and "holdout-2026-12-03T1000" in msg


def test_holdout_nao_aceita_limite(tmp_path):
    assert "--limite" in avaliar.checar_holdout("holdout", True, 5, tmp_path)


def test_rodada_incompleta_nao_gasta_a_execucao_unica(tmp_path):
    (tmp_path / "incompleto-holdout-2026-12-03T1000-x.json").write_text("{}")
    (tmp_path / "2026-12-03T1000-dev-x.json").write_text("{}")
    assert avaliar.checar_holdout("holdout", True, None, tmp_path) is None


# --- o comando de ponta a ponta (sem provedor, sem rede) --------------------------------------------------------------------
def test_comando_holdout_sem_congelado_sai_com_erro_antes_de_criar_o_provedor(pasta, monkeypatch, capsys):
    assert rodar(monkeypatch, "--split", "holdout") == 2  # se criasse o provedor, GuardaPassou estouraria
    assert "RECUSADO" in capsys.readouterr().err
    assert not list(pasta.glob("*.json"))


def test_comando_com_congelado_passa_a_trava_na_primeira_vez(pasta, monkeypatch):
    with pytest.raises(GuardaPassou):
        rodar(monkeypatch, "--split", "holdout", "--congelado")


def test_a_segunda_execucao_do_holdout_e_recusada(pasta, monkeypatch, capsys):
    (pasta / "holdout-2026-12-03T1000-groq-openai-gpt-oss-120b.json").write_text(json.dumps({"configuracao": {}}))
    assert rodar(monkeypatch, "--split", "holdout", "--congelado") == 2
    assert "já foi executado" in capsys.readouterr().err
    assert rodar(monkeypatch, "--split", "todos", "--congelado") == 2  # "todos" também inclui o holdout


def test_comando_dev_continua_funcionando_sem_a_flag(pasta, monkeypatch):
    with pytest.raises(GuardaPassou):
        rodar(monkeypatch, "--split", "dev")


def test_o_nome_do_resultado_do_holdout_casa_com_a_trava():
    codigo = (RAIZ / "eval" / "avaliar.py").read_text(encoding="utf-8")
    assert 'f"holdout-{datetime.now():%Y-%m-%dT%H%M}-{nome}.json"' in codigo  # o glob holdout-*.json da trava depende deste nome
    assert '"congelado": True, "hash_sistema_md": h_prompt' in codigo  # hash do sistema.md, modelo e commit ficam no resultado
    assert "args.sem_reserva or eh_holdout" in codigo  # o holdout desliga o modelo reserva

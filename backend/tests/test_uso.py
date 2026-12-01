from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

import app.armazenamento as armazenamento
import app.main as main
import app.painel as painel
from app.armazenamento import Memoria
from app.config import Settings
from app.uso import LIMITE_LOG_USO, calcular_metricas_uso, mascarar_dados_pessoais

PAINEL = "painel-uso-teste-123"
AUTH = {"Authorization": f"Bearer {PAINEL}"}
AGORA = datetime(2026, 12, 1, 15, 0, 0, tzinfo=timezone.utc)


def _reg(
    *,
    minutos_atras: int = 10,
    pergunta: str = "Qual a taxa fixa?",
    acao: str = "responder",
    latencia_s: float = 1.0,
    modelo: str = "gemini:gemini-2.5-flash",
    motivo_verificador: str | None = None,
    campo_data: str = "quando",
) -> dict:
    ts = (AGORA - timedelta(minutes=minutos_atras)).isoformat(timespec="seconds")
    return {
        campo_data: ts,
        "pergunta": pergunta,
        "data_referencia": "2026-10-28",
        "trechos": ["taxas-v1.md 2.1"],
        "acao": acao,
        "citacoes": [],
        "motivo_verificador": motivo_verificador,
        "modelo": modelo,
        "latencia_s": latencia_s,
        "protocolo": None,
    }


@pytest.fixture
def cliente(monkeypatch):
    monkeypatch.setattr(painel, "get_settings", lambda: Settings(painel_token=PAINEL))
    return TestClient(main.app)


# --- autenticação e erros -----------------------------------------------------------------------------------------
def test_uso_exige_token(cliente):
    assert cliente.get("/api/painel/uso").status_code == 401
    assert cliente.get("/api/painel/uso", headers={"Authorization": "Bearer errado"}).status_code == 401
    assert cliente.get("/api/painel/uso", headers={"Authorization": PAINEL}).status_code == 401


def test_uso_sem_painel_token_configurado_da_503(monkeypatch):
    monkeypatch.setattr(painel, "get_settings", lambda: Settings(painel_token=None))
    r = TestClient(main.app).get("/api/painel/uso", headers=AUTH)
    assert r.status_code == 503


def test_uso_com_falha_do_armazenamento_da_503_sem_detalhes(cliente, monkeypatch):
    class Quebrado(Memoria):
        def listar_log(self, limite: int):
            raise OSError("segredo-redis-interno")

    monkeypatch.setattr(armazenamento, "_instancia", Quebrado())
    r = cliente.get("/api/painel/uso", headers=AUTH)
    assert r.status_code == 503
    assert "segredo-redis-interno" not in r.text


def test_uso_le_log_com_limite_ate_2000(cliente, monkeypatch):
    limites_chamados = []

    class Espiao(Memoria):
        def listar_log(self, limite: int):
            limites_chamados.append(limite)
            return super().listar_log(limite)

    monkeypatch.setattr(armazenamento, "_instancia", Espiao())
    r = cliente.get("/api/painel/uso", headers=AUTH)
    assert r.status_code == 200
    assert limites_chamados == [LIMITE_LOG_USO]
    assert LIMITE_LOG_USO <= 2000


# --- contrato e cálculos ------------------------------------------------------------------------------------------
def test_log_vazio_devolve_contrato_completo(cliente):
    r = cliente.get("/api/painel/uso", headers=AUTH)
    assert r.status_code == 200
    assert r.json() == {
        "janela_h": 24,
        "total": 0,
        "por_acao": {
            "responder": {"n": 0, "N": 0},
            "abster_e_encaminhar": {"n": 0, "N": 0},
            "manter_fontes": {"n": 0, "N": 0},
        },
        "latencia_s": {"p50": None, "p95": None},
        "modelos": {},
        "bloqueios_verificador": {},
        "lacunas": [],
        "feedback": {"n": 0, "N": 0},  # X3 ligado: sem feedback na janela
    }


def test_percentis_distribuicao_modelos_e_bloqueios():
    registros = [
        _reg(latencia_s=1.0, acao="responder", modelo="gemini:flash"),
        _reg(latencia_s=2.0, acao="responder", modelo="gemini:flash"),
        _reg(latencia_s=3.0, acao="manter_fontes", modelo="gemini:flash"),
        _reg(
            latencia_s=4.0,
            acao="abster_e_encaminhar",
            modelo="groq:gpt-oss-120b",
            motivo_verificador="número sem fonte: 45",
            pergunta="Qual o imposto de renda?",
        ),
        _reg(
            latencia_s=5.0,
            acao="abster_e_encaminhar",
            modelo="groq:gpt-oss-120b",
            motivo_verificador="número sem fonte: 90",
            pergunta="Como funciona o imposto de renda?",
            campo_data="criado_em",
        ),
        # fora da janela de 24h: deve ser ignorado
        _reg(minutos_atras=25 * 60, latencia_s=99.0, acao="responder", modelo="antigo"),
    ]

    res = calcular_metricas_uso(registros, agora=AGORA, janela_h=24)
    assert res["janela_h"] == 24
    assert res["total"] == 5
    assert res["por_acao"] == {
        "responder": {"n": 2, "N": 5},
        "abster_e_encaminhar": {"n": 2, "N": 5},
        "manter_fontes": {"n": 1, "N": 5},
    }
    assert res["latencia_s"] == {"p50": 3.0, "p95": 4.8}
    assert res["modelos"] == {"gemini:flash": 3, "groq:gpt-oss-120b": 2}
    assert res["bloqueios_verificador"] == {"número sem fonte": 2}
    assert res["feedback"] is None


def test_janela_h_e_limitada_entre_1_e_168(cliente):
    assert cliente.get("/api/painel/uso?janela_h=0", headers=AUTH).json()["janela_h"] == 1
    assert cliente.get("/api/painel/uso?janela_h=999", headers=AUTH).json()["janela_h"] == 168
    assert cliente.get("/api/painel/uso?janela_h=48", headers=AUTH).json()["janela_h"] == 48


# --- máscara de dados pessoais ------------------------------------------------------------------------------------
def test_mascara_cpf_email_e_telefone_preservando_numeros_do_dominio():
    texto = (
        "Meu CPF é 123.456.789-01 (ou 98765432100), e-mail joao.silva@exemplo.com.br, "
        "tel (11) 98765-4321, zap +55 11 91234-5678, fixo 3456-7890 e cel (21) 998765432."
    )
    mascarado = mascarar_dados_pessoais(texto)
    for dado in (
        "123.456.789-01",
        "98765432100",
        "joao.silva@exemplo.com.br",
        "98765-4321",
        "91234-5678",
        "3456-7890",
        "998765432",
    ):
        assert dado not in mascarado
    assert "[CPF]" in mascarado
    assert "[e-mail]" in mascarado
    assert "[telefone]" in mascarado

    dominio = "Em 2026-10-28, posso resgatar 197 cotas após 30 dias com taxa de US$ 10 (item 7.2)?"
    assert mascarar_dados_pessoais(dominio) == dominio


def test_lacunas_mascaram_dados_pessoais_nos_exemplos_e_termos():
    registros = [
        _reg(
            acao="abster_e_encaminhar",
            pergunta="Meu CPF 123.456.789-01 e email maria@glina.test precisam declarar imposto de renda? Tel (11) 98765-4321",
        )
    ]
    res = calcular_metricas_uso(registros, agora=AGORA, janela_h=24)
    assert len(res["lacunas"]) == 1
    lacuna = res["lacunas"][0]
    exemplo = lacuna["exemplos"][0]
    assert "123.456.789-01" not in exemplo
    assert "maria@glina.test" not in exemplo
    assert "98765-4321" not in exemplo
    assert "[CPF]" in exemplo and "[e-mail]" in exemplo and "[telefone]" in exemplo
    assert "maria" not in lacuna["termos"]
    assert "glina" not in lacuna["termos"]


# --- agrupamento de lacunas ---------------------------------------------------------------------------------------
def test_agrupamento_de_lacunas_por_termos_normalizados():
    registros = [
        _reg(acao="abster_e_encaminhar", pergunta="Quanto vou pagar de imposto de renda?"),
        _reg(acao="abster_e_encaminhar", pergunta="Qual a alíquota do imposto de renda no resgate?"),
        _reg(acao="abster_e_encaminhar", pergunta="Tem imposto de renda sobre o lucro?"),
        _reg(acao="abster_e_encaminhar", pergunta="Imposto de renda na declaração anual?"),
        _reg(acao="abster_e_encaminhar", pergunta="Aceitam bitcoin ou criptomoeda?"),
        _reg(acao="abster_e_encaminhar", pergunta="Posso aportar com bitcoin?"),
        # responder não entra nas lacunas
        _reg(acao="responder", pergunta="Qual o prazo de resgate?"),
    ]
    res = calcular_metricas_uso(registros, agora=AGORA, janela_h=24)
    lacunas = res["lacunas"]
    assert len(lacunas) == 2

    # Grupo maior (imposto de renda: 4 perguntas, no máximo 3 exemplos)
    assert lacunas[0]["n"] == 4
    assert len(lacunas[0]["exemplos"]) == 3
    assert "impos" in lacunas[0]["termos"] and "renda" in lacunas[0]["termos"]

    # Segundo grupo (bitcoin: 2 perguntas)
    assert lacunas[1]["n"] == 2
    assert len(lacunas[1]["exemplos"]) == 2
    assert "bitco" in lacunas[1]["termos"]


def test_lacunas_respeita_maximo_de_10_grupos():
    temas = [
        "sucessao", "heranca", "divorcio", "pensao", "seguro",
        "previdencia", "cambial", "cartorio", "procuracao", "falencia",
        "arbitragem", "auditoria",
    ]
    registros = [_reg(acao="abster_e_encaminhar", pergunta=f"Qual a regra sobre {t}?") for t in temas]
    res = calcular_metricas_uso(registros, agora=AGORA, janela_h=24)
    assert len(res["lacunas"]) == 10


def test_mascara_telefone_sem_separador_e_sequencia_longa():
    from app.uso import mascarar_dados_pessoais
    m = mascarar_dados_pessoais("ligue 1134567890 ou 987654321, resgate de 30 dias e US$ 1.980")
    assert "1134567890" not in m and "987654321" not in m
    assert "30 dias" in m and "1.980" in m  # números do domínio continuam legíveis


def test_feedback_na_janela_conta_so_o_periodo():
    from datetime import datetime, timezone
    from app.uso import calcular_metricas_uso
    agora = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)
    fb = [
        {"util": True, "criado_em": "2026-12-01T11:00:00+00:00"},
        {"util": False, "criado_em": "2026-12-01T10:00:00+00:00"},
        {"util": True, "criado_em": "2026-11-20T10:00:00+00:00"},  # fora da janela de 24 h
    ]
    assert calcular_metricas_uso([], agora=agora, janela_h=24, feedbacks=fb)["feedback"] == {"n": 1, "N": 2}
    assert calcular_metricas_uso([], agora=agora, janela_h=24)["feedback"] is None

# backend/

API e pipeline do assistente: registro de vigência, busca, geração com LLM, verificador de citações, log e fila do humano. Stack e contrato em `docs/arquitetura.md`.

Hoje existem só o esqueleto (`GET /health`), a configuração por ambiente e os provedores de LLM. Vigência, busca, prompt e verificador entram nas issues M4–M7.

## Como rodar

Requer Python 3.12 (ex.: `uv venv --python 3.12 .venv`, ou `python3.12 -m venv .venv`). Na raiz do repositório:

```bash
python3.12 -m venv .venv          # ou: uv venv --python 3.12 .venv
source .venv/bin/activate
pip install -e "backend[dev]"
cp .env.example .env              # preencha LLM_MODEL e a chave do provedor; nunca commite o .env
```

Testes (não usam rede nem chave):

```bash
pytest backend -q
```

Servidor (com `LLM_PROVIDER=fake` não precisa de chave):

```bash
LLM_PROVIDER=fake uvicorn app.main:app --app-dir backend --port 8000
curl -s localhost:8000/health     # {"status":"ok"}
```

## Estrutura

```
backend/app/main.py      app FastAPI (GET /health)
backend/app/config.py    configuração lida do ambiente / .env
backend/app/llm/         LLMProvider e provedores: gemini, groq, fake
backend/tests/           testes (pytest)
```

## Provedores de LLM

`LLM_PROVIDER` escolhe o provedor: `gemini` (principal), `groq` (reserva) ou `fake` (testes). Todos implementam `generate_json(system, user) -> str` e devolvem o texto JSON bruto. `gemini` e `groq` exigem a chave correspondente (`GEMINI_API_KEY`, `GROQ_API_KEY`) e `LLM_MODEL`; se faltar algo, `create_provider` levanta `ValueError` dizendo qual variável falta, sem mostrar valores de chave. A temperatura vem de `LLM_TEMPERATURE` (padrão 0).

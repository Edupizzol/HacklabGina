# Lina Responde: imagem do deploy (Koyeb, Dockerfile a partir do GitHub).
# Só o necessário: backend/, frontend/ e data/docs/ (o deploy usa apenas a base oficial).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Usuário sem privilégios
RUN useradd --create-home --uid 10001 app
WORKDIR /app

# Dependências de execução, lidas do pyproject (sem as de dev), numa camada própria para aproveitar o cache
COPY backend/pyproject.toml backend/pyproject.toml
RUN python -c "import tomllib; print('\n'.join(tomllib.load(open('backend/pyproject.toml','rb'))['project']['dependencies']))" > /tmp/requirements.txt \
    && pip install -r /tmp/requirements.txt \
    && rm /tmp/requirements.txt

# O código usa caminhos relativos à raiz do repo (/app): backend/app, backend/prompts, frontend/ e data/docs/
COPY backend/ backend/
COPY frontend/ frontend/
COPY data/docs/ data/docs/

USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
    CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/health' % os.environ.get('PORT', '8000'), timeout=3)"

# A plataforma define PORT; localmente cai em 8000
CMD ["sh", "-c", "exec uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port ${PORT:-8000}"]

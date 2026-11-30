"""Ponto de entrada da Vercel: importa o app FastAPI do backend, sem duplicar código.

A Vercel procura uma variável `app` em `index.py` na raiz. O código continua em `backend/app/`;
aqui só se acrescenta `backend/` ao caminho de importação (como `--app-dir backend` do uvicorn).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))

from app.main import app  # noqa: E402,F401

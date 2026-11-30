# eval/

Avaliação automatizada sobre `data/gabarito/perguntas-gabarito.json`. Métricas e regras em `docs/avaliacao.md`. Resultados versionados em `eval/results/`.

Validar o formato do corpus (`data/docs` e `data/cenarios/*/docs`): `python eval/validar_corpus.py [pasta ...]`. Sai com código 1 se algum documento tiver problema.

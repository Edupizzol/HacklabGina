# eval/

Avaliação automatizada sobre `data/gabarito/perguntas-gabarito.json`. Métricas e regras em `docs/avaliacao.md`. Resultados versionados em `eval/results/`.

Avaliar o pipeline completo sobre o gabarito (métricas em n/N, cache em `eval/cache/`, resultado em `eval/results/`): `python eval/avaliar.py --split dev [--sem-reserva] [--sem-cache] [--pausa 2.5] [--limite N]`. A lógica fica em `avaliacao_lib.py` (testada em `backend/tests/test_avaliacao.py`).

Validar o formato do corpus (`data/docs` e `data/cenarios/*/docs`): `python eval/validar_corpus.py [pasta ...]`. Sai com código 1 se algum documento tiver problema.

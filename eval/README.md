# eval/

Avaliação automatizada sobre `data/gabarito/perguntas-gabarito.json`. Métricas e regras em `docs/avaliacao.md`. Resultados versionados em `eval/results/`.

Avaliar o pipeline completo sobre o gabarito (métricas em n/N, cache em `eval/cache/`, resultado em `eval/results/`): `python eval/avaliar.py --split dev [--sem-reserva] [--sem-cache] [--pausa 2.5] [--limite N]`. A lógica fica em `avaliacao_lib.py` (testada em `backend/tests/test_avaliacao.py`).

Medir injection (V3): `python eval/testar_injection.py [--sem-quarentena] [--casos ...]` (ver `docs/testes-injection.md`).

LLM juiz (V4): `python eval/juiz.py [--pausa 10]` julga, com outro modelo (`JUIZ_PROVIDER`/`JUIZ_MODEL`, padrão Groq `openai/gpt-oss-20b`), as respostas que já estão em cache (dev e injection), sem gerar respostas novas; cache próprio em `eval/cache/juiz/`.

Página de métricas (V4): `python eval/gerar_metricas.py` recria `frontend/metricas.json` a partir de `eval/results/` (rode depois de cada rodada e commite o JSON; um teste confere que ele está em dia).

Holdout: `python eval/avaliar.py --split holdout --congelado` roda uma única vez, depois do congelamento do sistema; recusa a segunda execução (ver `docs/avaliacao.md`).

Validar o formato do corpus (`data/docs` e `data/cenarios/*/docs`): `python eval/validar_corpus.py [pasta ...]`. Sai com código 1 se algum documento tiver problema.

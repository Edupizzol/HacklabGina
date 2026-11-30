# Estado atual

Atualizado em: 30/11/2026

## Feito

- Definição do projeto, arquitetura e roadmap (ver `projeto.md`, `arquitetura.md`, `roadmap.md`).
- Setup do repositório: estrutura de pastas, docs, kit oficial do desafio 07 em `data/`.
- M1 (#1): regulamento v3 (futuro), faq v2, regra de vigência e 3 cenários de teste em `data/cenarios/` (PR #18).
- M2 (#2): gabarito ampliado para 48 perguntas (15 holdout) com `categoria`, `split` e `base`, e `eval/validar_gabarito.py`. PR #19.
- M3 (#3): esqueleto do backend (FastAPI, `GET /health`, configuração por ambiente, provedores de LLM Gemini/Groq/fake) e stack confirmada (PR #20).
- M4 (#4): registro de vigência e ingestão por item em `backend/app/corpus.py` (`carregar_corpus`, `Corpus.vigentes`, `Corpus.versao_anterior`) (PR #21).
- M5 (#5): busca BM25 por item (`backend/app/busca.py`) e `eval/medir_recuperacao.py`; dev: responder 18/18 (PR #22).
- M6 (#6): geração com LLM (`backend/app/geracao.py`, prompt da Lina em `backend/prompts/sistema.md`, `LLM_THINKING`, retentativa para erros transitórios do provedor) (PR #23).
- M6, resiliência: modelo reserva automático, timeout por chamada e registro do modelo que respondeu (PR #24).
- M7 (#7): verificador de citações (`backend/app/verificador.py`), `pipeline.py` e `POST /api/perguntar` (PR #25).
- M8 (#8): avaliação v0 (`eval/avaliar.py`, cache, métricas em n/N); dev com Groq: ação 28/31, citação 17/21, recuperação 27/29 (`docs/avaliacao.md`). (PR #26).
- M8, ajustes: prompt (conta completa), verificador (números derivados), prioridade 9.1 sempre no contexto, glossário de rentabilidade e Q45/Q46; dev v1: ação 31/31, citação 21/21 (`docs/avaliacao.md`). (PR #27).
- M9 (#9): chat da Lina (`frontend/`, servido pelo FastAPI em `/`), contexto de produto em `PRODUCT.md` e sistema visual em `DESIGN.md` (PR #28).
- Prompt v2 (tom em primeira pessoa e citação do assunto): dev inalterado, ação 31/31 e citação 21/21 (`docs/avaliacao.md`). Aguardando PR.
- M10 (#10): rate limit por IP em `/api/*`, `Dockerfile` (plano B), arquivos da Vercel (`index.py`, `requirements.txt`, `vercel.json`), `eval/smoke_deploy.py` e `docs/deploy.md`. Falta o deploy real na Vercel (a cargo do time) e o smoke no link. Aguardando PR.

## Em andamento

- (nada)

## Próximos passos

- Deploy na Vercel seguindo `docs/deploy.md`, rodar `python eval/smoke_deploy.py --url <link>` e pôr o link no README (seção Demo).
- Alerta de orçamento no Google Cloud do projeto da chave do Gemini.
- Antes do holdout: decidir o que mais ajustar no dev (o dev já está sobreajustado); o holdout roda uma vez, sem reserva.

## Bloqueios e dúvidas em aberto

- Composição do time e papéis.
- Provedor de deploy.

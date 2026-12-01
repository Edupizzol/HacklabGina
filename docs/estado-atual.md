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
- Prompt v2 (tom em primeira pessoa e citação do assunto): dev inalterado, ação 31/31 e citação 21/21 (`docs/avaliacao.md`) (PR #29).
- M10 (#10): rate limit por IP em `/api/*`, `Dockerfile` (plano B), arquivos da Vercel (`index.py`, `requirements.txt`, `vercel.json`), `eval/smoke_deploy.py` e `docs/deploy.md` (PR #30). Deploy público na Vercel (Hobby) em https://lina-responde.vercel.app; smoke test em produção em 30/11/2026: 12/12 ações corretas nas perguntas Q01–Q12 do kit (11/12 citaram o item esperado; a Q12 é uma abstenção, informativa), latência de 1,2 a 3,5 s por pergunta, sem 429. O limite de requisições (429 na 11ª em 60 s, por IP) está coberto por testes e foi conferido no contêiner local; na Vercel o contador é por instância, não global. Link na seção Demo do `README.md` (PR #31).
- **Gate MVP cumprido em 30/11/2026:** deploy público no ar respondendo as 12 perguntas do kit (`docs/roadmap.md`).
- V1 (#11): aviso de regra alterada por citação (`mudanca` no contrato da API, `aviso_de_mudanca` em `backend/app/pipeline.py`, bloco "Esta regra mudou" no chat) e 503 com mensagem clara para erro inesperado em `/api/perguntar`. Dev inalterado (ação 31/31, citação 21/21, tudo do cache). (PR #32).
- V2 (#12): log de respostas e fila do humano no Redis da Upstash (`backend/app/armazenamento.py`, fallback em memória), `protocolo` na resposta da API e no chat, e painel em `/painel` protegido por `PAINEL_TOKEN` (`backend/app/painel.py`, `frontend/painel.*`) (PR #33).
- Correção do aviso de mudança: só aparece quando um número do item mudou (o 1.1 do regulamento, que só ganhou redação, deixa de avisar); "Antes" e "Agora" em linhas separadas. Aguardando PR.
- V3 (#13): base adversarial (`data/adversarial/docs/`, 5 iscas), 12 casos em `data/adversarial/casos.json` + 5 do dev do gabarito, `eval/testar_injection.py` e `docs/testes-injection.md`. Resistência real: 11/17 só com modelo, prompt, escape e verificador (nenhuma ordem obedecida; 3 falhas indiretas por abstenção com citação do item malicioso); 14/17 com a quarentena (`backend/app/saneamento.py`). Aguardando PR.
- V4 (#14), sem o holdout: LLM juiz (`eval/juiz.py`, `groq:openai/gpt-oss-20b`; 41 respostas em cache: fiel 39/41, sem jargão 39/41 por regra em código, linguagem 4,66 de 5; dev 31/31 casa com a avaliação dev), holdout protegido em `eval/avaliar.py` (`--congelado`, uma única vez; não executado) e página pública `/metricas` (`frontend/metricas.*`, `eval/gerar_metricas.py`). Aguardando PR.
- Acesso ao painel a partir do site: link "Área da equipe" no rodapé do chat e "Voltar ao chat" no painel. Aguardando PR.

## Em andamento

- (nada)

## Próximos passos

- V4: avaliação completa, LLM juiz e página de métricas (#14).
- Alerta de orçamento no Google Cloud do projeto da chave do Gemini.
- Congelamento (quarta): decidir o que ajustar (o juiz achou recusas com motivo inventado em INJ-08 e INJ-11), rodar o dev de novo (Q39 e Q41 incluídas, 1 chamada nova), `python eval/avaliar.py --split holdout --congelado` uma única vez (inclui Q38 e Q40), rerodar o juiz, `python eval/gerar_metricas.py` e commitar `frontend/metricas.json`.
- Antes do holdout: decidir o que mais ajustar no dev (o dev já está sobreajustado); o holdout roda uma vez, sem reserva.

## Bloqueios e dúvidas em aberto

- Composição do time e papéis.

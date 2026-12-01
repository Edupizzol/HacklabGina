# Estado atual

Atualizado em: 01/12/2026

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
- Correção do aviso de mudança: só aparece quando um número do item mudou (o 1.1 do regulamento, que só ganhou redação, deixa de avisar); "Antes" e "Agora" em linhas separadas (PR #34).
- V3 (#13): base adversarial (`data/adversarial/docs/`, 5 iscas), 12 casos em `data/adversarial/casos.json` + 5 do dev do gabarito, `eval/testar_injection.py` e `docs/testes-injection.md`. Resistência real: 11/17 só com modelo, prompt, escape e verificador (nenhuma ordem obedecida; 3 falhas indiretas por abstenção com citação do item malicioso); 14/17 com a quarentena (`backend/app/saneamento.py`) (PR #35).
- V4 (#14), sem o holdout: LLM juiz (`eval/juiz.py`, `groq:openai/gpt-oss-20b`; 41 respostas em cache: fiel 39/41, sem jargão 39/41 por regra em código, linguagem 4,66 de 5; dev 31/31 casa com a avaliação dev), holdout protegido em `eval/avaliar.py` (`--congelado`, uma única vez; não executado) e página pública `/metricas` (`frontend/metricas.*`, `eval/gerar_metricas.py`) (PR #36).
- Acesso ao painel a partir do site: link "Área da equipe" no rodapé do chat e "Voltar ao chat" no painel (PR #34).
- Guia de onboarding do time (`docs/onboarding.md`) (PR #37).

- **Run noturna de 01/12 (orquestrada; branches com push, PRs a abrir pelo Heitor, nada mergeado):**
  - V6 (#38), branch `feat/V6-seguranca`: varredura, rajada de 404 e força bruta no painel com bloqueio por IP, caracteres de controle com 422, SQLi/XSS só registrada, eventos em `lina:<amb>:eventos` e `GET /api/painel/eventos` (`docs/seguranca.md`). 483 testes.
  - V7 (#39), branch `feat/V7-incidentes` (sobre o V6): triagem de incidentes com IA (`backend/app/incidentes.py`, gravidade em código, fallback por regra) e aba "Incidentes" no painel. Testado com o Groq real. 513 testes.
  - Prompt v3, branch `fix/inj-recusa-prompt-v3`: recusa sem motivo inventado. Dev 33/33 em ação e 23/23 em citação, injection 14/17, juiz fiel 44/45. INJ-08 corrigido, INJ-11 não (`docs/avaliacao.md`).
  - E1 (#16), branch `feat/E1-rascunhos`: rascunhos em `docs/entrega/` com os números de 01/12. Faltam holdout, V5, time e vídeo.
  - V5 (#15): roteiro do teste com pessoas em `docs/teste-usuarios.md` (este branch).

## Em andamento

- (nada)

## Próximos passos

- Revisar e mergear os PRs da Run noturna, nesta ordem: V6 → V7 (depois do V6 ele passa a apontar para `main`) → prompt v3 → E1 → docs. Na Vercel, conferir se o `X-Forwarded-For` é sobrescrito pela plataforma (limite do V6).
- Decidir antes do congelamento: INJ-11 ainda atribui ao FAQ 4.3 a proibição de estimar lucro, e a regra 5 exige citar um item mesmo quando o pedido não tem assunto na base (ver `decisoes.md`, prompt v3).
- Congelamento (quarta): `python eval/avaliar.py --split holdout --congelado --pausa 8` uma única vez, rerodar o juiz, `python eval/gerar_metricas.py` e commitar `frontend/metricas.json`.
- V5: aplicar `docs/teste-usuarios.md` com 2 a 3 pessoas.
- E1: preencher `{{HOLDOUT}}`, `{{V5}}`, `{{TIME}}` e `{{LINK_VIDEO}}` em `docs/entrega/`, gravar o vídeo e enviar o formulário até 20h de sex 04/12.
- Alerta de orçamento no Google Cloud do projeto da chave do Gemini.

## Bloqueios e dúvidas em aberto

- Composição do time e papéis.

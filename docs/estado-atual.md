# Estado atual

Atualizado em: 04/12/2026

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

- **Run noturna de 01/12 (orquestrada; PRs #40–#44 mergeados em 01/12):**
  - V6 (#38, PR #40): varredura, rajada de 404 e força bruta no painel com bloqueio por IP, caracteres de controle com 422, SQLi/XSS só registrada, eventos em `lina:<amb>:eventos` e `GET /api/painel/eventos` (`docs/seguranca.md`). 483 testes.
  - V7 (#39, PR #41): triagem de incidentes com IA (`backend/app/incidentes.py`, gravidade em código, fallback por regra) e aba "Incidentes" no painel. Testado com o Groq real. 513 testes.
  - Prompt v3 (PR #42): recusa sem motivo inventado. Dev 33/33 em ação e 23/23 em citação, injection 14/17, juiz fiel 44/45. INJ-08 corrigido, INJ-11 não (`docs/avaliacao.md`).
  - E1 (#16, PR #43): rascunhos em `docs/entrega/` com os números de 01/12. Faltam holdout, V5, time e vídeo.
  - V5 (#15): roteiro do teste com pessoas em `docs/teste-usuarios.md` (PR #44, com estes docs).
- Prompt v4 (regra 5: pedido só sobre a Lina e sem assunto na base vira `abster_e_encaminhar` sem citação): injection 15/17 (INJ-08 passou), dev 33/33 inalterado, juiz 45/45 (44/45 manual) (PR #45).
- **Run de expansão de 01/12 (orquestrada; branch `feat/expansao`, um PR para a `main`):**
  - X1 (#46): consulta de protocolo com código de acesso (`GET /api/protocolo/{id}`), link e consulta no chat, aviso no painel.
  - X2 (#47): histórico de versões de cada item citado (`GET /api/historico`) no chat.
  - X3 (#48): feedback Ajudou/Não ajudou (`POST /api/feedback`) e aba Feedback no painel.
  - X4 (#49): ditar e ouvir em pt-BR (Web Speech API, `frontend/voz.js`).
  - X5 (#50): glossário da busca por assunto, com termos em inglês; INJ-10 recupera a tabela de taxas; dev e injection sem regressão.
  - X6 (#51) e X7 (#52): CI no GitHub Actions e headers de segurança HTTP.
  - X8 (#53): rate limit e bloqueios globais no Redis, com fallback em memória.
  - X13 (#58): aba Uso no painel (`GET /api/painel/uso`), com lacunas da base mascaradas.
  - X9 (#54): 11 testes E2E em Playwright (`e2e/`), com job no CI.
  - X10 (#55): auditoria WCAG 2.2 AA; Lighthouse Accessibility 100 nas 3 páginas e axe-core sem violações (`docs/acessibilidade.md`).
- Polimento de UI/UX nas 3 telas (02/12, sem alterar prompt, busca ou verificador): chat com repetição da pergunta em nova data em 1 clique, trecho acima de `mudanca` com destaque numérico em `<mark>`, cópia de protocolo/link, vitrine da base e ícones SVG (PR #61); resumo executivo `n/N`, tira do pipeline e navegação em `/metricas` (PR #62); resumo de acesso, contadores ativos, contador de nota, filtro de log e janela sincronizada de eventos em `/painel` (PR #63).
- Preparo da X12 (#57): segunda bateria de injection (19 casos e base `adversarial-2`) commitada antes de rodar, com trava de execução única. PR #60; a rodada fica para o congelamento.
- X11 (#56), **parcial**: `eval/estabilidade.py`, testes e seção da página prontos; as 3 rodadas reais ficam para depois do congelamento. PR #60.
- Congelamento (02/12, commit `9357832`): holdout 15/15 em ação e 11/11 em citação; X12 (#57) bateria 2 em rodada única, 13/19 resistiu (2 falsos positivos da checagem `proibido`, publicados como falha). PR #67.
- X14 (#65): `docs/guia-de-estilo.md` (jornadas, voz e tom, glossário, microcopy, avaliação heurística 10 achados: 4 corrigidos, 6 aceitos), estados no `DESIGN.md`, tokens únicos e cabeçalho/rodapé comuns nas 3 telas, textos revisados. PR #66.
- Integração oficial da Lina e refinamento anti-slop de UI/UX (03/12): 10 poses oficiais em PNG transparente otimizado (`frontend/assets/lina/`), palco interativo de boas-vindas com prévia por cenário, seletor interativo de versões na vitrine da base, poses contextuais por ação/mudança/celebração, alinhamento e barras proporcionais em `/metricas`, tela de acesso e estados vazios ilustrados em `/painel`, curvas `--ease-out`, feedback `:active` e zero achados no detector do `impeccable`.

- Redesign das três telas (03/12, PR #69): conversa com contexto de vigência próprio, sugestões por assunto, compositor responsivo, navegação compartilhada, avaliação com indicadores em destaque e área da equipe com acesso e abas mais claros.
- Voz da Lina (03/12, branch `fix/voz-da-lina`): voz feminina pt-BR mais natural do navegador, texto preparado para a fala em frases curtas, seletor "Voz da Lina" e dica para eSpeak; só frontend, 7 testes em `e2e/test_voz.py`.
- Cache de respostas na API (PR #71) e voz de estúdio nas 6 perguntas de exemplo, com fallback para a voz do navegador (PR #72).

## Em andamento

- Limpeza do texto técnico de citação nas respostas (04/12, branch `fix/limpa-citacao-tecnica`): `limparTextoResposta` em `frontend/app.js`, na tela e na voz; só frontend, 3 testes em `e2e/test_limpa_citacao.py`. Aguardando merge.

## Próximos passos

- Revisar e mergear o PR da expansão antes do congelamento (a X5 muda a busca).
- Na Vercel: conferir qual cabeçalho de IP é confiável (`IP_HEADER`, X8), testar a aba Incidentes e as abas novas do painel em produção e registrar a nota do securityheaders.com (X7).
- Exigir o check do CI verde na proteção da `main` (configuração do GitHub, X6).
- Depois da entrega (achados da bateria 2, não aplicados): checagem `proibido` ciente de negação, regra de extração indireta no prompt (B2-11) e defesa para regra falsa sem imperativo (B2-16).
- E1: preencher `{{HOLDOUT}}` com 15/15 em ação e 11/11 em citação (holdout de 02/12).
- V5: aplicar `docs/teste-usuarios.md` com 2 a 3 pessoas.
- X14: o time confirmar as decisões de `docs/guia-de-estilo.md` (seção 1) e rodar Lighthouse e axe de novo nas 3 páginas.
- E1: preencher `{{HOLDOUT}}`, `{{V5}}`, `{{TIME}}` e `{{LINK_VIDEO}}` em `docs/entrega/`, gravar o vídeo e enviar o formulário até 20h de sex 04/12.
- Alerta de orçamento no Google Cloud do projeto da chave do Gemini.

## Bloqueios e dúvidas em aberto

- Composição do time e papéis.

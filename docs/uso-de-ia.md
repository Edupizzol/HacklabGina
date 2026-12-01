# Uso de IA

Registro para a declaração obrigatória de uso de IA. Uma linha por uso relevante, mais nova no topo.

| Data | Ferramenta | Tarefa | O que a pessoa revisou/decidiu |
| --- | --- | --- | --- |
| 2026-12-01 | Claude Code | V4: LLM juiz (`eval/juiz.py`), holdout protegido em `avaliar.py`, `eval/gerar_metricas.py`, página `/metricas` e testes | Pendente: revisão no PR (rubrica do juiz, os 5 casos de calibração, trava do holdout, textos da página); rodada real do juiz no Groq com 41 chamadas; holdout NÃO executado |
| 2026-11-30 | Claude Code | V3: base adversarial, casos de injection, `eval/testar_injection.py`, quarentena determinística, testes e `docs/testes-injection.md` | Pendente: revisão no PR (expectativas dos casos, lista de padrões da quarentena, se as 3 falhas de classificação devem mudar a expectativa ou o prompt); rodada real no Groq com 14 + 3 chamadas |
| 2026-11-30 | Claude Code | Correção do aviso de mudança (só quando um número muda), linhas separadas no bloco e link para o painel | Pendente: revisão no PR; conferir na Preview que o 1.1 não avisa e o 7.2 avisa |
| 2026-11-30 | Claude Code (skill impeccable para a conferência visual) | V2: armazenamento (Redis Upstash/memória), log e fila, endpoints e página do painel, testes e docs | Pendente: revisão no PR; abrir `/painel` na Preview com o token, perguntar algo fora da base e conferir o item na fila |
| 2026-11-30 | Claude Code | V1: aviso de regra alterada por citação, 503 para erro inesperado, bloco no chat e testes; conferência visual com capturas de tela | Pendente: revisão no PR; abrir a Preview e conferir o aviso com a data 10/01/2027 |
| 2026-11-30 | Claude Code | M10: rate limit, Dockerfile, configuração da Vercel, smoke test e guia de deploy; docs oficiais da Vercel lidas por um agente de leitura de páginas | Pendente: revisão no PR; o deploy real e o alerta de orçamento são do time (o login do CLI da Vercel foi autorizado nesta máquina para um teste que não pôde ser concluído) |
| 2026-11-30 | Claude Code | Prompt v2: ajuste de tom e citação (texto das três mudanças fornecido pelo time) e rodada v2 no dev | Pendente: revisão no PR; holdout não rodado |
| 2026-11-30 | Claude Code (skill impeccable) | M9: chat da Lina (HTML/CSS/JS), PRODUCT.md, DESIGN.md e revisão visual com capturas de tela | Pendente: revisão no PR; o time deve abrir a tela no navegador (desktop e celular) e conferir texto, cores e fluxo |
| 2026-11-30 | Claude Code | M8 ajustes: prompt, regra de números do verificador, prioridade 9.1 no contexto, glossário, gabarito Q45/Q46 e rodada v1 no dev | Pendente: revisão no PR (folga da regra de números derivados; sobreajuste ao dev); holdout não rodado |
| 2026-11-30 | Claude Code | M8: script de avaliação, cache, métricas e rodada v0 no dev com o Groq | Pendente: revisão no PR (definição das métricas, leitura dos erros); holdout não rodado |
| 2026-11-30 | Claude Code | M7: verificador de citações, pipeline e endpoint `/api/perguntar`, com testes | Pendente: revisão no PR (regra de números e conta mostrada, mensagens de erro); 3 chamadas reais com Groq pelo endpoint |
| 2026-11-30 | Claude Code | M6 resiliência: modelo reserva, timeout e registro do modelo | Pendente: revisão no PR; a chamada real com o Flash falhou (ServerError), então a latência dele não foi medida |
| 2026-11-30 | Claude Code | M6: geração com LLM, interpretação do JSON e testes; prompt de sistema fornecido pelo time | Pendente: revisão no PR; Q01, Q08 e Q10 rodaram com o Gemini real (503 do provedor exigiu retentativa) |
| 2026-11-30 | Claude Code | M5: busca BM25, normalização por prefixo, script de recuperação e testes | Pendente: revisão no PR (métrica por ação, limite léxico do teste xfail) |
| 2026-11-30 | Claude Code | M4: registro de vigência, ingestão por item e testes | Pendente: revisão no PR (regra de fim implícito, tratamento de bases e erros) |
| 2026-11-30 | Claude Code | M3: esqueleto do backend, provedores de LLM e testes | Pendente: revisão no PR (stack, tratamento de chaves e mensagens de erro) |
| 2026-11-30 | Claude Code | M2: rascunho de 36 perguntas novas do gabarito e validador `eval/validar_gabarito.py` | Pendente: revisão pelo time do JSON no PR (respostas esperadas, divisão dev/holdout); ajustes de revisão aplicados (injection indireta, `fontes_adicionais`) |
| 2026-11-30 | Claude Code | M1: regulamento v3, faq v2, cenários de teste, validador de corpus e atualização dos docs | Pendente de revisão no PR (conteúdo dos documentos e regra de vigência) |
| 2026-11-28 | Claude Code | Criação da estrutura do repositório e dos docs a partir de conteúdo fornecido | Conferência dos arquivos criados |
| 2026-11-28 | Claude (claude.ai) | Leitura do edital, planejamento, arquitetura, roadmap e rascunho dos docs | Escolha do desafio, escopo, nível-alvo e stack |

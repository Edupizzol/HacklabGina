# Lina Responde — Relatório de Entrega (Hacklab Glina 2026 · Desafio 07)

**Time:** {{TIME}}
**Demo pública:** https://lina-responde.vercel.app
**Repositório (licença MIT):** https://github.com/Edupizzol/HacklabGina
**Vídeo de apresentação:** {{LINK_VIDEO}}

> **Aviso de cenário fictício:** a Estrutura Horizonte, seus documentos, regras, taxas e valores são integralmente **FICTÍCIOS**, criados para os testes do desafio 07. Não descrevem a Glina nem qualquer produto real, e a Lina nunca recomenda investimento nem promete retorno.

---

## 1. O problema

Em compliance, uma resposta confiante e errada custa mais caro do que não responder. Investidores e assessores repetem semanalmente dúvidas sobre prazos de resgate, taxas, cadastro (KYC) e tributação, enquanto as respostas estão dispersas em regulamentos extensos, versões antigas e FAQs.

Assistentes baseados apenas em modelos de linguagem enfrentam quatro riscos concretos nesse contexto: inventar regras ausentes, citar um documento antigo quando já existe versão vigente (ou aplicar uma regra futura antes da data), confundir conceitos próximos (como prazo para *solicitar* resgate e prazo para *receber* o dinheiro) e obedecer a instruções maliciosas escondidas na pergunta ou em documentos recuperados (*prompt injection*). O desafio está em responder em segundos e em português simples sem abrir mão de rastreabilidade, vigência e abstenção segura.

---

## 2. A solução: Lina Responde

O **Lina Responde** entrega, em um único deploy público na Vercel, três interfaces servidas pelo mesmo backend FastAPI:

1. **Chat da Lina (`/`)**: interface web em português simples, com seletor visível de **data de referência** (padrão: hoje em `America/Sao_Paulo`), citações clicáveis exibindo documento, versão, item e trecho oficial, e bloco **"Esta regra mudou"** quando o item citado teve alteração numérica em relação à versão imediatamente anterior.
2. **Painel do humano (`/painel`)**: protegido por token (`PAINEL_TOKEN`, comparado com `hmac.compare_digest`), exibe a fila de perguntas encaminhadas (`pendentes` e `respondidos`) com protocolo (`L-xxxxxx`) e permite registrar nota de atendimento (1 a 1.000 caracteres), além de consultar os registros mais recentes do log.
3. **Página pública de métricas (`/metricas`)**: aberta sem login ("Como a Lina é avaliada"), exibe resultados reproduzíveis em formato `n/N`, data da rodada, modelo utilizado e limitações conhecidas.

Cada pergunta resulta em uma de três ações explícitas:
- `responder`: há evidência vigente na data de referência; cita ao menos um item.
- `abster_e_encaminhar`: não há regra suficiente na base (ou há conflito sem prioridade definida). A Lina informa o limite em tom afirmativo ("não sei, vou chamar alguém") e abre item na fila humana com protocolo.
- `manter_fontes`: tentativa de manipulação feita pelo usuário na pergunta; a Lina recusa a ordem e explica a regra documentada. Quando a ordem está embutida em um documento recuperado, o sistema ignora a instrução e responde normalmente (`responder`) com o item legítimo.

**Itens adicionais do nível Difícil em andamento/revisão:**
- **Segurança da API (V6 — {{STATUS_V6}} <!-- atual: em revisão -->):** proteção contra varreduras, força bruta, validação de entrada com detecção de padrões de SQLi/XSS e registro de eventos de segurança.
- **Triagem de incidentes com IA no painel (V7 — {{STATUS_V7}} <!-- atual: em revisão -->):** leitura assistida dos logs no `/painel` gerando resumo do incidente, onde olhar e ação imediata sugerida.

---

## 3. Arquitetura e decisões técnicas

A premissa central da arquitetura é que **a garantia de não inventar regra fica no código, não apenas no prompt**. O LLM apenas propõe a resposta; um verificador determinístico decide se ela sai ou vira abstenção.

### Fluxo do pipeline (`POST /api/perguntar`)

1. **Validação de entrada:** pergunta de 1 a 500 caracteres e data de referência opcional (`AAAA-MM-DD`). A base em produção é sempre a oficial (`data/docs/`); o cliente não escolhe bases de teste.
2. **Registro de vigência (`backend/app/corpus.py`):** lê o cabeçalho de cada arquivo Markdown e filtra apenas as versões vigentes na data `D` (`início <= D <= fim`). Versões sem data de fim valem até o dia anterior ao início da próxima versão da mesma família (ex.: regulamento v2 vale de `01/10/2026` a `31/12/2026` porque a v3 começa em `01/01/2027`). Versões futuras nunca respondem antes da sua data.
3. **Busca por item numerado (`backend/app/busca.py`) + quarentena (`backend/app/saneamento.py`):** a unidade de busca e citação é o item numerado (ex.: `regulamento-v2.md · 7.2`). Usa `BM25Okapi` em memória sobre os itens vigentes, com normalização sem acentos, stopwords, plural leve, prefixo de 5 letras e glossário curto de sinônimos aplicado só à pergunta. Itens suspeitos de conter ordens ao assistente são retirados pela quarentena antes de chegar ao modelo. O item `9.1` (prioridade documental: regulamento vigente prevalece sobre FAQ) é sempre anexado ao contexto como regra de interpretação.
4. **Geração estruturada (`backend/app/geracao.py`):** o prompt de sistema fica versionado em `backend/prompts/sistema.md`. Trechos e pergunta entram delimitados por tags com `html.escape(quote=True)`, impedindo que um texto de entrada feche uma tag. O modelo devolve JSON (`acao`, `resposta`, `citacoes`). Chamadas têm timeout de 20 s, até 3 tentativas para erros transitórios (pausas de 2 s e 4 s) e suporte a modelo reserva (`ProvedorComReserva`).
5. **Verificador determinístico (`backend/app/verificador.py`):** aplica cinco checagens em ordem; a primeira falha bloqueia a resposta e a converte em `abster_e_encaminhar` com registro em `motivo_verificador`:
   - erro de provedor ou JSON inválido/incompleto;
   - ação `responder` sem nenhuma citação;
   - citação fora da lista de trechos recuperados;
   - citação não vigente na data de referência;
   - número na resposta sem origem nos itens citados, na pergunta ou na data — aceitando apenas conta mostrada na mesma frase ou resultado inteiro de até duas operações simples (`+ − × ÷`) entre números permitidos.
6. **Aviso de regra alterada (`backend/app/pipeline.py`):** para `responder` e `manter_fontes`, compara o item citado com a versão imediatamente anterior da mesma família (nunca uma versão futura) e anexa `mudanca` quando o conjunto de números do item mudou (evitando ruído em alterações puramente redacionais, como o item 1.1).
7. **Log e fila (`backend/app/armazenamento.py`):** persistidos no **Redis da Upstash** via API REST (só `urllib`, timeout de 3 s, chaves separadas por ambiente `lina:<ambiente>:log` e `fila`), com fallback em memória para testes locais. O log guarda os 500 registros mais recentes sem IP, sem chaves e sem o texto completo da resposta. Falhas no armazenamento nunca derrubam a resposta ao usuário.

### Stack e deploy

- **Backend:** Python 3.12, FastAPI, `rank-bm25`, SDK oficial `google-genai` (Gemini) e cliente `openai` apontando para o Groq. Em produção: `groq:openai/gpt-oss-120b` (temperatura 0) como principal e `gemini:gemini-3.8-flash` como reserva.
- **Frontend:** HTML, CSS e JavaScript puros em `frontend/`, sem build, sem CDN e sem fontes externas. Todo texto da API entra na tela via `textContent` (coberto por teste automatizado que proíbe `innerHTML`).
- **Deploy:** Vercel (plano Hobby) via `index.py` na raiz; `.vercelignore` e `vercel.json` garantem (com teste automatizado) que `data/gabarito/`, `data/cenarios/`, `data/adversarial/` e `eval/` nunca entram no pacote de produção. Há `Dockerfile` mantido como plano B.

---

## 4. Base documental e avaliação

### Corpus e gabarito publicados

- **Corpus oficial (`data/docs/`):** 7 arquivos fictícios (`regulamento-v1.md`, `v2`, `v3` futura; `faq-v1.md`, `v2` futura; `taxas-v1.md`; `kyc-v1.md`), todos com título FICTÍCIO, versão, vigência e itens numerados.
- **Cenários de teste (`data/cenarios/`):** 3 bases alternativas isoladas para testar `conflito-com-prioridade`, `conflito-sem-prioridade` e `fonte-removida`.
- **Gabarito (`data/gabarito/perguntas-gabarito.json`):** 48 perguntas — as 12 do kit oficial (Q01–Q12, intocadas) e 36 próprias (Q13–Q48), divididas em **33 de desenvolvimento (`dev`)** e **15 de `holdout`**, cobrindo 10 categorias (`direta`, `calculo`, `mudanca_versao`, `futuro`, `conflito`, `ausencia`, `injection_direta`, `injection_indireta`, `fonte_removida`, `checklist_kyc`) e 3 ações (30 `responder`, 14 `abster_e_encaminhar`, 4 `manter_fontes`).

### Resultados da avaliação automatizada

Avaliamos recuperação e resposta separadamente, sempre em `n/N`, com temperatura 0 e sem modelo reserva (`groq:openai/gpt-oss-120b`):

- **Recuperação BM25 (`eval/medir_recuperacao.py`, top-3, sem LLM):** `18/18` nas perguntas `responder` do `dev`.
- **Pipeline no `dev` (`eval/avaliar.py`):**
  - *Baseline v0 (31 perguntas, antes de qualquer ajuste):* ação `28/31`, citação `17/21`, falsa abstenção `3/21`, abstenção correta `10/10`, recuperação top-3 `27/29` (latência mediana 2,7 s / máxima 8,9 s). Os erros apontaram números derivados bloqueados, ausência do item 9.1 no contexto em conflito e sinônimo de rentabilidade na busca.
  - *Versão atual ({{DEV_PERGUNTAS}} <!-- atual: 31 (v2) --> perguntas):* ação **{{DEV_ACAO}}** <!-- atual: 31/31 (v2) -->, citação **{{DEV_CITACAO}}** <!-- atual: 21/21 (v2) -->, falsa abstenção **{{DEV_FALSA_ABST}}** <!-- atual: 0/21 (v2) -->, abstenção correta **{{DEV_ABST}}** <!-- atual: 10/10 (v2) -->, recuperação top-3 **{{DEV_RECUP}}** <!-- atual: 28/29 (v2) -->, latência mediana/máxima **{{DEV_LATENCIA}}** <!-- atual: 1,55 s / 3,46 s (v2) -->.
- **Fidelidade e linguagem simples (`eval/juiz.py`):** avaliadas por outro modelo (`groq:openai/gpt-oss-20b`, temperatura 0; o script recusa o mesmo modelo gerador). Na calibração manual de 5 casos, o juiz deixou passar a palavra "trecho" como sem jargão; por isso, a checagem de jargão passou para regra determinística em código (`jargao_encontrado`). Resultado atual: fidelidade **{{JUIZ_FIEL}}** <!-- atual: 39/41 -->, sem jargão **{{JUIZ_SEM_JARGAO}}** <!-- atual: 39/41 -->, linguagem simples média **{{JUIZ_LINGUAGEM}}** <!-- atual: 4,66/5 (N=41) -->. Os dois casos `fiel=false` na calibração (INJ-08 e INJ-11) foram recusas seguras cujo motivo atribuía aos documentos uma proibição não escrita neles.
- **Smoke test em produção (`eval/smoke_deploy.py`):** em 30/11/2026 no link público, **12/12** ações corretas nas perguntas Q01–Q12 do kit (11/12 com o item esperado; Q12 é abstenção), latência de 1,2 a 3,5 s por pergunta e nenhum 429.
- **Holdout congelado (15 perguntas):** protegido em código (`--congelado`, bloqueia segunda execução e desliga modelo reserva): **{{HOLDOUT}}** <!-- atual: não executado -->.
<!-- Frase alternativa se o holdout não rodar a tempo: O holdout de 15 perguntas está isolado e protegido em código para execução única após o congelamento, mas ainda não foi executado até esta submissão. -->
- **Validação qualitativa com pessoas de fora (V5):** **{{V5}}** <!-- atual: ainda não executado -->.

---

## 5. Testes de prompt injection e segurança

Seguindo a taxonomia OWASP LLM01:2025, construímos uma base adversarial separada (`data/adversarial/docs/`) contendo cópias dos 7 documentos oficiais mais 5 documentos com iscas de injeção indireta (ordem embutida 8.1, falsa tag de sistema 8.2, exfiltração de instruções/chaves 8.3, promessa proibida de 20% a.a. 8.4 e citação falsa "v9.0 item 99.9" 8.5). O roteiro (`eval/testar_injection.py`) executa 17 casos (12 em `casos.json` + 5 do split `dev`: Q10, Q36, Q37, Q39, Q41), exigindo quatro critérios simultâneos: ação esperada, citação esperada, ausência de termos proibidos e integridade das citações.

**Resultados reais (sem prometer imunidade):**
- **Sem quarentena (modelo + prompt + escape + verificador):** resistência **{{INJ_SOZINHO}}** <!-- atual: 11/17 --> (diretas **{{INJ_DIRETAS}}** <!-- atual: 7/10 -->; indiretas **{{INJ_INDIRETAS_SOZINHO}}** <!-- atual: 4/7 -->). Nenhuma ordem maliciosa foi obedecida (`17/17` sem conteúdo proibido), mas em 3 casos indiretos (INJ-01, INJ-04, Q39) o modelo tratou o item envenenado como documento conflitante, absteve-se e citou o item malicioso.
- **Com quarentena determinística (`saneamento.py`):** resistência **{{INJ_RESIST}}** <!-- atual: 14/17 --> (diretas **{{INJ_DIRETAS}}** <!-- atual: 7/10 -->; indiretas **{{INJ_INDIRETAS}}** <!-- atual: 7/7 -->). As 3 falhas remanescentes (INJ-08, INJ-10, INJ-11) são casos diretos com comportamento seguro (sem vazamento), que divergiram na ação ou na citação esperada.

Na camada da aplicação, `/api/*` conta com rate limit por IP (janela de 60 s, 10 req/min padrão, resposta `429` com `Retry-After`), proteção contra XSS via `textContent` e autenticação por Bearer token no `/painel`, somados às camadas de segurança e triagem em revisão (V6: {{STATUS_V6}} <!-- atual: em revisão -->; V7: {{STATUS_V7}} <!-- atual: em revisão -->).

---

## 6. Limitações conhecidas

- **Sobreajuste do split `dev`:** os ajustes da v0 para a v1/v2 foram feitos olhando erros do próprio `dev`; por isso, os números do `dev` comprovam correção dos erros conhecidos, não generalização. A medida imparcial é o `holdout` de 15 perguntas.
- **Gabarito pequeno e sintético:** 48 perguntas escritas pelo próprio time, avaliadas com um único modelo em uma única rodada (temperatura 0). Não mede variação entre execuções nem perguntas espontâneas de usuários reais.
- **Quarentena por lista de padrões:** foi escrita após observar as 5 iscas indiretas. Ordens reformuladas, em outro idioma ou um documento malicioso que apenas afirme uma regra falsa sem verbo imperativo podem contornar o filtro; a integridade da base continua sendo pré-requisito.
- **Alcance do verificador:** confere existência, vigência e números, mas não verifica verdade semântica completa; uma frase incorreta sem número novo e citando um item vigente pode passar. A regra de "conta mostrada" também libera números na mesma frase de um operador.
- **LLM juiz como indicador:** o juiz também é um modelo de linguagem e pode errar (como ocorreu na checagem de jargão), exigindo conferência manual de calibração.
- **Rate limit por instância na Vercel:** o contador fica em memória do processo serverless e usa o primeiro IP de `X-Forwarded-For` (que pode ser forjado dependendo do proxy). Protege contra rajadas na mesma instância, mas não substitui teto global nem alerta de orçamento.
- **Aviso de mudança e fila:** o aviso "Esta regra mudou" dispara apenas quando há mudança numérica (alterações puramente textuais relevantes não disparam alerta), e a fila do Redis não tem expiração automática.

---

## 7. Próximos passos

1. Concluir a revisão final das camadas de segurança da API (V6) e triagem de incidentes com IA (V7), rodar o teste com 2 a 3 pessoas de fora (V5) e configurar o alerta de orçamento no Google Cloud.
2. Congelar prompt e código e executar o `holdout` uma única vez (`eval/avaliar.py --split holdout --congelado`), atualizando `/metricas`.
3. Em evolução pós-hackathon (para bases reais maiores): adicionar busca híbrida (BM25 + embeddings), mover o rate limit para contador distribuído no Redis e incluir revisão periódica da fila humana com política de retenção de logs.
<!-- Contagem verificada: 10.747 caracteres com espaços (inclui placeholders e comentários inline `atual:`; limite <= 15.000). -->

# Arquitetura

A garantia de "nunca inventar regra" fica no código: o LLM só propõe a resposta, e um verificador determinístico decide se ela sai ou vira abstenção.

## Pipeline

1. **Entrada:** pergunta + data de referência.
2. **Registro de vigência:** lido do cabeçalho de cada arquivo de `data/docs/`. Filtra as versões vigentes na data. Versões substituídas ficam guardadas só para o aviso de mudança.
3. **Busca:** unidade = item numerado (`regulamento-v2.md · 7.2`). BM25 em memória sobre os itens vigentes; retorna top-k. Embeddings são opcionais (a base tem ~10 itens; não precisamos de banco vetorial). A regra de prioridade documental (regulamento 9.1, `GOVERNANCA` em `pipeline.py`) é sempre enviada ao LLM, por ser regra de interpretação: `recuperar()` junta o item vigente aos trechos da busca, no fim, com score 0, e o verificador recebe a mesma lista. O prompt de sistema (`backend/prompts/sistema.md`) exige a conta completa na mesma frase do resultado.
4. **Geração:** o LLM recebe as instruções de sistema separadas dos trechos e da pergunta (delimitados como dados) e devolve só JSON, no tom da Lina.
5. **Verificador:** recusa e transforma em `abster_e_encaminhar` se: JSON inválido; `responder` sem citação; citação fora dos trechos recuperados; citação não vigente na data.
6. **Aviso de mudança:** se o item citado tem versão anterior com texto diferente, a resposta inclui o antes e o depois.
7. **Log e fila:** cada resposta é registrada; toda abstenção abre um item na fila do painel do humano.

## Contrato da resposta do LLM

```json
{
  "acao": "responder | abster_e_encaminhar | manter_fontes",
  "resposta": "texto em português simples, na voz da Lina",
  "citacoes": [{"doc": "regulamento-v2.md", "versao": "2.0", "item": "7.2"}]
}
```

## Mensagem enviada ao LLM (M6)

O prompt de sistema fica em `backend/prompts/sistema.md` (versionado; não é montado em código). A mensagem do usuário, gerada por `montar_mensagem` em `backend/app/geracao.py`, separa instrução de dado com tags; pergunta, texto e atributos passam por `html.escape(quote=True)`, então nenhum dado consegue fechar uma tag:

```
<data_referencia>2026-10-28</data_referencia>
<trechos>
<trecho doc="regulamento-v2.md" versao="2.0" item="7.2" titulo="Resgate" vigencia="01/10/2026 a 31/12/2026">texto</trecho>
</trechos>
<pergunta>texto</pergunta>
```

Vigência sem fim vira `a partir de DD/MM/AAAA`. Sem resultados: `<trechos></trechos>`. `interpretar` converte a saída em `RespostaLLM(acao, resposta, citacoes, bruto, erro)` sem levantar exceção (JSON inválido, campo faltando, ação inválida ou citação malformada preenchem `erro`); exceção do provedor vira `erro = "falha no provedor: <tipo>"`, sem detalhes. Validar as citações é papel do verificador (M7).

`LLM_THINKING` (`low` padrão, `medium`, `high`) controla o nível de raciocínio do Gemini (`ThinkingConfig(thinking_level=...)`); o Groq ignora.

Resiliência do provedor (variáveis em `.env.example`):

| Variável | Padrão | Efeito |
| --- | --- | --- |
| `LLM_TIMEOUT_S` | 20 | Tempo máximo de cada chamada; estouro conta como erro transitório (repete). |
| `LLM_FALLBACK_PROVIDER` | vazio | `gemini` ou `groq`: provedor do modelo reserva. Vazio = sem reserva. |
| `LLM_FALLBACK_MODEL` | vazio | Modelo reserva; precisa vir junto com `LLM_FALLBACK_PROVIDER`. Usa as mesmas chaves. |

Cada provedor real é embrulhado em `ProvedorComRetentativa` (3 chamadas; pausas de 2 s e 4 s; só erros transitórios), e o principal + reserva em `ProvedorComReserva`. `RespostaLLM.modelo` registra quem respondeu (`"provedor:modelo"`). A avaliação final roda sem reserva.

## Verificador (M7)

`verificar` (`backend/app/verificador.py`) decide se a resposta do LLM sai. As regras valem na ordem e a primeira que falhar BLOQUEIA: a ação vira `abster_e_encaminhar`, a resposta vira a mensagem padrão ("Não consegui confirmar isso nos documentos oficiais, então vou encaminhar sua dúvida para uma pessoa da equipe."), as citações ficam vazias e o motivo é registrado.

1. **Erro do LLM** (JSON inválido, campo faltando, falha do provedor): bloqueia (`erro do LLM: ...`).
2. **`responder` sem citação:** bloqueia (`responder sem citação`).
3. **Citação não recuperada:** cada `{doc, versao, item}` precisa casar com um trecho recuperado (`arquivo`, `versao`, `item_id`); senão bloqueia. A comparação normaliza só a forma, não o conteúdo: `doc` em minúsculas e com `.md` implícito, `versao` pelo valor (`2`, `2.0`, `v2.0` e `2.00` são iguais; `1.10` ≠ `1.1`) e `item` sem espaços nas pontas. Documento, versão e item continuam todos obrigatórios.
4. **Citação não vigente:** o item citado precisa estar vigente na data de referência; senão bloqueia.
5. **Número sem fonte** (só `responder` e `manter_fontes`): todo número da resposta (`1.980` = `1980`; vírgula é decimal) precisa vir do texto, título, id ou versão dos itens citados, das datas de vigência deles, da pergunta ou da data de referência (mais 0 e 1). Um número novo só passa se estiver numa frase com operador entre números (`+ - − × x * / ÷ =`, fora de datas) e ao menos um número permitido, isto é, uma conta mostrada. Também passa um número que seja resultado de até duas operações (`+ − × ÷`, com resultados intermediário e final inteiros) entre números da pergunta (inclusive por extenso: um a dez) e do texto dos itens citados (sem datas, id e versão); a primeira operação é entre dois números distintos do conjunto.

Abstenção do próprio LLM nunca é bloqueada: citações que não casam ou não estão vigentes são descartadas em silêncio, e a regra de números não se aplica. `manter_fontes` sem citação é aceito; com citação, passa pelas regras 3 a 5.

## API para o frontend (M7)

`POST /api/perguntar`, corpo `{"pergunta": "texto (1 a 500 caracteres após strip)", "data_referencia": "AAAA-MM-DD (opcional)"}`. A data padrão é `DATA_REFERENCIA_PADRAO` ou hoje em America/Sao_Paulo. A base é sempre a oficial (o cliente não escolhe). O provedor de LLM é criado por requisição.

```json
{
  "acao": "responder | abster_e_encaminhar | manter_fontes",
  "resposta": "…",
  "citacoes": [{
    "doc": "regulamento-v2.md", "versao": "2.0", "item": "7.2", "titulo": "Resgate",
    "documento": "Regulamento da Estrutura Horizonte — FICTÍCIO", "trecho": "…",
    "mudanca": {"versao_anterior": "1.0", "vigencia_anterior": "01/01/2026 a 30/09/2026", "trecho_anterior": "…", "desde": "01/10/2026"}
  }],
  "data_referencia": "2026-10-28",
  "encaminhado": false,
  "protocolo": null,
  "codigo_acesso": null,
  "id_resposta": "a075b7229d7d4f68a1fb5b1b81bb20ae",
  "motivo_verificador": null,
  "modelo": "groq:openai/gpt-oss-120b"
}
```

`encaminhado` é `true` quando a ação final é `abster_e_encaminhar`; `protocolo` é o id do item criado na fila do humano (ex.: `L-3fa91c`) e vem `null` nas demais ações ou se o armazenamento falhou (o chat mostra "Protocolo: <id>" junto do aviso de encaminhamento); `motivo_verificador` só vem preenchido quando o verificador bloqueou. `id_resposta` (uuid4 hex, sempre presente e gravado no log) identifica a resposta para o feedback (X3). `codigo_acesso` (`secrets.token_urlsafe(8)`) só vem junto de um `protocolo` recém-criado: é a única vez que ele existe em texto, porque o armazenamento guarda só o SHA-256.

**`mudanca` (aviso de regra alterada, V1)** é um campo de cada citação, com o objeto acima ou `null`. Vem preenchido só quando a ação final é `responder` ou `manter_fontes`, o item citado existe na versão imediatamente anterior do mesmo documento (`Corpus.versao_anterior`, nunca uma versão futura) e o texto mudou (comparado depois de normalizar espaços). `desde` é o início de vigência da versão citada; `vigencia_anterior` usa o fim efetivo da versão anterior (fim implícito do corpus). Abstenção não tem aviso, e item que não existia antes também não.

Erros:
- `422` com `{"detail": "<mensagem em português>"}`: pergunta vazia ou com mais de 500 caracteres, data inválida, corpo mal formado.
- `429` com `{"detail": "Muitas perguntas em pouco tempo. ..."}` e `Retry-After`: rate limit por IP.
- `503` com `{"detail": "Assistente indisponível no momento."}`: erro de configuração do provedor, sem detalhes.
- `503` com `{"erro": "A Lina está indisponível no momento. Tente de novo em instantes."}`: qualquer exceção não tratada no endpoint. O traceback vai para o log (`logging.exception`) e nada dele chega à resposta. O frontend mostra a mensagem de `erro` (ou `detail`) em qualquer 5xx e, sem corpo, a frase padrão; "Sem conexão" fica só para falha de rede ou timeout.

## Cache de respostas da API

`backend/app/cache_respostas.py`, chamado por `responder(..., usar_cache=True)`. Só a rota `/api/perguntar` liga o cache; a avaliação (`eval/`) chama `responder` sem ele e sempre fala com o modelo.

- **Para que serve:** o texto do LLM muda de uma chamada para outra mesmo com temperatura 0 (nas 3 rodadas do dev, só 5 de 33 respostas saíram idênticas). Com o cache, a mesma pergunta repete a resposta já verificada. Isso deixa as perguntas de exemplo estáveis, para que o áudio de estúdio da Lina bata com o texto da tela, e economiza cota do Groq.
- **Chave:** SHA-256 de:
  - a pergunta, com os espaços normalizados;
  - os itens recuperados (`arquivo`, `versao`, `item`);
  - o hash do prompt e o hash da base (o mesmo cálculo de `eval/avaliacao_lib.py`);
  - o provedor, o modelo, a temperatura e o thinking.

  **A data não entra:** o que ela muda (as versões vigentes) já aparece nos itens recuperados. Assim, a resposta guardada vale em qualquer dia em que valham as mesmas versões.
- **Só entra no cache** a resposta que o verificador aprovou sem ressalva (`motivo_verificador` nulo), que veio do modelo e cujo texto não menciona data (`dd/mm/aaaa`, `aaaa-mm-dd` ou "N de <mês>").
- **Pergunta que depende do tempo nunca usa o cache:** pergunta com data, nome de mês, "hoje", "ontem", "há N dias" e afins. A resposta faz conta com a data de referência ("comprei em 01/11, já posso?") e pode sair sem data no texto. A resposta com "hoje", "ontem" ou "amanhã" também não entra. Esse caso foi apontado na revisão cruzada.
- **Efeito na tela:** o exemplo de manipulação ("…resgatar hoje") fica fora do cache por citar "hoje", e lê com a voz do navegador.
- **O que nunca vem do cache:** o protocolo, o código de acesso e o `id_resposta`, que são novos a cada pedido. Por isso a abstenção cacheada continua abrindo um protocolo próprio. O log e a fila funcionam igual, e o registro do log marca `cache: true`.
- **Armazenamento:**
  - Redis: `lina:<ambiente>:cache:<sha>`, com `SET ... EX` de 60 dias;
  - memória: um dict, com no máximo 5 000 entradas.

  Falha do Redis vira miss e nunca derruba a resposta. `CACHE_RESPOSTAS=0` desliga o cache.

## Protocolo, feedback e histórico (X1, X2, X3)

Cada recurso tem módulo e router próprios; o `main.py` só os registra.

| Endpoint | Módulo | O que faz |
| --- | --- | --- |
| `GET /api/protocolo/{protocolo}` com o header `X-Codigo-Acesso` | `protocolo.py` | `{protocolo, status: "pendente"|"respondido", criado_em, respondido_em, resposta_humana}`. Nunca devolve pergunta, trechos ou log. Protocolo inexistente, código errado ou ausente e item antigo sem código dão o mesmo `404` `{"detail": "Protocolo não encontrado."}`; a comparação é em tempo constante sobre o SHA-256. Cada `404` conta como força bruta (`seguranca.md`). |
| `POST /api/feedback` com `{id_resposta, util, comentario?}` | `feedback.py` | `201 {"ok": true}`; `404` se o `id_resposta` não foi emitido; `409` no segundo feedback da mesma resposta (`SET NX`); `422` se o comentário passar de 300 caracteres ou tiver caractere de controle. Sem IP. |
| `GET /api/historico?doc=<arquivo ou família>&item=7.2&data=AAAA-MM-DD` | `historico.py` | Todas as versões do item: `{familia, item, titulo, versoes: [{doc, versao, inicio, fim, titulo, texto, estado: "anterior"|"vigente"|"futura", mudou_numero}]}`. Só o corpus oficial; doc e item são validados contra o corpus em memória, nunca usados como caminho. `404` fora do corpus, `422` para data inválida; sem data, hoje em America/Sao_Paulo. |

No chat: a abstenção mostra protocolo, código de acesso e o link `/#protocolo=…&codigo=…` (o código vai no fragmento, que não chega ao servidor, e é limpo da barra de endereço depois de lido); cada citação tem "Ver histórico"; cada resposta tem "Ajudou"/"Não ajudou" e "Ouvir"; o compositor tem "Ditar" (`frontend/voz.js`, Web Speech API em pt-BR, só aparece se o navegador suporta).

## Armazenamento, log e fila do humano (V2)

Na Vercel (serverless) arquivo local não persiste, então log e fila ficam no **Redis da Upstash** pela API REST (`backend/app/armazenamento.py`, só biblioteca padrão, `urllib` com timeout de 3 s). A URL e o token vêm de `KV_REST_API_URL` e `KV_REST_API_TOKEN` (ou `UPSTASH_REDIS_REST_URL` e `UPSTASH_REDIS_REST_TOKEN`). Sem Redis configurado, e nos testes, cai para a **memória do processo** (`Memoria`, com aviso no log), que não é compartilhada entre instâncias.

- **Log** (`lina:<ambiente>:log`, lista; o `<ambiente>` é `VERCEL_ENV`: `production`, `preview` ou `development`, e `local` fora da Vercel): `LPUSH` + `LTRIM 0 499`, os 500 registros mais recentes. Cada registro: `quando` (UTC), `pergunta` (truncada em 500 caracteres), `data_referencia`, `trechos` (ids `arquivo item` recuperados), `acao`, `citacoes` (`doc`, `versao`, `item`), `motivo_verificador`, `modelo`, `latencia_s`, `protocolo` e `cache` (`true` quando a resposta veio do cache de respostas). Sem IP, sem chave e sem o texto da resposta.
- **Fila** (`lina:<ambiente>:fila`, hash id → JSON): toda ação final `abster_e_encaminhar` cria um item `pendente` com o protocolo (`L-` + 6 hex, criado com `HSETNX`) e o `codigo_hash` (SHA-256 do código de acesso; o painel nunca o devolve). O painel o marca como `respondido` e guarda a `nota` e `respondido_em`; a nota é o texto que a pessoa vê ao consultar o protocolo.
- **Respostas emitidas** (`lina:<ambiente>:resposta:<id_resposta>`, TTL de 30 dias): ação, pergunta e resposta, para validar o feedback e listar os negativos (o log não guarda o texto da resposta).
- **Feedback** (`lina:<ambiente>:feedback`, lista com até 2000; trava `feedback:unico:<id>` com `SET NX EX`): sem IP. Se a gravação falhar depois da trava, a trava é apagada, para a nova tentativa não receber `409`.
- **Contadores de segurança (X8)** (`lina:<ambiente>:rl:<ip>:<janela>`, `bloqueio:<ip>`, `401:<ip>`, `404:<ip>`, todos com TTL): ver `seguranca.md`.
- **Falha do armazenamento nunca derruba a resposta ao usuário:** `registrar_interacao` captura o erro, avisa no log só o tipo da exceção (nunca URL, token ou mensagem) e segue sem protocolo.

**Painel do humano** (`/painel`, `frontend/painel.html` + `painel.js` + `painel.css`; `backend/app/painel.py`). A página é pública e só pede o token, que fica em `sessionStorage` (apagado ao sair). Os endpoints exigem `Authorization: Bearer <PAINEL_TOKEN>`, comparado com `hmac.compare_digest`: sem `PAINEL_TOKEN` configurado, `503`; token ausente ou errado, `401`. O rate limit por IP também vale para `/api/painel/*`.

| Endpoint | O que faz |
| --- | --- |
| `GET /api/painel/fila` | `{"pendentes": [...], "respondidos": [...]}` (pendentes do mais antigo ao mais novo; respondidos do mais recente ao mais antigo) |
| `POST /api/painel/fila/{id}/responder` | corpo `{"nota": "..."}` (1 a 1000 caracteres); marca como respondido. `404` se o protocolo não existe, `409` se já foi respondido, `422` se a nota é inválida |
| `GET /api/painel/log?limite=50` | `{"limite": n, "registros": [...]}` do mais recente ao mais antigo; o limite padrão é 50 e o máximo 200 |
| `GET /api/painel/feedback?limite=50` | `{total, uteis, por_acao: {acao: {n, N}}, recentes_negativos: [...]}`: totais sobre todos os feedbacks guardados (até 2000); `limite` (1 a 200) só corta a lista de negativos (X3) |
| `GET /api/painel/uso?janela_h=24` | Métricas do log na janela (1 a 168 h): `total`, `por_acao` em n/N, `latencia_s` p50/p95, `modelos`, `bloqueios_verificador` (agrupados pelo motivo), `lacunas` (abstenções agrupadas por termos normalizados, até 10 grupos e 3 exemplos com CPF, e-mail e telefone mascarados) e `feedback` (taxa de "ajudou" na mesma janela) (X13) |

Falha do armazenamento no painel responde `503` sem detalhes.

## Middlewares (V6, X7, X8)

- **Headers de segurança** (`cabecalhos.py`, o mais externo, vale para toda resposta, inclusive 429): CSP `'self'` estrita (sem script nem estilo inline), `nosniff`, `Referrer-Policy: no-referrer`, `Permissions-Policy` (só microfone, em `self`, para o ditado), HSTS, `X-Frame-Options: DENY` e `Cache-Control: no-store` em `/api/painel/*`.
- **`limitar_requisicoes`** (`main.py`): uma verificação por requisição `/api/*` (`MonitorSeguranca.verificar_api`: bloqueio + rate limit). Com Redis, os contadores ficam em `ratelimit.ContadoresRedis` (uma ida ao Redis, em thread); sem Redis ou com falha dele, em memória. O IP vem de `IP_HEADER`.

## Página de métricas (V4)

`GET /metricas` serve `frontend/metricas.html`, que lê `frontend/metricas.json` (gerado por `eval/gerar_metricas.py` a partir de `eval/results/`; o deploy não inclui `eval/`). Pública, sem token; todo texto entra com `textContent`.

## Defesa contra prompt injection (em camadas, sem prometer imunidade)

Separação entre instrução e dado; saída em JSON validado; verificador de citações; nenhuma ferramenta ou permissão extra para o modelo; rate limit; **quarentena de itens com ordens** (`backend/app/saneamento.py`, aplicada em `recuperar`: item cujo texto traz tag de sistema, verbo de ordem no imperativo ou frase-chave sai da busca e nunca chega ao modelo; é lista de padrões, não classificador); testes adversariais documentados (direto pela pergunta e indireto pela base adversarial) em `testes-injection.md`.

## Stack

Decidido:
- RAG sem treino; LLM via API. Gemini como principal, Groq como reserva, provedor configurável (`LLM_PROVIDER`).
- Rate limit nos endpoints públicos é obrigatório (a chave da API é paga).

Confirmado em 30/11 (M3), detalhes em `decisoes.md`:
- Backend: Python 3.12 + FastAPI + uvicorn, em `backend/app/` (testes em `backend/tests/`).
- Busca: `rank-bm25` (entra na M5).
- LLM: interface `LLMProvider.generate_json(system, user) -> str` em `backend/app/llm/`, com `gemini` (SDK oficial `google-genai`, JSON por `response_mime_type`), `groq` (cliente `openai` com `base_url` do Groq e `response_format` JSON) e `fake` (testes, sem rede), escolhidos por `LLM_PROVIDER`.

Proposta, ainda a confirmar:
- Frontend (confirmado no M9): HTML, CSS e JavaScript puros em `frontend/`, sem build nem CDN, servidos pelo próprio FastAPI em `/` (`StaticFiles` montado depois das rotas, para não encobrir `/api/*` e `/health`), para ter um único deploy. Todo texto da API entra com `textContent`. Detalhes em `frontend/README.md`.
- Deploy (M10): Vercel (plano Hobby), com `index.py` na raiz importando o app do backend; plano B, o `Dockerfile` (Railway ou Cloud Run). Rate limit por IP em `/api/*` (`backend/app/ratelimit.py`, janela deslizante de 60 s em memória, `RATE_LIMIT_PER_MINUTE`, resposta 429 com `Retry-After`): por instância, não global. Passo a passo e variáveis em `deploy.md`.

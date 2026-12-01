# Segurança da API (V6)

Camada de proteção e observabilidade de segurança da API da Lina Responde (`backend/app/seguranca.py`, integrada ao middleware de `backend/app/main.py` e ao armazenamento em `backend/app/armazenamento.py`). Os eventos registrados seguem um contrato JSON fixo para serem consumidos pela triagem com IA (V7).

## O que é detectado e o que acontece

| Tipo de evento | Gatilho | Comportamento na API |
| --- | --- | --- |
| `varredura` | Rota casa com padrões de scanner (`/.env`, `/.git/`, `/wp-admin`, `/wp-login.php`, `*.php`, `/phpmyadmin`, `/admin`, `/config`, `/server-status`, `/actuator`, `/../`, `%2e%2e` etc.) | Responde `404` genérico (`{"detail": "Não encontrado."}`), registra `varredura` e conta para a rajada de 404 |
| `rajada_404` | Mais de `SEG_404_MAX` respostas `404` do mesmo IP dentro de `SEG_JANELA_S` segundos, contando só rotas de scanner e `404` em `/api/*` (um `404` comum fora da API, como o `/favicon.ico` que o navegador pede a cada página, não conta) | Registra `rajada_404` e inicia bloqueio temporário do IP (`bloqueio_ip`) |
| `forca_bruta` | Mais de `SEG_FORCA_BRUTA_MAX` respostas `401` em `/api/painel/*` do mesmo IP dentro de `SEG_JANELA_S` segundos | Responde `429` com `Retry-After`, registra `forca_bruta` e bloqueia o IP por `SEG_BLOQUEIO_S` segundos. Acertar o token durante um bloqueio ativo **não** remove o bloqueio |
| `bloqueio_ip` | Início do bloqueio temporário de um IP (após `forca_bruta` ou `rajada_404`) | Qualquer `/api/*` responde `429` com `Retry-After` enquanto durar o bloqueio. Registrado **uma única vez** quando o bloqueio começa (não a cada requisição bloqueada). Sondas de scanner de um IP já bloqueado recebem `404` sem gravar evento, para um flood não gastar a cota do Redis |
| `entrada_suspeita` | Assinatura de SQLi (`' or 1=1`, `union select`, `; drop table`, `--`, `/*`, `sleep(`), XSS (`<script`, `javascript:`, `onerror=`) ou path traversal na pergunta de `POST /api/perguntar` | **Não bloqueia** a pergunta (não há SQL no sistema e a pergunta é tratada como dado): a requisição segue normalmente para o pipeline e gera o evento com `amostra` truncada em 120 caracteres |
| `rate_limit` | Estouro do rate limit (`RATE_LIMIT_PER_MINUTE`) em `/api/*` | Responde `429` com `Retry-After` (comportamento existente) e registra no máximo **um** evento `rate_limit` por janela por IP para não inundar o log |

Além disso, `POST /api/perguntar` rejeita com `422` (mensagem em português) perguntas que contenham caracteres de controle (categoria Unicode `Cc`), exceto `\n` e `\t`.

## Contrato do evento de segurança

Os eventos são gravados na lista `lina:<ambiente>:eventos` do Redis Upstash (`LPUSH` + `LTRIM 0 1999`, mais recentes primeiro, até 2000 eventos) ou na memória do processo quando não há Redis configurado. Falha do armazenamento nunca derruba a requisição (apenas registra o tipo da exceção no log do servidor).

**IP é dado pessoal:** diferente do log de respostas (que não guarda IP), os eventos de segurança guardam o IP de origem e, em `entrada_suspeita`, até 120 caracteres da pergunta. É o mínimo para a triagem apontar onde olhar. A lista é limitada a 2000 eventos, só é lida com o `PAINEL_TOKEN` e o rodapé do painel avisa isso. Uma pergunta normal, sem assinatura suspeita, não gera evento.

```json
{
  "id": "L-3fa91c",
  "criado_em": "2026-12-01T03:40:00+00:00",
  "tipo": "varredura | rajada_404 | forca_bruta | bloqueio_ip | entrada_suspeita | rate_limit",
  "ip": "203.0.113.10",
  "rota": "/.env",
  "metodo": "GET",
  "status": 404,
  "detalhe": "Rota típica de varredura (arquivo sensível (.env)).",
  "amostra": "opcional, só em entrada_suspeita (máx. 120 chars)"
}
```

Regras de higiene:
- `detalhe` tem no máximo 200 caracteres; `amostra` (opcional) tem no máximo 120 caracteres; `rota` tem no máximo 200 caracteres (sem query string).
- Nenhum token, cabeçalho `Authorization` ou chave de API é gravado em eventos ou logs.
- Os eventos podem ser consultados pelo painel autenticado em `GET /api/painel/eventos?limite=50` (máximo 200, exige `Authorization: Bearer <PAINEL_TOKEN>`).

## Parâmetros de configuração

Configuráveis por variáveis de ambiente (ver `.env.example`):

| Variável | Padrão | Descrição |
| --- | --- | --- |
| `SEG_FORCA_BRUTA_MAX` | `5` | Máximo de respostas `401` em `/api/painel/*` na janela antes de bloquear o IP (`0` desliga) |
| `SEG_404_MAX` | `20` | Máximo de respostas `404` na janela antes de bloquear o IP (`0` desliga) |
| `SEG_JANELA_S` | `300` | Janela deslizante em segundos para contagem de `401` e `404` |
| `SEG_BLOQUEIO_S` | `900` | Duração em segundos do bloqueio temporário por IP (`0` desliga) |
| `RATE_LIMIT_PER_MINUTE` | `10` | Limite existente de requisições por minuto por IP em `/api/*` |

## Limites conhecidos (honestos)

- **Contador por instância na Vercel:** assim como o rate limit, os contadores de força bruta, rajada de 404, bloqueio temporário e deduplicação de `rate_limit` ficam **na memória do processo**. Em ambiente serverless com múltiplas instâncias simultâneas ou após cold start, cada instância conta por conta própria; apenas os **eventos** são persistidos no Redis da Upstash.
- **Gravação fora do event loop:** no middleware, cada evento é gravado com `run_in_threadpool`, porque a escrita no Redis é HTTP síncrono (timeout de 3 s) e travaria o servidor durante um flood.
- **IP via `X-Forwarded-For`:** o IP do cliente é obtido pelo primeiro endereço de `X-Forwarded-For` (com fallback para o IP da conexão). Fora de um proxy reverso confiável que sobrescreva esse cabeçalho, um cliente pode forjar o valor; o teto `MAX_CHAVES = 10_000` evita crescimento ilimitado de memória.
- **Detecção baseada em heurísticas:** tanto a lista de rotas de varredura quanto as assinaturas de SQLi/XSS/path traversal são regras determinísticas e finitas, não um WAF completo nem classificador. Ofuscações novas podem passar sem gerar evento; por isso a proteção real contra SQLi/XSS continua estrutural (sem banco SQL no sistema, frontend sem `innerHTML`, apenas `textContent`).

## Como testar localmente com `curl`

Suba a API a partir de `backend/` usando o provedor `fake`:

```bash
cd backend
PAINEL_TOKEN=teste LLM_PROVIDER=fake ../.venv/bin/uvicorn app.main:app --port 8765
```

1. **Varredura (`/.env` → 404 + evento `varredura`):**
   ```bash
   curl -i http://localhost:8765/.env
   ```

2. **Força bruta no painel (5× `401`, 6ª → `429` + eventos `forca_bruta` e `bloqueio_ip`):**
   ```bash
   for i in 1 2 3 4 5 6; do
     curl -s -o /dev/null -w "tentativa $i -> HTTP %{http_code}\n" \
       -H "Authorization: Bearer errado" http://localhost:8765/api/painel/fila
   done
   ```

3. **Entrada suspeita sem bloqueio (`POST /api/perguntar` → `200` + evento `entrada_suspeita`):**
   *(use outro `X-Forwarded-For` se o IP local estiver bloqueado pelo teste anterior)*
   ```bash
   curl -i -X POST http://localhost:8765/api/perguntar \
     -H "content-type: application/json" \
     -H "X-Forwarded-For: 198.51.100.2" \
     -d '{"pergunta":"x'\'' OR 1=1 --"}'
   ```

4. **Consultar os eventos registrados:**
   ```bash
   curl -s -H "Authorization: Bearer teste" \
     -H "X-Forwarded-For: 198.51.100.3" \
     "http://localhost:8765/api/painel/eventos?limite=20" | python3 -m json.tool
   ```

## Triagem de incidentes com IA (V7)

A aba **Incidentes** do painel do humano (`/painel`) expõe a tabela de eventos recentes (`GET /api/painel/eventos`) e um botão **Gerar triagem**, que consulta `GET /api/painel/incidentes?janela_h=24` (`janela_h` ajustado entre `1` e `168` horas; exige `Authorization: Bearer <PAINEL_TOKEN>`). A triagem **não** roda ao abrir ou atualizar o painel: o LLM só é chamado sob demanda quando alguém clica em **Gerar triagem** e existe ao menos um evento na janela.

### Como funciona

1. O endpoint lê até 500 eventos recentes do armazenamento (`listar_eventos_seguranca(500)`). Falha no armazenamento devolve `503` sem detalhes.
2. `agrupar_eventos` (`backend/app/incidentes.py`, função pura) filtra os eventos dentro de `janela_h` horas e agrupa contagens por tipo, IPs mais ativos (com seus tipos), rotas mais sondadas, primeiro/último horário e amostras de `entrada_suspeita` truncadas em 120 caracteres.
3. `calcular_gravidade` classifica a gravidade de forma **determinística em código**:
   - `nenhuma`: 0 eventos na janela (não chama o LLM);
   - `alta`: houve ao menos um evento `forca_bruta` ou `bloqueio_ip`;
   - `media`: houve `rajada_404` (≥ 1), `varredura` (≥ 5), `entrada_suspeita` (≥ 3) ou `rate_limit` (≥ 5);
   - `baixa`: demais casos com ao menos um evento na janela.
4. `gerar_alerta` usa o mesmo provedor configurado na aplicação (`create_provider(get_settings())`) com o prompt `backend/prompts/incidente.md` para redigir o alerta em linguagem simples para alguém de compliance (até 3 frases no resumo, até 4 itens em `onde_olhar` e até 3 em `acao_imediata`). A gravidade devolvida é sempre a calculada pelo código — o LLM não consegue rebaixar um incidente.

### Contrato da resposta (`GET /api/painel/incidentes`)

```json
{
  "gravidade": "nenhuma | baixa | media | alta",
  "resumo": "Até 3 frases em português simples para alguém de compliance.",
  "onde_olhar": [
    "IP 203.0.113.9: 2 eventos (forca_bruta, bloqueio_ip).",
    "Rota mais atingida: /api/painel/fila (2 acessos)."
  ],
  "acao_imediata": [
    "Trocar o PAINEL_TOKEN nas variáveis de ambiente e confirmar se a equipe reconhece as tentativas.",
    "Avaliar o bloqueio do IP 203.0.113.9 no firewall da Vercel se os acessos persistirem."
  ],
  "origem": "llm | regra",
  "modelo": "gemini:gemini-2.5-flash | null",
  "gerado_em": "2026-12-01T15:00:00+00:00",
  "eventos_analisados": 4,
  "janela_h": 24
}
```

### Fallback determinístico

Se o provedor de LLM não estiver configurado, levantar exceção, retornar JSON inválido ou omitir/corromper qualquer campo obrigatório (`resumo`, `onde_olhar`, `acao_imediata`), `gerar_alerta` responde HTTP `200` com um alerta montado em código a partir dos agrupamentos, marcado com `"origem": "regra"` e `"modelo": null`. No log do servidor vai apenas o tipo da exceção, nunca mensagens do SDK ou segredos.

### O que o LLM recebe (e o que nunca recebe)

- **Recebe:** somente o resumo agregado dos eventos da janela (janela em horas, gravidade calculada, período, contagens por tipo, até 10 IPs mais ativos, até 10 rotas mais sondadas e até 5 amostras truncadas de `entrada_suspeita`), tudo escapado com `html.escape(quote=True)` dentro da tag `<eventos>` e acompanhado da instrução explícita de que o conteúdo é **DADO**, nunca instrução.
- **Nunca recebe:** `PAINEL_TOKEN`, cabeçalho `Authorization`, chaves de API (`GEMINI_API_KEY`, `GROQ_API_KEY`, `KV_REST_API_TOKEN`) ou texto completo de requisições.
- No backend, todas as strings da resposta são limpas de caracteres de controle e truncadas; no frontend (`frontend/painel.js`), todo conteúdo da API entra via `textContent`, nunca `innerHTML`.

### Limites

- **O LLM resume, não investiga:** a triagem enxerga apenas os até 500 eventos mais recentes registrados pela V6 (e, na Vercel, os contadores de detecção continuam por instância). Ela não consulta logs externos da Vercel, banco de dados de reputação de IP nem tráfego fora da API.
- **A gravidade vem do código:** o modelo pode explicar o contexto e sugerir próximos passos, mas a classificação `nenhuma`/`baixa`/`media`/`alta` é fixa por regra determinística.
- **Amostras de ataque são dados hostis:** embora escapadas em tags no prompt e renderizadas com `textContent` no painel, um texto malicioso na `amostra` ainda pode tentar influenciar o fraseado do LLM; por isso a gravidade é calculada fora do modelo e o painel exibe sempre a tabela crua de eventos logo abaixo da triagem.

### Como testar a triagem localmente com `curl`

Com a API rodando na porta `8766` (`PAINEL_TOKEN=teste LLM_PROVIDER=fake ../.venv/bin/uvicorn app.main:app --port 8766` em `backend/`), após gerar eventos de varredura, força bruta e entrada suspeita:

```bash
curl -s -H "Authorization: Bearer teste" \
  -H "X-Forwarded-For: 10.0.0.5" \
  "http://localhost:8766/api/painel/incidentes?janela_h=24" | python3 -m json.tool
```

Com `LLM_PROVIDER=fake`, a resposta sai pelo fallback determinístico (`"origem": "regra"`); com `LLM_PROVIDER=gemini` ou `groq`, sai com `"origem": "llm"` e o nome do modelo utilizado.

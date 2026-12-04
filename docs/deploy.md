# Deploy

O deploy é na **Vercel (plano Hobby)**: um único projeto serve a API (`/api/*`), o `/health` e o chat (frontend) a partir do mesmo app FastAPI. Plano B: o `Dockerfile` da raiz, para Railway ou Cloud Run (ver o fim deste arquivo). A escolha e os motivos estão em `decisoes.md`.

## Como a Vercel enxerga o repositório

| Arquivo (raiz) | Para que serve |
| --- | --- |
| `index.py` | Ponto de entrada: acrescenta `backend/` ao caminho e importa `app` de `backend/app/main.py` (a Vercel procura uma variável `app`). Não duplica código. |
| `requirements.txt` | Dependências de execução (as de `backend/pyproject.toml`, sem as de dev e sem o uvicorn). Um teste confere que as duas listas batem. |
| `.python-version` | Python 3.12. |
| `vercel.json` | `includeFiles` (backend/app, backend/prompts, frontend, data/docs), `excludeFiles` (gabarito, cenários, adversarial, eval, docs, testes) e `maxDuration` de 60 s. |
| `.vercelignore` | Segredos (`.env*`), `/eval/`, `/docs/`, `/data/gabarito/`, `/data/cenarios/`, `/data/adversarial/` e arquivos de trabalho não são enviados. Sintaxe do gitignore: as pastas da raiz levam `/` no começo, porque `docs/` sem âncora também ignora `data/docs/` (erro real da primeira Preview: `FileNotFoundError ... /var/task/data/docs`). |

Os caminhos do código (`data/docs`, `frontend`, `backend/prompts`) são relativos à raiz do repositório e continuam valendo dentro da função. O corpus usado é só o `oficial` (`data/docs/`); `data/gabarito/` nunca entra no pacote.

## Passo a passo

1. Entrar em [vercel.com](https://vercel.com) com a conta do GitHub (plano **Hobby**, sem cartão).
2. **Add New → Project** e importar o repositório `Edupizzol/lina-responde` (branch `main`).
3. Conferir as configurações detectadas: framework FastAPI (Python), Python 3.12, sem comando de build. Não é preciso mudar nada.
4. Em **Environment Variables**, cadastrar:

| Variável | Valor | Observação |
| --- | --- | --- |
| `LLM_PROVIDER` | `groq` | principal |
| `LLM_MODEL` | `openai/gpt-oss-120b` | |
| `LLM_TEMPERATURE` | `0` | |
| `LLM_THINKING` | `low` | só o Gemini usa |
| `LLM_TIMEOUT_S` | `20` | |
| `RATE_LIMIT_PER_MINUTE` | `10` | por IP, por instância (ver abaixo) |
| `LLM_FALLBACK_PROVIDER` | `gemini` | reserva |
| `LLM_FALLBACK_MODEL` | `gemini-3.8-flash` | |
| `GROQ_API_KEY` | (a chave) | **SEGREDO**: marcar como **Sensitive** |
| `GEMINI_API_KEY` | (a chave) | **SEGREDO**: marcar como **Sensitive** |
| `PAINEL_TOKEN` | (valor aleatório, ex.: `python -c "import secrets; print(secrets.token_urlsafe(32))"`) | **SEGREDO**: Sensitive; senha do painel em `/painel`. Production e Preview, todas as branches |
| `KV_REST_API_URL`, `KV_REST_API_TOKEN` | criadas pela integração do Redis (abaixo) | não cadastre à mão; vêm do passo 4b |

   Nunca cole as chaves em arquivo do repositório, em issue, em PR ou em mensagem. Mudar uma variável só vale para os próximos deploys (faça um novo deploy depois de trocar).
   **4b. Redis (Upstash) para o log e a fila do painel:** no projeto, Storage → Create Database → **Upstash for Redis**, plano **Free**, região **US East (iad1)**, nome `lina-redis`, conectado a Production e Preview (ou pelo CLI: `npx vercel@latest integration add upstash/upstash-kv --name lina-redis --billing-plan free --meta primaryRegion=iad1 --meta autoUpgrade=false --meta prodPack=false --environment production --environment preview`, depois de aceitar os termos da Upstash no navegador). A integração cria `KV_URL`, `KV_REST_API_URL`, `KV_REST_API_TOKEN`, `KV_REST_API_READ_ONLY_TOKEN` e `REDIS_URL`. O app usa `KV_REST_API_URL` e `KV_REST_API_TOKEN`. Sem Redis, o log e a fila ficam só na memória de cada instância (o painel aparece vazio e perde tudo): é aceitável para testes, não para produção.
5. **Deploy**.
6. Abrir o link, fazer uma pergunta e rodar o smoke test no link público:

```bash
python eval/smoke_deploy.py --url https://<seu-projeto>.vercel.app --pausa 7
```

   Ele pergunta Q01–Q12 do gabarito (com a data de cada pergunta) e imprime id, ação esperada, ação obtida, citações e latência, e no fim "n/12" ações corretas. A pausa de 7 s respeita o limite de 10 requisições por minuto.

7. Abrir `https://<seu-projeto>.vercel.app/painel` e entrar com o `PAINEL_TOKEN`: pergunte algo fora da base (ex.: "Quanto vou pagar de imposto de renda?") e confira que o item aparece em "Pendentes" com o mesmo protocolo que o chat mostrou.
8. Guardar o link no `README.md` (seção Demo) e o resultado do smoke no PR.

## Limites e cuidados

- **Rate limit é por instância, não global.** O limitador fica em memória no processo (janela deslizante de 60 s por IP, `RATE_LIMIT_PER_MINUTE`). Na Vercel cada instância da função tem o seu contador, e instâncias novas começam zeradas: o limite protege contra rajada de um mesmo cliente na mesma instância, mas **não** é um teto global de custo. Para um teto de verdade, use um alerta de orçamento (abaixo) ou um contador externo.
- **IP do cliente:** vem do primeiro endereço de `X-Forwarded-For` (o servidor fica atrás de proxy). Um cliente pode mandar esse cabeçalho com um valor inventado e, dependendo do proxy, escapar do limite por IP. Outra razão para o alerta de orçamento.
- **Alerta de orçamento:** a chave do Gemini é paga. Crie um alerta de orçamento no Google Cloud do projeto da chave antes de divulgar o link. O Groq está no nível gratuito.
- **Duração:** `maxDuration` de 60 s (o Hobby aceita até 300 s). O cliente do chat desiste em 30 s.
- **Sem estado:** o log de respostas e a fila do humano (V2) precisarão de um armazenamento externo, porque o sistema de arquivos da função não persiste.
- **Frio:** a primeira requisição depois de um tempo parado pode demorar mais (função serverless), sem "servidor dormindo" como no Render.

## Teste local

O caminho mais simples, sem conta, importa o mesmo módulo que a Vercel importa (`index.py`):

```bash
uvicorn index:app --port 8000      # ou: uvicorn app.main:app --app-dir backend --port 8000
```

Confira `GET /`, `GET /health` e um `POST /api/perguntar`. Foi o teste feito no M10: `/`, `/styles.css`, `/app.js` e `/health` respondem 200 e o POST devolve `responder` citando o regulamento 7.2.

Para reproduzir o ambiente da Vercel com `npx vercel@latest dev` é preciso um projeto vinculado (`vercel link`), e o nome do projeto tem de ser minúsculo: a pasta `HacklabGina` tem maiúsculas e o CLI falha com "Project names ... must be lowercase", então use `vercel link --project lina-responde`. Se vincular a pasta a um projeto já criado na interface: `npx vercel@latest link --project lina-responde --yes`; `vercel pull --environment=preview` traz as variáveis para `.vercel/.env.preview.local` (as chaves Sensitive vêm como `[SENSITIVE]`) e `vercel build` reproduz o build da Vercel localmente. Cuidados: (1) `.vercel/`, `.env.local` e `.env*.local` guardam variáveis e token e **nunca** devem ser impressos nem commitados; (2) `link` e `pull` acrescentam `.vercel` e `.env*` ao `.gitignore`, e o `.env*` ignoraria o `.env.example`, então não commite essa mudança (o `.gitignore` do repositório já cobre `.vercel/`); (3) o build deixa na raiz um `pyproject.toml` e um `uv.lock` gerados, que não devem ser commitados.

O `vercel build` local **não** aplica o `.vercelignore` (só o upload do `vercel deploy` aplica), então ele não pega erro nesse arquivo; o teste `test_o_que_o_app_le_em_tempo_de_execucao_chega_a_funcao_na_vercel` (em `backend/tests/test_deploy_config.py`) reproduz o `.vercelignore` e o `includeFiles`/`excludeFiles` e confere que o corpus, o prompt, o frontend e o código chegam à função. Para ler erros de uma Preview: `npx vercel@latest logs --deployment <url>` (o Hobby guarda só os últimos ~30 min) e `npx vercel@latest curl <url>/api/perguntar -- -X POST ...` para chamar a Preview protegida sem desligar a proteção.

O build local mostrou que o ponto de entrada `index.py` é detectado sem configuração extra e que o pacote da função leva `data/docs` (7 arquivos), `backend/app`, `backend/prompts` e `frontend`, sem gabarito, cenários, adversarial, `eval/`, testes nem `.env` (o `excludeFiles` cobre também os arquivos soltos da raiz).

A Preview fica atrás da proteção da Vercel (login): `curl` devolve 302 para o SSO. Teste no navegador logado ou com `npx vercel@latest curl <url>`.

Dois limites vistos na prática: `vercel deploy --temporary` só vale **sem** login, e com login o `--delete-project-after` não está disponível no plano Hobby ("Project expiration is not available for this user"). Por isso não houve deploy temporário de teste; o primeiro deploy real é o do passo a passo acima, e o `smoke_deploy.py` (Q01–Q12) é o teste dele.

## Plano B: Dockerfile (Railway ou Cloud Run)

O `Dockerfile` da raiz gera uma imagem enxuta (Python 3.12, usuário sem privilégios, só `backend/`, `frontend/` e `data/docs/`; o `.dockerignore` deixa fora `.env*`, `eval/`, gabarito, cenários e adversarial). A plataforma define `PORT`; localmente:

```bash
docker build -t lina .
docker run --rm -p 8000:8000 --env-file .env lina
```

Em Railway ou Cloud Run, cadastre as mesmas variáveis da tabela acima (chaves como segredos) e aponte o health check para `/health`. Em um servidor único, o rate limit em memória passa a ser global.

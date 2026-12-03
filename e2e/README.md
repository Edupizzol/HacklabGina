# Testes E2E (Playwright)

Suíte ponta a ponta em Python + Playwright (Chromium) que exercita o chat (`/`), o painel do humano (`/painel`) e a página de métricas (`/metricas`) contra o servidor FastAPI real com provedor fake e armazenamento em memória (sem segredo nem chamada a LLM externo).

## Como rodar localmente

Na raiz do repositório:

```bash
uv venv .venv
uv pip install --python .venv/bin/python -e "backend[dev,e2e]"
.venv/bin/python -m playwright install chromium
.venv/bin/python -m pytest e2e -q
```

Se o sistema já tiver Chromium instalado (por exemplo `/usr/bin/chromium`), é possível apontar direto sem baixar o binário do Playwright:

```bash
PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH=/usr/bin/chromium .venv/bin/python -m pytest e2e -q
```

## O que é coberto

- `test_chat.py`: resposta com citação do item 7.2 e abertura/fechamento do trecho pelo teclado; aviso de mudança em 15/11/2026 ("Antes" e "Agora"); histórico de versões (v2 vigente e v3 futura); abstenção com protocolo, acompanhamento e resposta via API do painel; feedback negativo com comentário listado no painel.
- `test_painel.py`: rejeição de token inválido, login com token válido, resposta a item pendente e carregamento das abas (Pendentes, Respondidos, Últimas respostas, Retornos, Uso e Incidentes).
- `test_metricas.py`: carregamento de `/metricas`, números no formato `n/N` e holdout como "Ainda não executado".
- `test_erros.py`: mensagens claras para `429` (`RATE_LIMIT_PER_MINUTE=1`) e `503` (provedor sem chave configurada).
- `test_seguranca_layout.py`: proteção contra injeção HTML/XSS (`textContent`) e ausência de scroll horizontal em viewport de `390 px`.
- `test_voz.py`: escolha da voz da Lina (Edge, Chrome, Linux só com eSpeak, preferida salva, sem pt), texto preparado para a fala (moeda, porcentagem, data, versão, símbolos e divisão em frases) e botão "Ouvir" com `speechSynthesis` simulado (voz escolhida, "Parar" cancela a fila, seletor, vozes assíncronas, dica do eSpeak e aviso sem voz pt).
- `conftest.py`: verifica automaticamente em todos os cenários que não há erros inesperados no console nem exceções JavaScript não tratadas.

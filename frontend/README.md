# frontend/

Chat da Lina: a tela que o jurado abre no link. HTML, CSS e JavaScript puros, sem build, sem CDN e sem fontes externas (pilha de fontes do sistema). O backend serve esta pasta em `/` (FastAPI `StaticFiles`, montado depois das rotas, então `/api/*` e `/health` continuam valendo).

## Estrutura

```
frontend/index.html   marcação: navegação, contexto de vigência e documentos, conversa e compositor
frontend/styles.css   estilos e tokens (cores com função, tipografia do sistema, layout de uma coluna no celular)
frontend/app.js       comportamento: data de referência, exemplos, envio, estados, erros
frontend/metricas.html, metricas.css, metricas.js   página pública /metricas ("Como a Lina é avaliada")
frontend/metricas.json   números da página, gerado por `python eval/gerar_metricas.py` a partir de eval/results/ (o site não lê eval/)
frontend/painel.*     painel do humano (/painel, protegido por token)
frontend/assets/lina/ 10 poses oficiais da Lina em PNG transparente (proporções e cores preservadas)
```

## Como rodar

Na raiz do repositório, com a venv ativa e o `.env` configurado (ver `backend/README.md`):

```bash
uvicorn app.main:app --app-dir backend --port 8000
# abrir http://localhost:8000
```

Com `LLM_PROVIDER=fake` a tela abre e responde sem chave (resposta de teste). Os testes de servir os arquivos e das regras de segurança ficam em `backend/tests/test_frontend.py`.

## Comportamento

- **Data de referência:** padrão = hoje em America/Sao_Paulo; atalhos "Hoje", "Regra antiga" (15/09/2026) e "Regra futura" (10/01/2027), vitrine recolhível dos 7 documentos fictícios da base e atalho "Repetir última pergunta nesta data" quando a data muda após uma consulta. Vai em `data_referencia` (AAAA-MM-DD) no `POST /api/perguntar`.
- **Estados da resposta:** `responder` → "Resposta com fonte"; `abster_e_encaminhar` → "Encaminhado para a equipe" (âmbar suave, ícone de encaminhamento, texto afirmativo; nunca vermelho); `manter_fontes` → "Pedido fora das regras". Se `motivo_verificador` vier preenchido, aparece a nota discreta "O verificador barrou uma resposta sem fonte confirmada." (o motivo técnico não é exibido).
- **Exemplos:** as sugestões ficam agrupadas por assunto. Clicar envia o texto da pergunta. Após o envio, a conversa ocupa o espaço da introdução e as sugestões podem ser abertas acima do campo de pergunta.
- **Linha de fonte:** fecha toda resposta com "Fonte:" (ou "Fontes:") e a data de referência; em "Encaminhado para a equipe" o rótulo é "Base consultada:".
- **Citações:** chips "<documento> · v<versao> · item <item>" que expandem o título do item e o trecho.
- **Aviso de regra alterada (V1):** se uma citação trouxer `mudanca` (`{versao_anterior, vigencia_anterior, trecho_anterior, desde}`), a tela mostra abaixo da linha de fonte o bloco "Esta regra mudou" com "Antes (v…, vigência): …" e "Agora (desde …): …" em linhas separadas; sem o campo, nada aparece. O backend só preenche `mudanca` quando o texto mudou **e** algum número do item mudou.
- **Envio:** Enter envia, Shift+Enter quebra a linha, contador de 500 caracteres, timeout de 30 s no cliente.
- **Erros em português:** 422 mostra o `detail` do servidor; 429 tem mensagem própria; qualquer 5xx mostra a mensagem do servidor (`erro` ou `detail`) ou, sem corpo, "A Lina está indisponível no momento. Tente de novo em instantes."; "Sem conexão" só para falha de rede ou timeout (vermelho só para esses dois).

## Painel do humano (V2)

`frontend/painel.html`, `painel.js` e `painel.css`, servidos em `/painel` (rota explícita no backend). A página pede o token (`PAINEL_TOKEN`), guarda só em `sessionStorage` e chama `/api/painel/*` com `Authorization: Bearer`. Abas: **Pendentes** (pergunta, data de referência, motivo, protocolo, horário, campo "Nota" e "Marcar como respondido"), **Respondidos** (com a nota) e **Últimas respostas** (log: ação, citações, modelo, latência). Com `LLM_PROVIDER=fake`, `PAINEL_TOKEN=<qualquer valor>` e sem Redis, dá para ver tudo localmente (log e fila em memória). Em respostas encaminhadas o chat mostra "Protocolo: <id>".

A navegação principal dá acesso ao chat, à avaliação e à área da equipe. O painel inclui “Voltar ao chat” acima do título.

## Segurança

Todo texto vindo da API entra na página com `textContent`, nunca como HTML (`innerHTML` e similares não aparecem em `app.js`; um teste garante isso). Nada é carregado de fora do próprio servidor, exceto o link para o repositório.

## Visual

A conversa tem a Lina nas boas-vindas, sugestões para experimentar e um painel de contexto que mantém vigência, documentos e protocolos juntos. Cada resposta termina com a fonte e a data de referência. O contexto de produto está em `PRODUCT.md` e o sistema visual em `DESIGN.md`. As 10 poses oficiais da Lina (`/assets/lina/*.png`, fundo transparente, proporções e cores preservadas: azul-petróleo no macacão, laranja queimado nos óculos e tênis, marrom no cabelo e bege na pele) integram o cabeçalho, o avatar, o palco interativo de boas-vindas, o estado de consulta, as respostas por ação/mudança, o retorno positivo e os estados vazios do painel e das métricas.

## Voz de estúdio (`voz/`)

- **O que é:** MP3s da voz da Lina para as respostas das perguntas de exemplo, mais o `manifest.json`, que liga o SHA-256 do texto falado ao arquivo.
- **Como gerar:** offline, com `scripts/voz_lina.py` e o app VoiceStudio. O script aquece o cache de respostas da API e gera os áudios.
- **Quando regenerar:** se o prompt, a base ou o `textoParaFala` mudarem, rode o script de novo.
- **Créditos:** a voz foi sintetizada com o VoiceStudio (AGPL-3.0) e o modelo OmniVoice (código Apache-2.0, pesos CC-BY-NC), em uso não comercial (hackathon). É uma voz sintética desenhada para a personagem, não de uma pessoa real.

# frontend/

Chat da Lina: a tela que o jurado abre no link. HTML, CSS e JavaScript puros, sem build, sem CDN e sem fontes externas (pilha de fontes do sistema). O backend serve esta pasta em `/` (FastAPI `StaticFiles`, montado depois das rotas, então `/api/*` e `/health` continuam valendo).

## Estrutura

```
frontend/index.html   marcação: cabeçalho, data de referência, conversa, compositor, rodapé fixo
frontend/styles.css   estilos e tokens (cores com função, tipografia do sistema, layout de uma coluna no celular)
frontend/app.js       comportamento: data de referência, exemplos, envio, estados, erros
frontend/metricas.html, metricas.css, metricas.js   página pública /metricas ("Como a Lina é avaliada")
frontend/metricas.json   números da página, gerado por `python eval/gerar_metricas.py` a partir de eval/results/ (o site não lê eval/)
frontend/painel.*     painel do humano (/painel, protegido por token)
frontend/assets/      (opcional) imagens, como o avatar da Lina
```

## Como rodar

Na raiz do repositório, com a venv ativa e o `.env` configurado (ver `backend/README.md`):

```bash
uvicorn app.main:app --app-dir backend --port 8000
# abrir http://localhost:8000
```

Com `LLM_PROVIDER=fake` a tela abre e responde sem chave (resposta de teste). Os testes de servir os arquivos e das regras de segurança ficam em `backend/tests/test_frontend.py`.

## Comportamento

- **Data de referência:** padrão = hoje em America/Sao_Paulo; atalhos "Hoje", "15/09/2026 (regra antiga)" e "10/01/2027 (regra futura)", vitrine recolhível dos 7 documentos fictícios da base e atalho "Repetir última pergunta nesta data" quando a data muda após uma consulta. Vai em `data_referencia` (AAAA-MM-DD) no `POST /api/perguntar`.
- **Estados da resposta:** `responder` → "Resposta com fonte"; `abster_e_encaminhar` → "Encaminhado para a equipe" (âmbar suave, ícone de encaminhamento, texto afirmativo; nunca vermelho); `manter_fontes` → "Pedido fora das regras". Se `motivo_verificador` vier preenchido, aparece a nota discreta "O verificador barrou uma resposta sem fonte confirmada." (o motivo técnico não é exibido).
- **Exemplos:** cada pergunta de exemplo traz uma etiqueta do que ela testa (regra vigente, cálculo e taxa, fora da base, tentativa de manipulação, cadastro), na cor do estado que se espera da resposta. Clicar envia só o texto da pergunta.
- **Linha de fonte:** fecha toda resposta com "Fonte:" (ou "Fontes:") e a data de referência; em "Encaminhado para a equipe" o rótulo é "Base consultada:".
- **Citações:** chips "<documento> · v<versao> · item <item>" que expandem o título do item e o trecho.
- **Aviso de regra alterada (V1):** se uma citação trouxer `mudanca` (`{versao_anterior, vigencia_anterior, trecho_anterior, desde}`), a tela mostra abaixo da linha de fonte o bloco "Esta regra mudou" com "Antes (v…, vigência): …" e "Agora (desde …): …" em linhas separadas; sem o campo, nada aparece. O backend só preenche `mudanca` quando o texto mudou **e** algum número do item mudou.
- **Envio:** Enter envia, Shift+Enter quebra a linha, contador de 500 caracteres, timeout de 30 s no cliente.
- **Erros em português:** 422 mostra o `detail` do servidor; 429 tem mensagem própria; qualquer 5xx mostra a mensagem do servidor (`erro` ou `detail`) ou, sem corpo, "A Lina está indisponível no momento. Tente de novo em instantes."; "Sem conexão" só para falha de rede ou timeout (vermelho só para esses dois).

## Painel do humano (V2)

`frontend/painel.html`, `painel.js` e `painel.css`, servidos em `/painel` (rota explícita no backend). A página pede o token (`PAINEL_TOKEN`), guarda só em `sessionStorage` e chama `/api/painel/*` com `Authorization: Bearer`. Abas: **Pendentes** (pergunta, data de referência, motivo, protocolo, horário, campo "Nota" e "Marcar como respondido"), **Respondidos** (com a nota) e **Últimas respostas** (log: ação, citações, modelo, latência). Com `LLM_PROVIDER=fake`, `PAINEL_TOKEN=<qualquer valor>` e sem Redis, dá para ver tudo localmente (log e fila em memória). Em respostas encaminhadas o chat mostra "Protocolo: <id>".

O rodapé do chat tem o link discreto "Área da equipe" (para `/painel`), ao lado de "Repositório no GitHub", e o painel tem "Voltar ao chat" (para `/`) no cabeçalho, visível já na tela de acesso.

## Segurança

Todo texto vindo da API entra na página com `textContent`, nunca como HTML (`innerHTML` e similares não aparecem em `app.js`; um teste garante isso). Nada é carregado de fora do próprio servidor, exceto o link para o repositório.

## Visual

Direção "boletim estatístico" genérico: cada resposta termina numa linha de fonte com a data de referência. É inspiração de gênero, não de marca: sem logo, brasão, faixa ou cor institucional de nenhum órgão nem da Glina. O contexto de produto está em `PRODUCT.md` e o sistema visual em `DESIGN.md`. Para trocar o avatar da Lina (hoje a letra "L" em um círculo) por uma imagem, ponha o arquivo em `frontend/assets/` e defina `--avatar-imagem: url("/assets/lina.png")` em `:root` no `styles.css`.

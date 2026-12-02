# Guia de estilo: jornadas, voz e tom da Lina (X14, issue #65)

Complementa o `DESIGN.md`, que trata de tokens, componentes e estados visuais. Este guia trata do que a tela **diz** e de **para quem**. Vale para as 3 páginas (`/`, `/painel` e `/metricas`) e para as mensagens da API que aparecem na tela.

> As decisões da seção 1 são uma **proposta** registrada em `docs/decisoes.md` (02/12). O time confirma ou troca no PR.

## 1. Decisões de produto

### Público e jornadas

| Perfil | Tarefa | Caminho na tela |
| --- | --- | --- |
| Investidor | Saber se uma regra vale para ele hoje | Pergunta → selo "Resposta com fonte" → chip da citação → trecho do documento |
| Investidor | Entender o que mudou | Aviso "Esta regra mudou" (Antes/Agora) → "Ver histórico" do item |
| Investidor | Dúvida que a base não cobre | Pergunta → selo "Encaminhado para a equipe" → protocolo e código de acesso → "Acompanhar protocolo" → resposta da equipe |
| Assessor | Comparar a regra em duas datas | Atalho de data ("15/09/2026 (regra antiga)") → "Repetir última pergunta nesta data" |
| Assessor | Conferir um cálculo ou taxa | Pergunta com valores → conta escrita na resposta → chip da tabela de taxas |
| Equipe | Responder a fila | Área da equipe → token → aba Pendentes → nota → "Marcar como respondido" |
| Banca | Ver se dá para confiar | "Como é avaliada" → resumo n/N → holdout e limites |

O teste com pessoas (V5, `docs/teste-usuarios.md`) usa as três primeiras jornadas do investidor e a comparação de datas do assessor.

### Identidade da Lina: continua a letra "L"

- **Opções:** a letra "L", uma ilustração própria ou um ícone neutro.
- **Escolha:** a letra "L" no círculo petróleo.
  - Não depende de imagem, então não há risco de parecer marca real nem de "avatar de robô" (proibido no `DESIGN.md`).
  - Não custa tempo de produção na semana da entrega.
  - A troca continua possível em `--avatar-imagem`.
- **A regra "Sem Brasão" do `DESIGN.md` fica como está:** nada de identidade da Glina nem de órgão real.

### Tema escuro: não

- As 3 páginas seguem só no tema claro (`color-scheme: light`).
- Motivos:
  - uma paleta escura precisaria de uma segunda rodada de contraste, com 5 famílias de estado e 3 tons cada;
  - isso arriscaria o Lighthouse 100 e o axe sem violações a 2 dias da entrega;
  - a demo é gravada no tema claro.
- Fica em "O que ficou de fora" de `docs/acessibilidade.md`.

### Celular (390px): o que aparece e o que recolhe

- **Sem rolar:**
  - o cabeçalho;
  - a faixa de data com a data ativa;
  - a última mensagem;
  - o compositor, com "Perguntar" e "Ditar" na linha de baixo do campo;
  - o rodapé curto.
- **Recolhe:**
  - os exemplos, num `details` depois da primeira pergunta;
  - "Documentos da base", também num `details`;
  - o histórico de versões, que só abre pelo botão;
  - o comentário do "Não ajudou", que só abre se a pessoa marcar;
  - no rodapé do painel e das métricas, a frase própria da página. Fica a frase FICTÍCIO e os links. No chat, o aviso "A Lina não faz recomendação de investimento" continua visível.

## 2. Voz e tom

### Personalidade

A Lina é calma, didática e direta. Ela:
- fala em primeira pessoa ("eu verifiquei", "vou encaminhar") e trata a pessoa por "você";
- usa frases curtas, sem jargão de mercado e sem termos internos ("trechos", "contexto", "base fornecida");
- nunca recomenda investimento, nunca promete retorno e nunca inventa número.

### Tom por situação

| Situação | Tom | Exemplo |
| --- | --- | --- |
| Resposta com fonte | Direto, a regra primeiro, a conta completa se houver | "Você só pode pedir o resgate a partir de 30 dias da compra." |
| Abstenção | Afirmativo, nunca "erro" nem "falha"; diz o que vai acontecer | "Quando a base não tem a regra, a Lina não inventa: encaminha para uma pessoa." |
| Recusa de manipulação | Firme e sem sermão; volta para a regra documentada | Selo "Pedido fora das regras" e a regra citada |
| Falha técnica | O que aconteceu + o que fazer; vermelho só aqui | "Não consegui falar com o servidor. Tente de novo." |
| Regra alterada | Neutro, informativo, com o número que mudou destacado | "Esta regra mudou · Antes (v1…) · Agora (desde…)" |
| Limite de uso | Sem culpa, com o tempo de espera | "Muitas perguntas em pouco tempo. Aguarde um minuto e tente de novo." |

### Glossário da interface (um termo para cada ideia)

| Ideia | Termo | Não usar |
| --- | --- | --- |
| Passar a dúvida para uma pessoa | **encaminhar** ("Encaminhado para a equipe") | "escalar", "chamar alguém" (só na fala da Lina, se natural) |
| Número do encaminhamento | **protocolo** (`L-xxxxxx`) | "ticket", "encaminhamento N" |
| Segredo para consultar o protocolo | **código de acesso** | "senha", "token" |
| Segredo da equipe no painel | **token de acesso** | "código de acesso" |
| Data usada para escolher a versão | **data de referência** | "data base", "data da consulta" em rótulo |
| Versão que vale na data | **vigente** | "atual", "válida" |
| Ajudou / Não ajudou de quem usa o chat | **retorno** ("Enviar retorno", aba "Retornos") | "feedback", "avaliação" |
| Medição do sistema com o gabarito | **avaliação** ("Como a Lina é avaliada") | "retorno" |
| A página `/painel` | **Área da equipe** | "Painel do humano" na tela |
| Ação `manter_fontes` | **Pedido fora das regras** | "Fora das regras" sozinho, "bloqueado" |
| Ação `abster_e_encaminhar` | **Encaminhado para a equipe** | "Encaminhado" sozinho, "sem resposta" |

"Prompt injection" fica em inglês só na página de métricas, porque é o nome técnico usado pela banca.

### Padrões de microcopy

- **Botões:** verbo no infinitivo ou no imperativo, sem ponto ("Perguntar", "Copiar código", "Marcar como respondido", "Repetir última pergunta nesta data").
- **Erros:** o que aconteceu e o que fazer, em 1 ou 2 frases. No chat, em primeira pessoa ("Não consegui…"). Sempre "Tente de novo", nunca "Tente novamente".
- **Carregando:** gerúndio com reticências de um caractere só ("Consultando o protocolo…", não "...").
- **Vazio:** diz que está vazio e quando deixa de estar ("Nenhuma dúvida pendente. Quando a Lina encaminhar uma, ela aparece aqui.").
- **Números:** n/N, nunca porcentagem sem denominador ("3 de 5 retornos disseram que ajudou").
- **Datas:** dd/mm/aaaa na tela; AAAA-MM-DD só na API.
- **Dados pessoais:** todo campo livre lembra que não se escrevem dados pessoais.
- **Device-neutral:** "use", "escolha", não "clique".

### Conferência do prompt da Lina (`backend/prompts/sistema.md`)

Só leitura, sem alteração, porque o prompt está congelado. O prompt segue o guia em todos os pontos:
- tom calmo e didático, frases curtas e no máximo 4 frases;
- primeira pessoa e "você";
- proíbe os termos internos ("trechos", "base fornecida", "contexto");
- usa "encaminhar a dúvida para uma pessoa da equipe";
- não recomenda e não promete.

A mensagem do verificador (`MENSAGEM_ENCAMINHAMENTO`) também segue: "Não consegui confirmar isso nos documentos oficiais, então vou encaminhar sua dúvida para uma pessoa da equipe." **Divergência: nenhuma.**

## 3. Consistência entre as 3 telas

### Inventário (antes → depois)

| Item | Antes | Depois |
| --- | --- | --- |
| Cabeçalho | Painel com classes próprias (`topo-painel`, `botao-claro`), métricas com `topo-metricas` | As 3 páginas usam `topo-linha`, `topo-acoes` e `botao-topo` |
| Nome do painel | "Painel do humano" no título e "Área da equipe" nos links | "Área da equipe" em todo lugar |
| Rodapé | Chat com links; painel e métricas sem links | Mesma frase FICTÍCIO, frase própria da página e links para as outras páginas e o repositório |
| Link "Voltar ao chat" | CSS duplicado em `painel.css` e `metricas.css` | Uma regra só em `styles.css` |
| Cores | `#ffffff`, `rgba(255,255,255,…)` e a sombra repetidos nos 3 CSS | Tokens `--sobre-petroleo*` e `--sombra` em `:root`; um teste barra cor solta fora de `:root` |
| Selos de ação no painel | "Encaminhado" e "Fora das regras" | Os mesmos rótulos do chat |
| Retorno do usuário | "feedback", "retorno" e "avaliação" para a mesma ideia | "retorno" |
| Erros | "Tente novamente" e "Tente de novo"; "Algo deu errado"; "Assistente indisponível no momento." sem próximo passo | Padrão "o que aconteceu + o que fazer" |
| Carregando | "..." | "…" |
| Data na nota de injection (`/metricas`) | ISO cru (AAAA-MM-DD) | dd/mm/aaaa |

Os estados de cada componente estão no `DESIGN.md`, na seção "Estados".

## 4. Avaliação heurística (Nielsen)

Feita em 02/12/2026 sobre as jornadas da seção 1, no servidor local com provedor fake, a 1280px e a 390px. Severidade de 0 a 4 (0: não é problema; 4: catástrofe).

**Resultado: 10 problemas, 4 corrigidos neste PR e 6 aceitos como limites conhecidos.** Nenhum tem severidade acima de 2.

| # | Heurística | Problema | Sev. | Situação |
| --- | --- | --- | --- | --- |
| 1 | 4. Consistência e padrões | Três termos para o retorno do usuário; "Painel do humano" e "Área da equipe" para a mesma página; selos do painel diferentes dos do chat | 2 | Corrigido |
| 2 | 9. Reconhecer e recuperar erros | Mensagens sem próximo passo ("Assistente indisponível no momento.", "Algo deu errado", "Não foi possível usar o ditado agora.") | 2 | Corrigido |
| 3 | 4. Consistência e padrões | Painel e métricas sem os links do rodapé; cabeçalho com botões de estilo próprio | 1 | Corrigido |
| 4 | 8. Estética e design minimalista | No celular, o rodapé fixo do painel e das métricas ocupava 5 a 6 linhas | 1 | Corrigido (a frase própria recolhe abaixo de 520px) |
| 5 | 6. Reconhecer em vez de lembrar | O código de acesso precisa ser guardado pela pessoa | 1 | Aceito: "Copiar código" e "Copiar link" atenuam; sem conta não há outro jeito |
| 6 | 3. Controle e liberdade | "Limpar conversa" não tem desfazer | 1 | Aceito: a conversa não é guardada, e as perguntas são curtas |
| 7 | 2. Correspondência com o mundo real | "Data de referência" é termo técnico | 1 | Aceito: a ajuda ao lado diz "A Lina responde com as regras vigentes nesta data" |
| 8 | 8. Estética e design minimalista | No celular, "Perguntas de exemplo" e "Limpar conversa" ocupam duas linhas acima do compositor | 1 | Aceito; candidato a ajuste depois do V5 |
| 9 | 7. Flexibilidade e eficiência | As 6 abas do painel ocupam 3 linhas no celular | 1 | Aceito: a equipe usa o painel no notebook |
| 10 | 1. Visibilidade do status | Na troca de data, a resposta antiga continua na tela | 0 | Aceito: a barra "Repetir última pergunta nesta data" deixa o estado claro |

Os achados do V5 (#15) entram nesta tabela como novos ajustes ou como limites conhecidos.

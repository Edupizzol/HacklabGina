---
name: Lina Responde
description: Assistente de compliance com contexto de vigência, fontes verificáveis e encaminhamento humano.
colors:
  petroleo: "#164e48"
  petroleo-escuro: "#123b36"
  petroleo-medio: "#22635a"
  petroleo-suave: "#e4f0eb"
  petroleo-tint: "#edf6f1"
  ground: "#f4f7f5"
  superficie: "#ffffff"
  superficie-citacao: "#f2f7f4"
  superficie-apoio: "#f8faf8"
  superficie-palco: "#edf5ef"
  tinta: "#182c27"
  tinta-2: "#3b5149"
  tinta-3: "#50645c"
  filete: "#dce6e0"
  filete-forte: "#8fa79a"
  palco-inicio: "#e9f4eb"
  palco-fim: "#d1e7db"
  foco: "#1558b0"
  sobre-petroleo: "#ffffff"
  ok-fundo: "#e4f3ea"
  ok-tinta: "#14532d"
  ok-borda: "#8fc4a5"
  enc-fundo: "#fcefd2"
  enc-tinta: "#5f4100"
  enc-borda: "#e2c274"
  fora-fundo: "#ebeaf6"
  fora-tinta: "#38337a"
  fora-borda: "#b9b5e0"
  info-fundo: "#e3eff7"
  info-tinta: "#0f3d5e"
  info-borda: "#9cc3df"
  erro-fundo: "#fce9e7"
  erro-tinta: "#7f1d16"
  erro-borda: "#eba8a1"
typography:
  title:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "1.625rem"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.01em"
  title-medio:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "1.5rem"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.01em"
  title-celular:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "1.375rem"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.01em"
  subtitulo-secao:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "1.125rem"
    fontWeight: 700
    lineHeight: 1.3
    letterSpacing: "-0.01em"
  avatar:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 700
    lineHeight: 1
  body:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.5
  trecho:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 400
    lineHeight: 1.5
  control:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 600
    lineHeight: 1.4
  fine-print:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "0.75rem"
    fontWeight: 400
    lineHeight: 1.4
rounded:
  canto: "2px"
  sm: "6px"
  md: "8px"
  raio: "14px"
  pill: "999px"
spacing:
  espaco: "clamp(20px, 3vw, 44px)"
  espaco-compacto: "14px"
  sm: "8px"
  medida: "58rem"
components:
  button-primary:
    backgroundColor: "{colors.petroleo}"
    textColor: "{colors.superficie}"
    rounded: "{rounded.md}"
    padding: "0 18px"
    height: "44px"
  button-primary-hover:
    backgroundColor: "{colors.petroleo-escuro}"
  button-primary-disabled:
    backgroundColor: "{colors.petroleo-suave}"
    textColor: "{colors.tinta-3}"
  atalho:
    backgroundColor: "{colors.superficie}"
    textColor: "{colors.tinta}"
    rounded: "{rounded.sm}"
    padding: "0 14px"
    height: "44px"
  atalho-ativo:
    backgroundColor: "{colors.petroleo-suave}"
  exemplo:
    backgroundColor: "{colors.superficie}"
    textColor: "{colors.tinta}"
    rounded: "12px"
    padding: "12px 38px 12px 14px"
    height: "44px"
  citacao-chip:
    backgroundColor: "{colors.superficie-citacao}"
    textColor: "{colors.petroleo-escuro}"
    rounded: "{rounded.pill}"
    padding: "4px 12px"
    height: "36px"
  citacao-chip-aberta:
    backgroundColor: "{colors.petroleo-suave}"
  balao-lina:
    backgroundColor: "{colors.superficie}"
    textColor: "{colors.tinta}"
    rounded: "{rounded.raio}"
    padding: "14px 16px"
  balao-voce:
    backgroundColor: "{colors.petroleo-suave}"
    textColor: "{colors.tinta}"
    rounded: "{rounded.raio}"
    padding: "14px 16px"
  selo-ok:
    backgroundColor: "{colors.ok-fundo}"
    textColor: "{colors.ok-tinta}"
    rounded: "{rounded.pill}"
    padding: "3px 10px 3px 8px"
  selo-encaminhado:
    backgroundColor: "{colors.enc-fundo}"
    textColor: "{colors.enc-tinta}"
    rounded: "{rounded.pill}"
    padding: "3px 10px 3px 8px"
  selo-fora:
    backgroundColor: "{colors.fora-fundo}"
    textColor: "{colors.fora-tinta}"
    rounded: "{rounded.pill}"
    padding: "3px 10px 3px 8px"
  selo-info:
    backgroundColor: "{colors.info-fundo}"
    textColor: "{colors.info-tinta}"
    rounded: "{rounded.pill}"
    padding: "3px 10px 3px 8px"
  selo-erro:
    backgroundColor: "{colors.erro-fundo}"
    textColor: "{colors.erro-tinta}"
    rounded: "{rounded.pill}"
    padding: "3px 10px 3px 8px"
  campo-pergunta:
    backgroundColor: "{colors.superficie}"
    textColor: "{colors.tinta}"
    rounded: "{rounded.md}"
    padding: "10px 12px"
    height: "46px"
  avatar:
    backgroundColor: "{colors.petroleo}"
    textColor: "{colors.superficie}"
    rounded: "50%"
    size: "36px"
---

# Design System: Lina Responde

## Overview

A conversa é o ponto de entrada. A Lina apresenta o cenário nas boas-vindas e as sugestões oferecem perguntas sobre resgate, taxas, cadastro, lacunas da base e proteção das fontes. Data, documentos e protocolos ficam juntos. Cada resposta mostra a referência e os itens usados. O rodapé de todas as telas identifica o cenário fictício.

## Colors

- **Petróleo** (`--petroleo`) é a cor do botão de envio. O tom escuro aparece em títulos, links e na versão ativa do regulamento. O tom suave indica o item selecionado e o balão do visitante.
- **Neutros** (`--ground` e `--superficie`) distinguem o contexto da conversa, os cartões e a navegação. `--tinta`, `--tinta-2` e `--tinta-3` dão hierarquia ao texto.
- **Boas-vindas** usam tons de verde claro e anéis atrás da ilustração. Os tons também aparecem no cartão de acesso da equipe.
- **Contornos** usam `--filete` e `--filete-forte`. O foco visível usa `--foco` com 3px e offset de 2px. Botões preenchidos usam `--sobre-petroleo`.

### Estado (fundo / tinta / borda)
- **Verde, resposta com fonte** (`--ok-*`): selo "Resposta com fonte".
- **Âmbar suave, encaminhado** (`--enc-*`): selo "Encaminhado para a equipe" e a nota de encaminhamento dentro da resposta.
- **Ardósia-violeta, fora das regras** (`--fora-*`): selo "Pedido fora das regras" (ação manter_fontes).
- **Azul informativo** (`--info-*`): selo "Resposta" padrão, validação, limite de uso, aviso "Esta regra mudou".
- **Vermelho, erro** (`--erro-*`): somente rede e servidor indisponível.

### Named Rules
**The Âmbar Não É Erro Rule.** Abstenção e encaminhamento são comportamento correto da Lina e usam âmbar (`--enc-*`). Vermelho nunca marca uma abstenção.

**The Vermelho Só Quebra Rule.** `--erro-*` aparece apenas quando a rede ou o servidor falham Pergunta recusada, fora das regras ou sem evidência não é erro.

**Identidade.** A Lina identifica o assistente. A paleta e a navegação são próprias do projeto.

**The Cor Com Função Rule.** Cada cor de estado vem acompanhada de ícone e rótulo em texto; não se usa cor de estado como decoração.

## Typography

**Display Font:** pilha do sistema (`--fonte`: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, "Noto Sans", sans-serif)
**Body Font:** a mesma pilha. Não há fontes externas nem face de exibição.

**Character:** neutra e administrativa, com `font-variant-numeric: tabular-nums` no corpo para datas, versões e contadores alinharem como em tabela. A hierarquia vem de peso (400, 600, 700) e tamanho, não de família.

### Hierarchy
- **Títulos** usam 1.125rem na marca, 2 a 3.15rem nas páginas de avaliação e equipe e 2.4 a 4.25rem nas boas-vindas do chat. Os indicadores usam 2 a 3rem.
- **Body** (400, 1rem, 1.5): texto da resposta, limitado a `max-width: 65ch`.
- **Trecho** (400, 0.9375rem): texto citado do documento; também o subtítulo do cabeçalho.
- **Control** (400, 0.875rem): atalhos, chips de exemplo, notas, data ativa (600).
- **Label** (600 a 700, 0.8125rem): rótulos, selos, "Fonte:", chips de citação, "Referência: dd/mm/aaaa".
- **Fine print** (400, 0.75rem): aviso FICTÍCIO do rodapé.

### Named Rules
**The Só Sistema Rule.** Nada de webfonts, nem para o título. A pilha `--fonte` é a única família.

Textos de interface usam passos entre 0.75 e 1rem. Títulos e indicadores têm escalas próprias.

## Layout

Uma barra de navegação, uma área rolável e um rodapé ocupam a altura da janela. No chat, o compositor fica visível abaixo da conversa. A área rolável combina a barra lateral de contexto com uma coluna de conversa de até 58rem. Até 800px, o contexto entra no início da rolagem. Até 540px, os atalhos ficam lado a lado, as sugestões usam duas colunas e o compositor abre espaço para o campo exibindo o microfone como ícone com rótulo acessível. A data da consulta aparece no balão do visitante e junto às fontes. Em ponteiros grossos, os controles de resposta ganham alvo de 44px.

## Elevation & Depth

Filetes e tons definem os limites das superfícies. A sombra discreta `--sombra` assenta balões, cartões e o compositor.

## Shapes

O palco de boas-vindas usa 24px de raio, os cartões de mensagem usam `--raio` (14px), as sugestões usam 12px e os campos usam 8px. O balão tem um canto de 2px orientado para quem fala. Selos e citações têm formato de pílula.

## Components

### Buttons
- **Enviar (Perguntar):** petróleo cheio, texto branco, 8px de raio, 44px de altura, padding 0 18px, ícone de seta SVG à direita. Hover: `--petroleo-escuro`. Desabilitado: fundo `--petroleo-suave`, texto `--tinta-3`. Fica no canto inferior direito do compositor.
- **Atalhos de data** indicam Hoje, Regra antiga e Regra futura. O selecionado usa `aria-pressed`, fundo petróleo suave e borda.

### Sugestões e citações

- **Sugestão de pergunta** mostra o assunto, a pergunta completa e uma seta de ação. Após o primeiro envio, a introdução dá lugar à conversa e os exemplos ficam sob “Perguntas de exemplo”, acima do compositor. “Limpar conversa” restaura a introdução.
- **Citação:** pílula (36px) com borda petróleo e chevron SVG que gira ao abrir (`aria-expanded`). Abre o trecho citado logo abaixo, em painel de 8px de raio com título, texto e origem.

### Selo de estado
Pílula com ícone SVG e rótulo: "Resposta com fonte" (verde), "Encaminhado para a equipe" (âmbar), "Pedido fora das regras" (ardósia-violeta), "Resposta" (azul), e para falhas "Sem conexão com o servidor" e "Indisponível" (vermelho). Fica no cabeçalho da resposta.

### Balões, avatar e poses da Lina
Balão da Lina: branco, filete, 16px 18px de padding. Balão do visitante: `--petroleo-suave` com borda `--balao-voce-borda`. O avatar usa o retrato oficial da Lina (`/assets/lina/lina-rosto.png`, PNG transparente com proporções e cores preservadas: azul-petróleo no macacão, laranja queimado nos óculos e tênis, marrom no cabelo e bege na pele) em moldura circular de 40px (32px em telas estreitas). O retrato também identifica as três páginas na navegação. Nas boas-vindas, o palco interativo exibe `lina-ola.png` e alterna suavemente para `lina-explicando`, `lina-cofrinho`, `lina-alerta`, `lina-bracos-cruzados`, `lina-prancheta`, `lina-pensando` ou `lina-comparando` conforme o cenário explorado ou a troca de data; a consulta exibe `lina-pensando`, cada resposta traz a pose correspondente à ação/mudança e o retorno positivo ("Ajudou") celebra com `lina-comemorando`. `/painel` e `/metricas` usam `lina-prancheta` e `lina-comemorando` nos resumos e estados vazios. Entrada e transições usam `--ease-out: cubic-bezier(0.23, 1, 0.32, 1)`, feedback tátil `scale(0.98)` em `:active`, hover restrito a `(hover: hover) and (pointer: fine)` e desligamento completo em `prefers-reduced-motion`.

### Linha de fonte (componente-assinatura)
Fecha toda resposta: filete superior, rótulo "Fonte:" (ou "Fontes:") em 700 (em "Encaminhado para a equipe" o rótulo é "Base consultada:", e sem citação o texto de ausência é "nenhum item encontrado"; nos demais estados, "nenhum item citado"), chips de citação, e "Referência: dd/mm/aaaa" alinhado à direita. Quando a busca não encontra fonte, a linha registra isso.

### Notas e antes/agora
Nota âmbar com ícone para o encaminhamento; nota discreta sem moldura para observações secundárias. O aviso "Esta regra mudou" (V1) aparece por citação, abaixo da linha de fonte: bloco azul informativo discreto, título em 700 com o item em peso normal e uma linha "Antes (v…, vigência): trecho · Agora (desde data): trecho" com os rótulos em 700. Só existe quando a citação traz `mudanca`.

### Protocolo, histórico, feedback e voz (X1–X4)
- **Acompanhar protocolo:** o botão no contexto do chat abre o cartão com número do protocolo e código de acesso acima da conversa; o status usa os mesmos selos do painel (âmbar "Aguardando", verde "Respondido pela equipe") e a resposta da equipe vem num bloco verde. Na abstenção, a nota âmbar traz o código de acesso em texto, o link "Acompanhar este protocolo" e os botões "Copiar código" e "Copiar link".
- **Reperguntar na nova data e vitrine da base:** quando a data de referência muda após uma pergunta, uma barra acima do compositor oferece "Repetir última pergunta nesta data" em um clique. Ao lado dos atalhos de data, "Documentos da base (7 fictícios)" resume famílias e vigências do cenário.
- **Histórico de versões e aviso de mudança:** o painel do trecho citado abre imediatamente abaixo da linha de fonte (acima do bloco "Esta regra mudou"), e tanto o aviso de mudança quanto a linha do tempo de versões destacam números alterados em `<mark>`, nunca só por cor.
- **Ações da resposta e limpeza:** faixa tracejada discreta abaixo da linha de fonte com "Ajudou"/"Não ajudou" (`aria-pressed`, ícones SVG monocromáticos) e "Ouvir" à direita; "Não ajudou" abre um campo opcional de 300 caracteres com contador e o aviso "Não escreva dados pessoais". Acima do compositor, "Limpar conversa" restaura o estado inicial ao lado dos exemplos recolhidos.
- **Ditar:** botão de contorno ao lado de "Perguntar". Em telas estreitas, aparece como ícone com rótulo acessível. Só aparece se o navegador suporta a Web Speech API.
- **Voz da leitura ("Ouvir"):** a Lina fala com voz feminina em pt-BR, a mais natural que o navegador oferece (`escolherVoz` em `voz.js`). Ordem: vozes com nome conhecido (Francisca, Thalita, "Natural" do Edge, Google português do Brasil, Luciana, Maria, Fernanda, Vitória, Helena), depois pt-BR online e, por fim, qualquer pt-BR. eSpeak e vozes masculinas vão para o fim. Fala com rate 1.0, pitch 1.05 (no máximo 1.1), volume 1 e `lang` pt-BR. O áudio usa um texto preparado (`textoParaFala`): moeda, porcentagem, data e versão por extenso, sem símbolos soletrados, e uma frase final com a fonte principal ("Fonte: Regulamento, item 7 ponto 2."). O texto exibido não muda. A fala sai em frases de até ~200 caracteres, e "Parar leitura" cancela a fila inteira.
- **Seletor "Voz da Lina":** select discreto no fim do contexto da conversa (no celular, em linha inteira abaixo de "Acompanhar protocolo"). Só aparece com mais de uma voz em português e lista as pt-BR, com a escolhida pré-selecionada. A escolha fica salva no `localStorage`. Com só vozes de baixa qualidade (ex.: eSpeak), `#voz-aviso` mostra uma única vez "Para uma voz mais natural, use o Edge ou o Chrome.". Sem voz em português, a Lina não fala, e o aviso diz o que fazer.
- **Voz de estúdio:** quando o texto falado de uma resposta (o hash SHA-256 de `textoParaFala`) está em `/voz/manifest.json`, o "Ouvir" toca o MP3 pré-gerado (`/voz/<sha256>.mp3`) no lugar da voz do navegador. Isso vale para as perguntas de exemplo, que ficam estáveis pelo cache de respostas.
  - O mesmo botão controla tudo: "Ouvir", "Parar leitura" e `aria-pressed`. Enquanto toca, o botão ganha o `title` "Voz sintética da Lina, gravada em estúdio".
  - Se o arquivo falhar, a leitura cai na voz do navegador. Qualquer outra resposta usa a voz do navegador, como antes.
  - A voz é sintética e desenhada para a Lina, não é de pessoa real.

### Área da equipe (painel)
A tela de acesso combina o formulário de token e a Lina com prancheta. Após entrar, “Atualizar” e “Sair” aparecem abaixo do título. As abas reúnem pendentes, respondidos, últimas respostas, retornos, uso e incidentes. O conteúdo chega a 76rem para acomodar as tabelas. A nota pública da equipe e os estados pendente e respondido usam as mesmas cores do chat.

### Página de métricas

A avaliação pública abre com os principais indicadores em acertos sobre o total, seguida de atalhos para todas as seções. As tabelas incluem a rodada, o modelo e o contexto dos resultados. A página lê `/metricas.json` e insere os textos com `textContent`.

### Campos
Data: 44px, 6px de raio, borda `--filete-forte`, `accent-color` e cursor petróleo. Pergunta: textarea de 1 a 9rem, 8px de raio, limite de 500 caracteres com contador "x/500" (âmbar escuro em negrito no limite). Foco: anel `--foco` global.

### Cabeçalho e rodapé comuns
A navegação branca identifica a Lina à esquerda e indica a página ativa à direita. O rodapé identifica a simulação do Hacklab Glina 2026, explica o escopo da página e oferece o link para o repositório. Em telas estreitas, a navegação principal concentra os destinos do chat.

### Estados
Cada componente que carrega dados tem os estados abaixo. A redação segue `docs/guia-de-estilo.md`: carregando no gerúndio com "…", vazio dizendo quando deixa de estar, erro com o que fazer.

| Componente | Carregando | Vazio | Erro | Outros |
| --- | --- | --- | --- | --- |
| Chat (resposta) | Balão "A Lina está consultando os documentos…" com "Conferindo vigência em dd/mm/aaaa e citações oficiais." | Boas-vindas com perguntas de exemplo | Selo vermelho "Sem conexão com o servidor" ou "Indisponível" (rede e 5xx); azul "Confira sua pergunta" (422) e "Aguarde um pouco" (429) | Abstenção em âmbar, nunca como erro |
| Histórico do item | "Carregando o histórico…" | "Nenhuma versão encontrada." | "Não consegui carregar o histórico deste item. Tente de novo." | "Sem mudança de regra (versão única)." |
| Retorno (Ajudou/Não ajudou) | "Enviando retorno…" | — | "Não consegui enviar seu retorno agora. Tente de novo." | "Obrigado pelo retorno"; `409` quando a resposta já recebeu retorno |
| Acompanhar protocolo | "Consultando o protocolo…" | Campos vazios: "Informe o número do protocolo e o código de acesso." | `404` igual para inexistente e código errado: "Protocolo não encontrado. Confira o número do protocolo e o código de acesso." | Selo âmbar "Aguardando resposta" ou verde "Respondido pela equipe" |
| Área da equipe | "Carregando a área da equipe…", "Atualizando…" | Por aba ("Nenhuma dúvida pendente. Quando a Lina encaminhar uma, ela aparece aqui.") em `.vazio` tracejado | Vermelho em `estado-painel`: "Não consegui carregar a área da equipe. Tente de novo em instantes." | **Sem permissão:** volta ao cartão de acesso com "Token inválido ou expirado. Entre de novo." (`aria-invalid` no campo); `503` sem `PAINEL_TOKEN` mostra a mensagem do servidor |
| Uso e Incidentes | "Carregando o uso…", "Analisando os eventos de segurança…" | "Nenhuma pergunta registrada (janela)." e "Nenhum evento de segurança nas últimas 24 h." | O mesmo do painel | Antes da triagem: "Escolha a janela e use "Gerar triagem" para analisar os eventos." |
| Métricas | "Carregando os números…" | Seção sem rodada: selo azul "Ainda não executado" (holdout), "Ainda não executada" (bateria 2), "Ainda não medida" (estabilidade) | Vermelho: "Não consegui carregar os números agora. Tente de novo em instantes." | — |
| Voz | — | — | Mensagem curta com o que fazer ("Não consegui ligar o microfone. Digite a pergunta ou tente de novo.") | **Sem suporte:** "Ditar" só aparece com a Web Speech API e "Ouvir" só com `speechSynthesis`; sem eles, o botão não existe (nada de botão desabilitado sem explicação) |

### Segurança de renderização
Todo texto vindo da API entra na página com `textContent`, nunca como HTML. Ícones são SVG inline gerados no código; a pergunta do visitante e as respostas nunca são interpolados como marcação.

## Voz e tom

A Lina é calma, didática e direta: primeira pessoa, "você", frases curtas, sem jargão, sem recomendação e sem promessa. A abstenção é afirmativa, e o erro diz o que fazer. O guia completo, com tom por situação, glossário (um termo para cada ideia: encaminhar, protocolo, código de acesso, data de referência, vigente, retorno) e padrões de microcopy, está em `docs/guia-de-estilo.md`.

## Do's and Don'ts

### Do:
- **Do** fechar toda resposta com a linha de fonte e a "Referência: data".
- **Do** usar âmbar (`--enc-*`) para "Encaminhado para a equipe" e escrever a abstenção como acerto, em texto afirmativo.
- **Do** reservar `--erro-*` para erro de rede ou servidor.
- **Do** usar só `--fonte` (pilha do sistema) e manter `tabular-nums`.
- **Do** referenciar cores por variável (`--petroleo`, `--ground`, `--tinta`, `--sobre-petroleo`, `--sombra`, família de estado): cor só se declara em `:root` de `styles.css` (há teste). Manter o par rótulo + ícone em todo selo.
- **Do** escrever a interface pelo `docs/guia-de-estilo.md` (voz e tom, glossário e microcopy).
- **Do** inserir texto da API com `textContent`.
- **Do** manter 44px de alvo nos controles primários e o anel de foco `--foco`.
- **Do** manter o aviso FICTÍCIO visível no rodapé.

### Don't:
- **Don't** usar vermelho, nem tom de alerta forte, para abstenção ou pedido recusado.
- **Don't** usar brasão, logo, faixa ou cor de órgão real (IBGE, Banco Central, gov.br) nem identidade visual da Glina.
- **Don't** carregar webfonts nem trocar a pilha do sistema.
- **Don't** inserir conteúdo da API ou do visitante com `innerHTML`.
- **Don't** usar cor de estado como decoração fora do seu significado.

---
Nota de tokens: as superfícies auxiliares e a borda do balão do visitante estão tokenizadas em `:root` (`--superficie-citacao`, `--superficie-apoio` e `--balao-voce-borda`), assim como o branco sobre o petróleo (`--sobre-petroleo`) e a sombra (`--sombra`). `painel.css` e `metricas.css` não declaram cor. A escala de tipos é de passos curtos em `rem`.

---
name: Lina Responde
description: Chat de uma tela que se lê como boletim estatístico genérico; toda resposta fecha numa linha de fonte com a data de referência.
colors:
  petroleo: "#0e4a5a"
  petroleo-escuro: "#0a3b48"
  petroleo-suave: "#dcebef"
  ground: "#eef2f5"
  superficie: "#ffffff"
  tinta: "#14232b"
  tinta-2: "#425862"
  tinta-3: "#566a74"
  filete: "#cfd9df"
  filete-forte: "#9fb1bb"
  foco: "#1558b0"
  sobre-petroleo: "#ffffff"
  sobre-petroleo-2: "rgba(255, 255, 255, 0.9)"
  sobre-petroleo-borda: "rgba(255, 255, 255, 0.72)"
  sobre-petroleo-hover: "rgba(255, 255, 255, 0.16)"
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
  raio: "10px"
  pill: "999px"
spacing:
  espaco: "16px"
  espaco-compacto: "12px"
  sm: "8px"
  medida: "52rem"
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
  exemplo-chip:
    backgroundColor: "{colors.superficie}"
    textColor: "{colors.petroleo-escuro}"
    rounded: "{rounded.pill}"
    padding: "8px 14px"
    height: "44px"
  citacao-chip:
    backgroundColor: "#f3f8fa"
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

**Creative North Star: "O Boletim de Fonte"**

A tela se lê como um boletim estatístico oficial genérico: sóbria, em grade, com numerais tabulares e filetes finos. Cada resposta fecha numa linha de fonte com a data de referência, e essa linha é a assinatura do sistema. Não existe marca institucional: nenhum brasão, logo, faixa ou cor de órgão real (IBGE, Banco Central, gov.br) nem identidade da Glina. O cenário é fictício e o rodapé diz isso em todas as telas.

A densidade é de ferramenta de trabalho (modo Operate): uma coluna de 52rem, cabeçalho petróleo, faixa de data, conversa rolável, compositor e rodapé fixos. A cor só entra quando carrega significado de estado; o resto é petróleo, cinza-azulado e branco. A abstenção é tratada como acerto, com texto afirmativo e cor âmbar, nunca vermelha.

**Key Characteristics:**
- Cabeçalho petróleo profundo sobre fundo cinza-azulado claro, superfícies brancas com filete de 1px.
- Fonte do sistema apenas, numerais tabulares no corpo inteiro.
- Cinco estados de selo, cada um com cor e ícone SVG próprios; cor nunca é o único sinal (o selo sempre traz rótulo em texto).
- Plano: profundidade por filete e tom, uma única sombra mínima no balão.
- Alvos de toque de 44px nos controles primários (chips de citação com 36px, 44px em ponteiro grosso).

## Colors

Paleta contida: um petróleo de marca, neutros azulados e cinco famílias de estado (fundo, tinta, borda) que existem para dar função à cor.

### Primary
- **Petróleo Profundo** (`--petroleo`): cabeçalho, avatar, botão Perguntar, borda dos chips de exemplo e de citação. É a única cor de marca.
- **Petróleo Escuro** (`--petroleo-escuro`): hover do botão, texto de chips e links, data ativa.
- **Petróleo Suave** (`--petroleo-suave`): fundo do balão do visitante, atalho/chip ativo ou em hover, seleção de texto, botão desabilitado.

### Neutral
- **Ground Cinza-Azulado** (`--ground`): fundo da página.
- **Superfície Branca** (`--superficie`): balões da Lina, faixa de data, compositor, rodapé, campos.
- **Tinta** (`--tinta`): texto principal, quase preto azulado. **Tinta 2** (`--tinta-2`) para rótulos e linha de fonte; **Tinta 3** (`--tinta-3`) para ajuda, contador, placeholder e origem do trecho.
- **Filete** (`--filete`): divisórias e bordas de balão. **Filete Forte** (`--filete-forte`): bordas de campos e botões, fio superior do compositor.
- **Foco Azul** (`--foco`): anel de foco `:focus-visible` de 3px com offset de 2px, em todo elemento interativo.
- **Sobre o Petróleo** (`--sobre-petroleo`, `-2`, `-borda`, `-hover`): texto branco, subtítulo a 90%, contorno a 72% e hover a 16% sobre o cabeçalho e os botões cheios. É o único branco fora de `--superficie`.

### Estado (fundo / tinta / borda)
- **Verde, resposta com fonte** (`--ok-*`): selo "Resposta com fonte".
- **Âmbar suave, encaminhado** (`--enc-*`): selo "Encaminhado para a equipe" e a nota de encaminhamento dentro da resposta.
- **Ardósia-violeta, fora das regras** (`--fora-*`): selo "Pedido fora das regras" (ação manter_fontes).
- **Azul informativo** (`--info-*`): selo "Resposta" padrão, validação, limite de uso, aviso "Esta regra mudou".
- **Vermelho, erro** (`--erro-*`): somente rede e servidor indisponível.

### Named Rules
**The Âmbar Não É Erro Rule.** Abstenção e encaminhamento são comportamento correto da Lina e usam âmbar (`--enc-*`). Vermelho nunca marca uma abstenção.

**The Vermelho Só Quebra Rule.** `--erro-*` aparece apenas quando a rede ou o servidor falham Pergunta recusada, fora das regras ou sem evidência não é erro.

**The Sem Brasão Rule.** O gênero boletim é vocabulário de estrutura (fonte, referência, filetes), não de identidade. Sem logo, brasão, faixa ou cor de IBGE, Banco Central, gov.br ou da Glina.

**The Cor Com Função Rule.** Cada cor de estado vem acompanhada de ícone e rótulo em texto; não se usa cor de estado como decoração.

## Typography

**Display Font:** pilha do sistema (`--fonte`: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, "Noto Sans", sans-serif)
**Body Font:** a mesma pilha. Não há fontes externas nem face de exibição.

**Character:** neutra e administrativa, com `font-variant-numeric: tabular-nums` no corpo para datas, versões e contadores alinharem como em tabela. A hierarquia vem de peso (400, 600, 700) e tamanho, não de família.

### Hierarchy
- **Title** (700, 1.5rem, 1.625rem a partir de 720px, 1.375rem até 520px; line-height 1.2; tracking -0.01em): "Lina Responde" no cabeçalho.
- **Body** (400, 1rem, 1.5): texto da resposta, limitado a `max-width: 65ch`.
- **Trecho** (400, 0.9375rem): texto citado do documento; também o subtítulo do cabeçalho.
- **Control** (400, 0.875rem): atalhos, chips de exemplo, notas, data ativa (600).
- **Label** (600 a 700, 0.8125rem): rótulos, selos, "Fonte:", chips de citação, "Referência: dd/mm/aaaa".
- **Fine print** (400, 0.75rem): aviso FICTÍCIO do rodapé.

### Named Rules
**The Só Sistema Rule.** Nada de webfonts, nem para o título. A pilha `--fonte` é a única família.

**The Passo Curto Rule.** A escala é de passos curtos em rem (0.75, 0.8125, 0.875, 0.9375, 1, 1.5 a 1.625). Novo texto escolhe um desses degraus em vez de inventar tamanho.

## Layout

Uma coluna centralizada com `--medida` (52rem) e gutter lateral `--espaco` (16px; 12px abaixo de 520px). O corpo é uma grade de três linhas (`minmax(0,1fr) auto auto`) em 100dvh: a área rolável (cabeçalho, faixa de data, conversa) ocupa o espaço, o compositor e o rodapé ficam fixos embaixo. Em telas de 720px ou mais a faixa "Data de referência" fica sticky no topo da rolagem. Ritmo vertical em 8, 10, 12, 14, 16 e 20px. Balões da Lina ocupam a largura; o do visitante tem no máximo 85% e alinha à direita. O bloco "antes e agora" usa duas colunas iguais (uma coluna abaixo de 520px). A linha de fonte põe "Referência: data" à direita, e quebra para linha própria em telas estreitas. Em ponteiro grosso a dica de teclado some e os chips de citação sobem para 44px.

## Elevation & Depth

Plano por padrão. A profundidade vem de filetes de 1px e de troca de tom (branco sobre cinza-azulado), não de sombras. A única sombra é a do balão (`box-shadow: 0 1px 2px rgba(20,35,43,0.08)`), quase imperceptível, só para assentar a superfície sobre o fundo.

### Named Rules
**The Filete Antes da Sombra Rule.** Separe com filete (`--filete` ou `--filete-forte`) e tom. Não acrescente novas sombras; a do balão é o teto.

## Shapes

Cantos suaves e consistentes: 6px em campo de data e atalhos, 8px em caixa de texto, botão enviar, notas e trecho, `--raio` (10px) nos balões, pílula (999px) em selos, chips de exemplo e de citação, círculo no avatar. O balão tem um canto de 2px apontando para quem fala (superior esquerdo na Lina, inferior direito no visitante). Bordas sempre de 1px; o anel de foco é a exceção (3px).

## Components

### Buttons
- **Enviar (Perguntar):** petróleo cheio, texto branco, 8px de raio, 44px de altura, padding 0 18px, ícone de seta SVG à direita. Hover: `--petroleo-escuro`. Desabilitado: fundo `--petroleo-suave`, texto `--tinta-3`. Fica no canto inferior direito do compositor.
- **Atalhos de data:** brancos, borda `--filete-forte`, 6px de raio, 44px. Hover e `aria-pressed="true"` usam `--petroleo-suave` com borda `--petroleo`; o pressionado ganha peso 600. Rótulos: "Hoje", "15/09/2026 (regra antiga)", "10/01/2027 (regra futura)".

### Chips
- **Exemplo:** pílula branca com borda petróleo, com uma etiqueta ao lado do texto dizendo o que a pergunta testa (regra vigente, cálculo e taxa, fora da base, tentativa de manipulação, cadastro): pílula de 0.75rem em 600 nas famílias de estado, verde (`--ok-*`) para o que a Lina responde com fonte, âmbar (`--enc-*`) para o que ela encaminha e ardósia-violeta (`--fora-*`) para pedido fora das regras, de modo que a etiqueta antecipa o selo da resposta; texto `--petroleo-escuro`, 44px; hover em `--petroleo-suave`; desabilitado a 55% de opacidade. Depois da primeira pergunta ficam recolhidos num `details` "Perguntas de exemplo" acima do compositor.
- **Citação:** pílula (36px) com borda petróleo e chevron SVG que gira ao abrir (`aria-expanded`). Abre o trecho citado logo abaixo, em painel de 8px de raio com título, texto e origem.

### Selo de estado
Pílula com ícone SVG e rótulo: "Resposta com fonte" (verde), "Encaminhado para a equipe" (âmbar), "Pedido fora das regras" (ardósia-violeta), "Resposta" (azul), e para falhas "Sem conexão com o servidor" e "Indisponível" (vermelho). Fica no cabeçalho da resposta.

### Balões e avatar
Balão da Lina: branco, filete, 14px 16px de padding. Balão do visitante: `--petroleo-suave` com borda `#b7d3db`. Avatar "L" em círculo petróleo de 36px (32px em telas estreitas), com `--avatar-imagem` como ponto de troca por imagem. Entrada com fade e 4px de deslocamento em 180ms; desligada em `prefers-reduced-motion`.

### Linha de fonte (componente-assinatura)
Fecha toda resposta: filete superior, rótulo "Fonte:" (ou "Fontes:") em 700 (em "Encaminhado para a equipe" o rótulo é "Base consultada:", e sem citação o texto de ausência é "nenhum item encontrado"; nos demais estados, "nenhum item citado"), chips de citação, e "Referência: dd/mm/aaaa" alinhado à direita. Sem citação, mostra um texto discreto de ausência de fonte, mas a linha existe. É o que faz a tela ler-se como boletim.

### Notas e antes/agora
Nota âmbar com ícone para o encaminhamento; nota discreta sem moldura para observações secundárias. O aviso "Esta regra mudou" (V1) aparece por citação, abaixo da linha de fonte: bloco azul informativo discreto, título em 700 com o item em peso normal e uma linha "Antes (v…, vigência): trecho · Agora (desde data): trecho" com os rótulos em 700. Só existe quando a citação traz `mudanca`.

### Protocolo, histórico, feedback e voz (X1–X4)
- **Acompanhar protocolo:** botão de contorno no cabeçalho do chat (ao lado do atalho "Como é avaliada") abre um cartão de consulta (protocolo + código de acesso) logo abaixo da faixa de data; o status usa os mesmos selos do painel (âmbar "Aguardando", verde "Respondido pela equipe") e a resposta da equipe vem num bloco verde. Na abstenção, a nota âmbar traz o código de acesso em texto, o link "Acompanhar este protocolo" e os botões "Copiar código" e "Copiar link".
- **Reperguntar na nova data e vitrine da base:** quando a data de referência muda após uma pergunta, uma barra azul discreta oferece "Repetir última pergunta nesta data" em um clique; ao lado dos atalhos de data, "Documentos da base (7 fictícios)" resume famílias e vigências do cenário.
- **Histórico de versões e aviso de mudança:** o painel do trecho citado abre imediatamente abaixo da linha de fonte (acima do bloco "Esta regra mudou"), e tanto o aviso de mudança quanto a linha do tempo de versões destacam números alterados em `<mark>`, nunca só por cor.
- **Ações da resposta e limpeza:** faixa tracejada discreta abaixo da linha de fonte com "Ajudou"/"Não ajudou" (`aria-pressed`, ícones SVG monocromáticos) e "Ouvir" à direita; "Não ajudou" abre um campo opcional de 300 caracteres com contador e o aviso "Não escreva dados pessoais". Acima do compositor, "Limpar conversa" restaura o estado inicial ao lado dos exemplos recolhidos.
- **Ditar:** botão de contorno ao lado de "Perguntar"; abaixo de 520px os dois descem para a linha de baixo do campo. Só aparece se o navegador suporta a Web Speech API.

### Área da equipe (painel)
Página própria (`/painel`, título "Área da equipe") no mesmo sistema do chat, em Operate: cabeçalho petróleo igual ao das outras páginas ("Voltar ao chat" acima do título e botões `botao-topo`), com "Como é avaliada" e, só depois de entrar, "Atualizar" e "Sair", conteúdo mais largo (72rem) porque o log é uma tabela de 8 colunas. Antes do token, um cartão de acesso com um campo de senha. Abas em pílula como os chips (ativa em `--petroleo-suave`, contagem em pílula branca), cartões brancos com filete e a sombra do balão: protocolo em 700, selo "Pendente" (âmbar, a mesma família do encaminhamento) ou "Respondido" (verde), horário à direita, pergunta, linha de data e motivo, e o campo "Nota" com o botão primário "Marcar como respondido". A nota registrada aparece em verde, e um aviso azul junto do campo lembra que a nota será lida pela pessoa que consultar o protocolo. Abas Retornos (taxa de "ajudou" em n/N e cartões dos "não ajudou") e Uso (números grandes em n/N com a frase por extenso, latência p50/p95, modelos, bloqueios e a tabela "Lacunas da base", com seletor de janela). O log é tabela com cabeçalho em 700, selos de ação nas mesmas cores do chat (verde, âmbar, ardósia-violeta), sem quebra de linha nos selos e rolagem horizontal só se faltar largura. Vermelho só para erro de token ou de rede.

### Página de métricas
Página própria e pública (`/metricas`, "Como a Lina é avaliada") no mesmo sistema, em modo Read: cabeçalho petróleo com "Voltar ao chat" acima do título, coluna de 64rem e cinco seções em cartões brancos com filete e a sombra do balão (desenvolvimento, prompt injection, juiz, holdout, limites). Cada seção abre com uma linha de contexto (data da rodada, modelo, temperatura) e traz tabelas com legenda, cabeçalho em 700 e números em `tabular-nums`. Todo número é n/N, nunca porcentagem sem denominador; a única média (linguagem simples) mostra o N. O holdout ainda não executado usa o selo azul informativo "Ainda não executado" (não é abstenção nem erro). A página lê `/metricas.json` e insere tudo com `textContent`; falha de rede mostra a mensagem em `--erro-*`.

### Campos
Data: 44px, 6px de raio, borda `--filete-forte`, `accent-color` e cursor petróleo. Pergunta: textarea de 1 a 9rem, 8px de raio, limite de 500 caracteres com contador "x/500" (âmbar escuro em negrito no limite). Foco: anel `--foco` global.

### Cabeçalho e rodapé comuns
As 3 páginas usam o mesmo cabeçalho (`topo-linha`: título e subtítulo à esquerda, `topo-acoes` com `botao-topo` à direita; "Voltar ao chat" acima do título fora do chat) e o mesmo rodapé: a frase "Cenário FICTÍCIO criado para o Hacklab Glina 2026. Não descreve a Glina nem produtos reais.", uma frase própria da página e os links para as outras páginas, com o repositório por último. Abaixo de 520px a frase própria do painel e das métricas (`.rodape-extra`) recolhe; a do chat (sem recomendação de investimento) fica.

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
- **Don't** adicionar sombras além da do balão, nem bolhas coloridas por remetente, nem avatar de robô.
- **Don't** usar cor de estado como decoração fora do seu significado.

---
Nota de tokens: as superfícies auxiliares e a borda do balão do visitante estão tokenizadas em `:root` (`--superficie-citacao`, `--superficie-apoio` e `--balao-voce-borda`), assim como o branco sobre o petróleo (`--sobre-petroleo*`) e a sombra (`--sombra`). `painel.css` e `metricas.css` não declaram cor. A escala de tipos é de passos curtos em `rem`.

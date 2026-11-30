---
version: 1
slug: "frontend-index-html"
primary_target: "frontend/index.html"
related_targets: []
---

# Chat da Lina (frontend/index.html)

Modo: Operate. Visitante: o jurado do Hacklab, no notebook (e às vezes no celular), que precisa fazer uma pergunta, ver a resposta com fonte e entender que encaminhar é comportamento correto.

## Direction contract

THESIS: uma tela de pergunta e resposta que se lê como boletim estatístico oficial genérico: toda resposta fecha numa linha de fonte com a data de referência. Recusa o chat de bolhas coloridas com avatar de robô e o painel de fintech.

OWN-WORLD: cabeçalho petróleo profundo (#0e4a5a), fundo cinza-azulado claro (#eef2f5), superfícies brancas com filete de 1px, tinta quase preta azulada. Cor só com função: verde = resposta com fonte, âmbar suave = encaminhado para a equipe (nunca vermelho), ardósia-violeta = pedido fora das regras, vermelho apenas para erro de rede ou servidor. Fontes do sistema, numerais tabulares, escala 1.125 a 1.2. Avatar "L" em círculo petróleo. Sem brasão, logo, faixa ou cor institucional de órgão real.

STORY: em segundos o jurado entende que a Lina responde pela versão vigente numa data: escolhe a data (ou um atalho), clica numa pergunta de exemplo, vê o selo de estado e a linha "Fonte: ... Referência: ...", abre o trecho citado e vê que a regra muda com a data. A abstenção aparece como acerto, com texto afirmativo.

FIRST VIEWPORT: faixa petróleo com "Lina Responde" e o subtítulo; logo abaixo a faixa "Data de referência" (input de data, atalhos Hoje / 15/09/2026 (regra antiga) / 10/01/2027 (regra futura), ajuda); depois a conversa, que abre com a Lina em primeira pessoa, avatar e as cinco perguntas de exemplo como chips; compositor fixo embaixo (rótulo, caixa, contador x/500, botão Perguntar à direita) e rodapé fixo com o aviso FICTÍCIO e o link do repositório. A ação principal (Perguntar) fica no canto inferior direito do compositor.

FORM: boletim estatístico (direção atribuída, candidata 5 da lista própria), assinatura = linha de fonte em cada resposta com citações como chips expansíveis. Disciplinas guardadas dos desafiantes recusados: numerais tabulares e filetes, uma linha de conclusão por resposta, alinhamento em grade rigorosa, antes/depois na mesma escala. seed: c4fb5acd5e183d89

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

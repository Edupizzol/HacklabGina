# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack
HTML, CSS e JavaScript puros, sem build, sem CDN e sem fontes externas (pilha de fontes do sistema). Servido pelo próprio FastAPI em "/", com a API em /api/*. Decisão do time, não delegada.

## Users
Primário: o jurado do Hacklab Glina 2026, que abre o link público e testa na hora, no notebook durante a avaliação e às vezes no celular; a demo do pitch é gravada em tela de notebook. Na persona do produto: investidores e assessores com dúvidas sobre as regras da Estrutura Horizonte (cenário FICTÍCIO), que querem resposta em português simples e a fonte da regra.

## Product Purpose
Lina Responde é um assistente de compliance que responde dúvidas usando APENAS os documentos fictícios da base oficial, cita o item de cada resposta e encaminha a uma pessoa o que não tem evidência. Nunca recomenda investimento nem promete retorno. Sucesso: o jurado vê uma resposta correta com fonte clicável, vê a regra mudar com a data de referência, e entende a abstenção como comportamento correto.

## Positioning
Responde pela versão vigente na data de referência (editável pelo usuário), com citação clicável em cada resposta, e trata "não sei, vou chamar alguém" como resposta válida e medida. Um verificador em código barra respostas sem fonte confirmada.

## Operating Context
Um único deploy com três telas: chat da Lina (esta), painel do humano e página pública de métricas. Base documental: regulamento (v1, v2, v3 futura), FAQ, taxas e KYC, todos FICTÍCIOS. Contrato da API: POST /api/perguntar (ver docs/arquitetura.md). Rate limit nos endpoints públicos.

## Capabilities and Constraints
- Pergunta de 1 a 500 caracteres; data de referência opcional (AAAA-MM-DD), padrão hoje em America/Sao_Paulo.
- Ações da resposta: responder, abster_e_encaminhar, manter_fontes; o verificador pode barrar uma resposta (campo motivo_verificador).
- Textos para o usuário em português do Brasil. Todo texto vindo da API entra na tela com textContent, nunca innerHTML.
- Tudo é FICTÍCIO e rotulado; não descreve a Glina nem produtos reais.
- O aviso de regra alterada (campo "mudanca") só chega na V1; a tela reserva o espaço.

## Brand Commitments
Sem logo, nome comercial nem cores da Glina como se fosse produto dela; visual próprio e neutro. Avatar da Lina: círculo com a letra "L", trocável por imagem em frontend/assets/. Persona: Lina, personagem de educação financeira; voz calma, confiável e didática, acolhedora e não infantil; sem cara de banco nem de fintech chamativa.

## Evidence on Hand
Documentos fictícios em data/docs/; contrato de API e verificador documentados em docs/arquitetura.md; resultados de avaliação em eval/results/. Não há logo, depoimentos nem casos reais, e nada disso deve ser inventado.

## Product Principles
1. A fonte vem junto com a resposta: data de referência e citações são o que mais precisa aparecer na tela.
2. Abstenção é comportamento correto, mostrada como tal, nunca como erro.
3. Nunca dar a entender que a Lina recomenda investimento ou promete retorno.
4. Texto da API é dado: nunca vira marcação.
5. O jurado precisa entender a tela em segundos, sem explicação.

## Accessibility & Inclusion
Contraste mínimo AA, foco visível, rótulos em todos os campos, aria-live na área de mensagens e layout de uma coluna em telas estreitas.

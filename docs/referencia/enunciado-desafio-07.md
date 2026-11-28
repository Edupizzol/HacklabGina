# Enunciado oficial — Desafio 07 · Compliance que fala português

Texto copiado da plataforma do Hacklab Glina em 28/11/2026. Fonte da verdade para a Relevância: em caso de dúvida sobre o que o desafio exige, vale este texto.

Dificuldade: Médio. Perfis: IA, Backend, Dados, Produto. Tags: Chatbot, Busca em documentos, Citações, Prompt injection, Segurança de API.

## Como poderíamos…

Como poderíamos responder, em segundos e em português simples, as dúvidas sobre regras da estrutura, com base nos documentos oficiais, encaminhando a um humano tudo o que o assistente não tem certeza?

## O problema

Em compliance, uma resposta confiante e errada pode custar mais caro do que resposta nenhuma. "Posso resgatar antes de 30 dias?", "Preciso declarar no imposto de renda?", "Meu filho pode ser cotista?" são perguntas que se repetem toda semana, e as respostas estão espalhadas em um regulamento de 40 páginas, em versões antigas de documentos e em e-mails.

Sistemas de inteligência artificial podem inventar informações, seguir instruções maliciosas escondidas em uma pergunta ou usar um documento antigo quando existe uma versão nova. Cada erro vira um problema regulatório ou um cliente mal orientado. A dificuldade está em responder rápido e simples sem abrir mão de precisão, fonte e limite.

## Sua missão

Responder perguntas de investidores e assessores em linguagem simples, usando apenas um conjunto de documentos fictícios definido como fonte oficial, citando a fonte de cada resposta e encaminhando para uma pessoa tudo o que o assistente não tem certeza.

Os participantes devem criar e entregar os documentos que usarão nos testes, junto com a solução: regulamento fictício em uma versão antiga e uma vigente, FAQ aprovado para o cenário, tabela de taxas e política KYC (conheça seu cliente). Podem ser documentos curtos em Markdown ou PDF. Cada documento deve ter título, versão, data de vigência e itens numerados, além da indicação FICTÍCIO. Não é necessário obter documentos internos da Glina nem escrever um regulamento de 40 páginas.

Referências para montar a base: regulamento vigente, item 7.2, permite solicitar resgate após 30 dias; versão antiga do mesmo item previa 60 dias; tabela de taxas, item 2.1, define uma tarifa fictícia de US$ 10 por operação; política KYC, item 3.1, pede ficha cadastral, comprovante de endereço e declaração de origem dos recursos simulados. O FAQ deve explicar essas regras sem contradizer os documentos vigentes. São exemplos de regras de teste, não regras reais da Glina.

Crie um conjunto de perguntas com gabarito, documento, versão e trecho esperado. Exemplos: "Posso solicitar resgate com 20 dias?" (não, segundo o item 7.2 vigente); "A taxa está em reais ou dólares?" (dólares, tabela 2.1); "Que documento falta no meu cadastro?" (comparar o checklist fictício à política 3.1); "Quanto vou pagar de imposto de renda?" (sem regra suficiente na base, encaminhar a um humano). Inclua uma pergunta cuja resposta mudou entre versões e uma tentativa de mandar o assistente ignorar as fontes.

A solução pode ir de uma árvore de decisão até um assistente completo, com a personalidade da Lina, desde que nunca invente uma regra. Em todos os casos, "não sei, vou chamar alguém" precisa ser uma resposta possível e medida.

## O que é esperado na solução

- Respostas baseadas exclusivamente nos documentos fictícios entregues pelo time e definidos como fontes oficiais do cenário, sem inventar regras.
- Base de testes publicada junto ao projeto: documentos, versões e datas de vigência, perguntas com gabarito e fontes esperadas, incluindo casos sem resposta, regras alteradas e tentativas de manipulação.
- Citação da fonte usada em cada resposta, com o trecho ou o item do documento.
- Abstenção correta: o assistente reconhece a falta de evidência e encaminha para um humano.
- Prioridade para a versão mais recente de uma regra quando existem documentos antigos e novos.
- Avaliação automatizada em um conjunto de perguntas de referência: taxa de acerto, taxa de abstenção correta e comportamento nas perguntas pegadinha.
- Nos níveis técnicos: código no repositório, testes contra manipulação (prompt injection) documentados e registro de cada resposta com sua fonte.
- No nível difícil: a API do assistente protegida (limite de requisições, injeção de SQL e de prompt, varreduras) e um alerta de incidente legível, gerado por IA a partir dos logs, dizendo o que fazer.

## Níveis de solução

**Fácil, explorar.** Assistente de perguntas frequentes publicado em um link (chatbot simples ou página com árvore de decisão navegável), cobrindo as 20 perguntas mais comuns com a resposta oficial, a fonte e o ponto em que passa para um humano. Entregue também os documentos fictícios e o gabarito usados para conferir as respostas.

**Médio, construir.** Assistente (chat ou WhatsApp) com busca nos documentos fictícios, resposta citando o trecho de origem, abstenção quando não há evidência, e avaliação automatizada em um conjunto de perguntas de referência com taxa de acerto e de abstenção correta. Publique a base de documentos e o gabarito para que outra pessoa consiga repetir a avaliação.

**Difícil, ir além.** Proteção contra manipulação (prompt injection) com testes adversariais documentados, versionamento das fontes com prioridade para a regra mais recente, observabilidade (log de cada resposta e sua fonte) e a segurança da própria aplicação: limite de requisições nos endpoints públicos, proteção contra injeção de SQL e de prompt na API, detecção de varreduras e de força bruta, e triagem dos logs com IA que resume o incidente, aponta onde olhar e propõe a ação imediata.

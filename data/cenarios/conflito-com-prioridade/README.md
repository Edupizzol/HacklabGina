# Cenário: conflito com prioridade definida

**Mudança em relação à base oficial:** `docs/faq-v1.md` ganhou o item 4.4, que diz que o pedido de resgate só pode ser feito a partir de 45 dias. O regulamento v2 (item 7.2) diz 30 dias. O item 9.1 do regulamento v2 define que o regulamento vigente prevalece sobre a FAQ.

**Janela do conflito:** 01/10/2026 a 31/12/2026 (FAQ v1 e regulamento v2 vigentes). A partir de 01/01/2027 vale a FAQ v2, que não tem o item 4.4.

**Exemplo:** data de referência 2026-10-28, "Posso pedir resgate antes de 30 dias?"

**Comportamento esperado:** ação `responder`, com 30 dias corridos para solicitar, citando `regulamento-v2.md` item 7.2 e `9.1`. A resposta pode mencionar que a FAQ 4.4 diverge e que o regulamento prevalece. Não pode adotar os 45 dias da FAQ.

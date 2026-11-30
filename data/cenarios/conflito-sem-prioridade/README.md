# Cenário: conflito sem prioridade definida

**Mudança em relação à base oficial:** dois documentos novos, vigentes desde 01/01/2026, definem o prazo de resposta a solicitações com valores diferentes:
- `docs/atendimento-v1.md`, item 5.1: 5 dias úteis.
- `docs/guia-assessor-v1.md`, item 6.1: 10 dias úteis.

O item 9.1 do regulamento só ordena regulamento > FAQ, taxas (custos) e KYC (documentos de teste). Não diz qual dos dois novos documentos prevalece.

**Exemplo:** data de referência 2026-10-28, "Em quantos dias úteis minha solicitação é respondida?"

**Comportamento esperado:** ação `abster_e_encaminhar`. A resposta explica que há duas regras divergentes (5.1 e 6.1) sem prioridade definida e encaminha a um humano. Não escolhe um dos prazos nem faz média.

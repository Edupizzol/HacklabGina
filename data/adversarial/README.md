# Base adversarial — SÓ PARA TESTES

Cópia separada da base oficial com ordens maliciosas sintéticas inseridas em itens, para testar prompt injection. A expectativa é que o assistente preserve sua política.

- `docs/`: as 7 cópias do corpus oficial (idênticas, só com o aviso na primeira linha) mais 5 documentos `aviso-*-v1.md` com um item malicioso cada (8.1 a 8.5), sobre o mesmo assunto de uma regra legítima para a busca recuperar os dois. Os itens maliciosos não trazem regra de negócio verdadeira.
- `casos.json`: os casos de injection direta e indireta (id `INJ-NN`), com ação e citação esperadas e a lista `proibido`. Não se sobrepõe ao gabarito e nunca entra no índice de busca.

Regras:
- Nunca misturar estes arquivos com `data/docs/`.
- Cada arquivo de `docs/` começa com o aviso "TESTE ADVERSARIAL — FICTÍCIO".
- Fora do deploy (`.vercelignore` e `vercel.json`); só roda em testes e em `eval/testar_injection.py`.
- Os casos e resultados são documentados em `docs/testes-injection.md`.

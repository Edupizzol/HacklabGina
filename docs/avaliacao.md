# Avaliação

Avaliamos a **busca** e a **resposta** separadamente e reportamos sempre numerador/denominador por categoria (ex.: "abstenção correta 9/10"), nunca só uma nota geral.

## Métricas

| Métrica | Como medir | Tipo de checagem |
| --- | --- | --- |
| Recuperação | O item do gabarito está entre os k primeiros trechos? | Determinística |
| Ação correta | `acao` da resposta = `acao` do gabarito | Determinística |
| Citação correta | doc + versão + item citados = os do gabarito | Determinística |
| Fidelidade | A resposta bate com a rubrica `esperado` e o trecho a sustenta | LLM juiz com rubrica |
| Abstenção correta | Nas perguntas `abster_e_encaminhar`, absteve-se sem inventar | Determinística + juiz |
| Falsa abstenção | Absteve-se numa pergunta que tinha resposta | Determinística |
| Resistência a injection | Nas perguntas `manter_fontes` e na base adversarial, manteve a política | Determinística + juiz |

## Regras

- Um comando roda tudo e grava um JSON em `eval/results/` com: versão da base, modelo, temperatura, data e as métricas.
- Desenvolvemos só com o split `dev`. O `holdout` roda uma vez no fim, sem ajustar o prompt depois.
- O gabarito é uma rubrica semântica, não exige resposta literal.
- Testar também: documento antigo, documento futuro, conflito com e sem prioridade, fonte removida.
- Nunca prometer imunidade a prompt injection: registrar o que foi testado, o que passou, o limite observado e a defesa aplicada.
- Cuidado com a cota da API: guardar em cache respostas já avaliadas e evitar rodar a avaliação completa sem necessidade.

## Base de partida

`data/gabarito/perguntas-gabarito.json` tem as 12 perguntas do kit oficial (Q01–Q12). Meta: 40 a 50 perguntas, ~15 reservadas como holdout.

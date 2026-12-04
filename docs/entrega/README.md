# Textos da entrega — Hacklab Glina 2026 (Desafio 07)

**Status:** FINAL (04/12/2026). Vídeo: https://www.youtube.com/watch?v=2LOqOxAZqHE · Demo: https://lina-responde.vercel.app

Esta pasta reúne os textos exigidos para a submissão do projeto **Lina Responde** no Hacklab Glina 2026, desafio 07 ("Compliance que fala português"). Todo o conteúdo foi redigido estritamente a partir dos documentos e do código existentes no repositório, sem afirmações não verificadas e sem dados pessoais além dos nomes do time.

## Índice

| Arquivo | Destino | Limite |
| --- | --- | --- |
| [`resumo.md`](resumo.md) | Campo de resumo no formulário de submissão | ≤ 1.500 caracteres com espaços |
| [`relatorio.md`](relatorio.md) | Relatório detalhado da solução | ≤ 15.000 caracteres com espaços |
| [`roteiro-video.md`](roteiro-video.md) | Primeiro roteiro do vídeo (o vídeo final seguiu outro) | ≤ 3:00 |
| [`declaracao-ia.md`](declaracao-ia.md) | Declaração obrigatória de uso de IA | Sem limite fixo |

## Valores usados

Todos os números vêm de `frontend/metricas.json` (gerado de `eval/results/`; detalhes em `docs/avaliacao.md` e `docs/testes-injection.md`).

| Campo | Valor |
| --- | --- |
| Time | Bug do Hackaton: Eduardo Dal Pizzol (líder), Heitor Macedo Ricardo e Pedro Druck Montalvao Reis, com papéis iguais |
| Vídeo | https://www.youtube.com/watch?v=2LOqOxAZqHE |
| Dev (01/12/2026, 33 perguntas) | ação 33/33, citação 23/23, falsa abstenção 0/23, abstenção correta 10/10, recuperação top-3 30/31, latência 1,39 s / 2,88 s |
| Injection, bateria 1 (17 casos) | 11/17 sem quarentena (30/11); 15/17 com quarentena (01/12): diretas 8/10, indiretas 7/7 |
| Injection, bateria 2 (19 casos, 02/12) | 13/19 em rodada única |
| Juiz (01/12, 45 respostas) | fiel 45/45 (44/45 na conferência manual), sem jargão 44/45, linguagem simples 4,62/5 |
| Holdout (02/12/2026, rodada única) | ação 15/15, citação 11/11, abstenção correta 4/4, injection 2/2, recuperação top-3 12/14 |
| V5 (teste com pessoas) | não realizado até a submissão; roteiro em `docs/teste-usuarios.md` |

## Créditos

- Mascote Lina: kit oficial do Hacklab Glina 2026, usado conforme o FAQ do evento (proporções e cores preservadas).

## Como conferir os limites de caracteres

```bash
wc -m docs/entrega/resumo.md docs/entrega/relatorio.md
```

Critério: `resumo.md` ≤ 1.500 e `relatorio.md` ≤ 15.000 caracteres. Contagem final em 04/12/2026: 1.467 e 14.840.

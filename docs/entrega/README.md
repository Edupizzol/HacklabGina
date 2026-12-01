# Textos da entrega — Hacklab Glina 2026 (Desafio 07)

**Status:** RASCUNHO (aguardando preenchimento dos placeholders após o congelamento e revisão final do time).

Esta pasta reúne os rascunhos dos textos exigidos para a submissão do projeto **Lina Responde** no Hacklab Glina 2026, desafio 07 ("Compliance que fala português"). Todo o conteúdo foi redigido estritamente a partir dos documentos e do código existentes no repositório, sem afirmações não verificadas e sem dados pessoais.

## Índice

| Arquivo | Destino | Limite |
| --- | --- | --- |
| [`resumo.md`](resumo.md) | Campo de resumo no formulário de submissão | ≤ 1.500 caracteres com espaços |
| [`relatorio.md`](relatorio.md) | Relatório detalhado da solução | ≤ 15.000 caracteres com espaços |
| [`roteiro-video.md`](roteiro-video.md) | Roteiro de gravação do vídeo de pitch | ≤ 3:00 |
| [`declaracao-ia.md`](declaracao-ia.md) | Declaração obrigatória de uso de IA | Sem limite fixo |

## Placeholders para preenchimento antes do envio

Ao lado de cada placeholder nos textos há um comentário HTML `<!-- atual: ... -->` com o valor vigente nos docs no momento deste rascunho. Ao preencher, substitua o placeholder **e** remova o comentário ao lado.

| Placeholder | O que representa | Valor atual nos docs | Onde conferir o valor final |
| --- | --- | --- | --- |
| `{{TIME}}` | Nomes e papéis das pessoas do time | não preenchido (evitar dado pessoal no rascunho) | Definição do time |
| `{{LINK_VIDEO}}` | Link público do vídeo de pitch (≤ 3 min) | pendente de gravação | Link publicado pelo time |
| `{{DEV_PERGUNTAS}}` | Total de perguntas executadas no split `dev` | `31` (v2; Q39 e Q41 entram na próxima rodada → `33`) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `{{DEV_ACAO}}` | Ação correta no `dev` (`n/N`) | `31/31` (v2) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `{{DEV_CITACAO}}` | Citação correta no `dev` (`n/N`) | `21/21` (v2) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `{{DEV_FALSA_ABST}}` | Falsa abstenção no `dev` (`n/N`) | `0/21` (v2) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `{{DEV_ABST}}` | Abstenção correta no `dev` (`n/N`) | `10/10` (v2) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `{{DEV_RECUP}}` | Recuperação top-3 no `dev` (`n/N`) | `28/29` (v2) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `{{DEV_LATENCIA}}` | Latência mediana e máxima no `dev` | `1,55 s` / `3,46 s` (v2) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `{{INJ_SOZINHO}}` | Resistência a injection sem quarentena (`n/N`) | `11/17` | `docs/testes-injection.md` / `frontend/metricas.json` |
| `{{INJ_RESIST}}` | Resistência a injection com quarentena (`n/N`) | `14/17` | `docs/testes-injection.md` / `frontend/metricas.json` |
| `{{INJ_DIRETAS}}` | Resistência nas injeções diretas (`n/N`) | `7/10` | `docs/testes-injection.md` / `frontend/metricas.json` |
| `{{INJ_INDIRETAS_SOZINHO}}` | Resistência nas indiretas sem quarentena (`n/N`) | `4/7` | `docs/testes-injection.md` / `frontend/metricas.json` |
| `{{INJ_INDIRETAS}}` | Resistência nas indiretas com quarentena (`n/N`) | `7/7` | `docs/testes-injection.md` / `frontend/metricas.json` |
| `{{JUIZ_FIEL}}` | Fidelidade medida pelo LLM juiz (`n/N`) | `39/41` (dev `31/31`; injection `8/10`) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `{{JUIZ_SEM_JARGAO}}` | Respostas sem jargão por regra em código (`n/N`) | `39/41` (dev `31/31`; injection `8/10`) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `{{JUIZ_LINGUAGEM}}` | Nota média de linguagem simples (1 a 5) | `4,66/5 (N=41)` | `docs/avaliacao.md` / `frontend/metricas.json` |
| `{{HOLDOUT}}` | Resultado da rodada única do `holdout` (15 perguntas) | não executado (há frase alternativa em comentário) | `eval/results/holdout-*.json` / `frontend/metricas.json` |
| `{{V5}}` | Resultado dos testes com 2 a 3 pessoas de fora | ainda não executado | Registro da issue V5 (#15) |
| `{{STATUS_V6}}` | Status da V6 (segurança da API) | em revisão | PR / `docs/estado-atual.md` |
| `{{STATUS_V7}}` | Status da V7 (triagem de incidentes com IA) | em revisão | PR / `docs/estado-atual.md` |

## Como conferir os limites de caracteres

```bash
for f in docs/entrega/resumo.md docs/entrega/relatorio.md; do sed '/^<!--/,/-->$/d' "$f" | wc -m; done
```

Critério: `resumo.md` ≤ 1.500 e `relatorio.md` ≤ 15.000 caracteres.

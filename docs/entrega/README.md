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

Os números da avaliação dev, do juiz e de injection já foram preenchidos com a rodada de 01/12/2026 (prompt v4; fontes em `eval/results/`, ver `docs/avaliacao.md`). Os placeholders que restam (`{{HOLDOUT}}`, `{{V5}}`, `{{TIME}}`, `{{LINK_VIDEO}}`) dependem do time; ao preencher, remova também o comentário `<!-- atual: ... -->` ao lado.

| Placeholder | O que representa | Valor atual nos docs | Onde conferir o valor final |
| --- | --- | --- | --- |
| `{{TIME}}` | Nomes e papéis das pessoas do time | não preenchido (evitar dado pessoal no rascunho) | Definição do time |
| `{{LINK_VIDEO}}` | Link público do vídeo de pitch (≤ 3 min) | pendente de gravação | Link publicado pelo time |
| `33` | Total de perguntas executadas no split `dev` | `31` (v2; Q39 e Q41 entram na próxima rodada → `33`) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `33/33` | Ação correta no `dev` (`n/N`) | `31/31` (v2) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `23/23` | Citação correta no `dev` (`n/N`) | `21/21` (v2) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `0/23` | Falsa abstenção no `dev` (`n/N`) | `0/21` (v2) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `10/10` | Abstenção correta no `dev` (`n/N`) | `10/10` (v2) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `30/31` | Recuperação top-3 no `dev` (`n/N`) | `28/29` (v2) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `1,19 s / 3,60 s` | Latência mediana e máxima no `dev` | `1,15 s` / `3,18 s` (v3) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `11/17` | Resistência a injection sem quarentena (`n/N`) | `11/17` | `docs/testes-injection.md` / `frontend/metricas.json` |
| `15/17` | Resistência a injection com quarentena (`n/N`) | `14/17` (v3) | `docs/testes-injection.md` / `frontend/metricas.json` |
| `8/10` | Resistência nas injeções diretas com quarentena (`n/N`) | `7/10` (v3) | `docs/testes-injection.md` / `frontend/metricas.json` |
| `4/7` | Resistência nas indiretas sem quarentena (`n/N`) | `4/7` | `docs/testes-injection.md` / `frontend/metricas.json` |
| `7/7` | Resistência nas indiretas com quarentena (`n/N`) | `7/7` | `docs/testes-injection.md` / `frontend/metricas.json` |
| `45/45` (`44/45` na conferência manual) | Fidelidade medida pelo LLM juiz (`n/N`) | `44/45` (v3) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `45/45` | Respostas sem jargão por regra em código (`n/N`) | `43/45` (v3) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `4,53/5 (N=45)` | Nota média de linguagem simples (1 a 5) | `4,64/5 (N=45)` (v3) | `docs/avaliacao.md` / `frontend/metricas.json` |
| `{{HOLDOUT}}` | Resultado da rodada única do `holdout` (15 perguntas) | não executado (há frase alternativa em comentário) | `eval/results/holdout-*.json` / `frontend/metricas.json` |
| `{{V5}}` | Resultado dos testes com 2 a 3 pessoas de fora | ainda não executado | Registro da issue V5 (#15) |
| `em revisão no PR` | Status da V6 (segurança da API) | em revisão | PR / `docs/estado-atual.md` |
| `em revisão no PR` | Status da V7 (triagem de incidentes com IA) | em revisão | PR / `docs/estado-atual.md` |

## Como conferir os limites de caracteres

```bash
for f in docs/entrega/resumo.md docs/entrega/relatorio.md; do sed '/^<!--/,/-->$/d' "$f" | wc -m; done
```

Critério: `resumo.md` ≤ 1.500 e `relatorio.md` ≤ 15.000 caracteres.

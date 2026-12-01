# docs/ — documentação viva

Esta pasta é a memória do projeto para humanos e agentes de IA. Cada agente lê o que precisa antes de começar e atualiza o que mudou ao terminar (protocolo em `../AGENTS.md`).

| Arquivo | O que tem | Quando atualizar |
| --- | --- | --- |
| `onboarding.md` | Guia para quem vai continuar o projeto: o que foi feito, setup do zero, contas e chaves (só nomes), Vercel e Redis, avaliação em comandos, onde parou. Também em `onboarding.pdf` e `onboarding.docx` | Ao mudar setup, deploy, contas ou o estado do projeto |
| `estado-atual.md` | Feito, em andamento, próximos passos | Ao fim de toda tarefa |
| `decisoes.md` | Registro de decisões técnicas (mais nova no topo) | Ao tomar uma decisão técnica |
| `uso-de-ia.md` | Onde e como IA foi usada, e o que foi revisado | Ao fim de toda tarefa feita com IA |
| `projeto.md` | Desafio, produto, escopo, critérios e entregáveis | Se o escopo mudar |
| `dominio.md` | Cenário, documentos, regras de negócio, glossário | Se regras ou formato dos dados mudarem |
| `arquitetura.md` | Pipeline, contrato JSON, verificador, stack | Se a arquitetura mudar |
| `deploy.md` | Passo a passo do deploy na Vercel, variáveis de ambiente e plano B | Se o deploy mudar |
| `avaliacao.md` | Métricas, gabarito, como rodar a avaliação | Se métricas ou gabarito mudarem |
| `testes-injection.md` | Testes de prompt injection: casos, resultado real, defesas e limites conhecidos | Ao rodar `eval/testar_injection.py` ou mudar uma defesa |
| `roadmap.md` | Fases, gates e plano por dia | Se o plano mudar |
| `referencia/` | Enunciado e guia oficiais do desafio | Nunca (cópia do material oficial) |

Mais tarde entra aqui também o rascunho do relatório final.

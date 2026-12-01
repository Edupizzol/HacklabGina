# Lina Responde

[![CI](https://github.com/Edupizzol/HacklabGina/actions/workflows/ci.yml/badge.svg)](https://github.com/Edupizzol/HacklabGina/actions/workflows/ci.yml)

> **Vai continuar o projeto? Comece por [docs/onboarding.md](docs/onboarding.md)** (também em [PDF](docs/onboarding.pdf) e [Word](docs/onboarding.docx)).

Assistente de compliance que responde, em português simples, dúvidas de investidores e assessores sobre as regras de uma estrutura de investimento fictícia. Ele usa apenas os documentos oficiais vigentes na data da pergunta, cita o item de cada resposta e encaminha a um humano tudo o que não tem evidência.

Projeto do Hacklab Glina 2026, desafio 07 "Compliance que fala português".

> Todo o cenário é FICTÍCIO: pessoas, documentos, regras, taxas e valores foram inventados para o hackathon e não descrevem a Glina nem nenhum produto real.

## Status

Em desenvolvimento (28/11 a 04/12/2026). Ver [docs/estado-atual.md](docs/estado-atual.md).

## Como funciona

1. A pergunta chega com uma data de referência.
2. Só entram os documentos vigentes nessa data.
3. A busca encontra os itens numerados relevantes.
4. O modelo de linguagem redige a resposta na voz da Lina, citando os itens.
5. Um verificador em código confere as citações; sem citação válida, a resposta vira "não sei, vou chamar alguém" e vai para a fila de um humano.

Detalhes em [docs/arquitetura.md](docs/arquitetura.md).

## Demo

Link público: https://lina-responde.vercel.app

## Estrutura

| Pasta | Conteúdo |
| --- | --- |
| `data/docs/` | Documentos oficiais do cenário (corpus) |
| `data/gabarito/` | Perguntas com gabarito para avaliação |
| `data/adversarial/` | Base adversarial para testes de prompt injection |
| `backend/` | API e pipeline |
| `frontend/` | Chat da Lina, painel do humano, página de métricas |
| `eval/` | Avaliação automatizada |
| `docs/` | Documentação do projeto |

## Documentação

Comece por [docs/README.md](docs/README.md). Agentes de IA: leiam [AGENTS.md](AGENTS.md).

## Licença

[MIT](LICENSE). Os documentos de `data/` partem do kit de exemplos do desafio 07 do Hacklab Glina e são fictícios.

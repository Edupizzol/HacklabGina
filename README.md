# Lina Responde

[![CI](https://github.com/Edupizzol/lina-responde/actions/workflows/ci.yml/badge.svg)](https://github.com/Edupizzol/lina-responde/actions/workflows/ci.yml)

**Demo:** https://lina-responde.vercel.app · **Vídeo:** https://www.youtube.com/watch?v=2LOqOxAZqHE · **Textos da entrega:** [docs/entrega/](docs/entrega/README.md)

> **Vai continuar o projeto? Comece por [docs/onboarding.md](docs/onboarding.md)** (também em [PDF](docs/onboarding.pdf) e [Word](docs/onboarding.docx)).

Assistente de compliance que responde, em português simples, dúvidas de investidores e assessores sobre as regras de uma estrutura de investimento fictícia. Ele usa apenas os documentos oficiais vigentes na data da pergunta, cita o item de cada resposta e encaminha a um humano tudo o que não tem evidência.

Projeto do Hacklab Glina 2026, desafio 07 "Compliance que fala português".

> Todo o cenário é FICTÍCIO: pessoas, documentos, regras, taxas e valores foram inventados para o hackathon e não descrevem a Glina nem nenhum produto real.

## Status

Entregue em 04/12/2026 (desenvolvimento de 28/11 a 04/12/2026). Ver [docs/estado-atual.md](docs/estado-atual.md).

## Como funciona

1. A pergunta chega com uma data de referência.
2. Só entram os documentos vigentes nessa data.
3. A busca encontra os itens numerados relevantes.
4. O modelo de linguagem redige a resposta na voz da Lina, citando os itens.
5. Um verificador em código confere as citações; sem citação válida, a resposta vira "não sei, vou chamar alguém" e vai para a fila de um humano.

Detalhes em [docs/arquitetura.md](docs/arquitetura.md).

## Demo

- Link público: https://lina-responde.vercel.app
- Vídeo: https://www.youtube.com/watch?v=2LOqOxAZqHE

## Como reproduzir

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e "backend[dev]"
cp .env.example .env   # preencha GROQ_API_KEY ou GEMINI_API_KEY
uvicorn app.main:app --app-dir backend --port 8000   # chat em http://localhost:8000
pytest backend -q
python eval/avaliar.py --split dev --sem-reserva --pausa 8
```

Avaliação, juiz e injection: [docs/avaliacao.md](docs/avaliacao.md) e [docs/testes-injection.md](docs/testes-injection.md). Deploy: [docs/deploy.md](docs/deploy.md). Guia completo: [docs/onboarding.md](docs/onboarding.md).

## Testes realizados

Números em n/N, publicados em [/metricas](https://lina-responde.vercel.app/metricas):

- **Unitários** (`pytest backend`) e **E2E** com Playwright (`e2e/`, ver [e2e/README.md](e2e/README.md)), rodando no CI.
- **Avaliação dev** (33 perguntas, 01/12/2026): ação 33/33, citação 23/23, abstenção correta 10/10.
- **Holdout** (15 perguntas, rodada única com o sistema congelado, 02/12/2026): ação 15/15, citação 11/11, abstenção correta 4/4.
- **Prompt injection:** 15/17 com quarentena na bateria 1 e 13/19 na bateria 2, escrita antes de rodar ([docs/testes-injection.md](docs/testes-injection.md)). Isso mede os casos testados, não prova imunidade.
- **LLM juiz:** fidelidade 45/45 (44/45 na conferência manual), linguagem simples 4,62/5 ([docs/avaliacao.md](docs/avaliacao.md)).
- **Acessibilidade:** Lighthouse e axe-core ([docs/acessibilidade.md](docs/acessibilidade.md)).
- **Teste com pessoas de fora (V5):** não realizado até a entrega; roteiro em [docs/teste-usuarios.md](docs/teste-usuarios.md).

## Limitações

Gabarito pequeno e escrito pelo time, dev sobreajustado, rodada única por avaliação, quarentena por lista de padrões e verificador que não confere a verdade semântica completa. Lista completa na seção 6 de [docs/entrega/relatorio.md](docs/entrega/relatorio.md) e na página `/metricas`.

## Fontes

- Documentos FICTÍCIOS do cenário em [`data/docs/`](data/docs/), a partir do kit de exemplos do desafio 07 do Hacklab Glina (enunciado em [docs/referencia/](docs/referencia/)).
- Referência de segurança: OWASP Top 10 for LLM Applications, LLM01:2025 Prompt Injection ([docs/testes-injection.md](docs/testes-injection.md)).

## Dependências

Python 3.12. Dependências de execução com versão fixa (`==`) em [`backend/pyproject.toml`](backend/pyproject.toml) e [`requirements.txt`](requirements.txt), que precisam ser iguais (um teste confere). Motivo de cada uma em [docs/decisoes.md](docs/decisoes.md). O frontend não tem build nem dependências externas.

## Uso de IA

Declaração em [docs/entrega/declaracao-ia.md](docs/entrega/declaracao-ia.md); registro contínuo em [docs/uso-de-ia.md](docs/uso-de-ia.md).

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

## Créditos e licenças

- **Projeto:** licença [MIT](LICENSE). Os documentos de `data/` partem do kit de exemplos do desafio 07 do Hacklab Glina e são fictícios.
- **Mascote Lina:** kit oficial do Hacklab Glina 2026, usado conforme o FAQ do evento (proporções e cores preservadas). As imagens em `frontend/assets/lina/` não estão cobertas pela licença MIT.
- **Fontes tipográficas:** só fontes do sistema do usuário (`system-ui`, Segoe UI, Roboto, Helvetica Neue, Arial, Noto Sans). Nenhuma fonte é baixada nem distribuída com o projeto, então não há licença de fonte a cumprir.

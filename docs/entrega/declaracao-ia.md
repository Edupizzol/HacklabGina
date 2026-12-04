# Declaração de Uso de Inteligência Artificial — Lina Responde

**Projeto:** Lina Responde (Hacklab Glina 2026 · Desafio 07)
**Time responsável:** Bug do Hackaton: Eduardo Dal Pizzol (líder), Heitor Macedo Ricardo e Pedro Druck Montalvao Reis, com papéis iguais em planejamento, desenvolvimento e avaliação.

Esta declaração consolida o registro contínuo mantido em [`docs/uso-de-ia.md`](../uso-de-ia.md). Ferramentas de IA foram utilizadas como apoio de engenharia, documentação e avaliação, **nunca como coautoras**. Todas as decisões de escopo, arquitetura, regras de negócio, critérios de aceitação e revisão final pertencem ao time humano.

---

## 1. Ferramentas de IA usadas no desenvolvimento

| Ferramenta | Papel no desenvolvimento | Exemplos de entregas apoiadas |
| --- | --- | --- |
| **Claude (claude.ai)** | Apoio ao planejamento inicial | Leitura do edital, estruturação do roadmap, rascunho da arquitetura e dos documentos iniciais (`28/11/2026`). |
| **Claude Code** | Apoio à implementação em fatias pequenas por issue | Corpus v3/cenários (M1), rascunho das 36 perguntas adicionais do gabarito (M2), backend FastAPI e provedores (M3), vigência (M4), busca BM25 (M5), geração e resiliência (M6), verificador e API (M7), avaliação e cache (M8), chat web com conferência visual via skill `impeccable` (M9), deploy Vercel e rate limit (M10), aviso de regra alterada (V1), Redis/painel (V2), base adversarial e testes de injection (V3), LLM juiz e página `/metricas` (V4). |
| **Antigravity (Gemini)** | Apoio à redação de documentação de entrega e à interface | Rascunhos em `docs/entrega/` (E1), segurança da API (V6), triagem de incidentes (V7) e refinamento de UI/UX. |
| **Copilot CLI e Codex** | Revisão cruzada e apoio pontual | CI e headers de segurança (X6, X7), revisão cruzada de PRs e redesign das telas. |

---

## 2. Modelos de LLM usados no produto e na avaliação (tempo de execução)

Além das ferramentas de desenvolvimento acima, o próprio produto e sua suíte de avaliação chamam modelos via API (sem treinamento próprio; temperatura `0` registrada nos resultados):

- **Geração principal em produção e avaliação:** `groq:openai/gpt-oss-120b`.
- **Modelo reserva em produção:** `gemini:gemini-3.8-flash` (usado apenas como fallback em erros transitórios; desligado na avaliação de holdout).
- **LLM juiz na avaliação (`eval/juiz.py`):** `groq:openai/gpt-oss-20b` (escolhido por ser distinto do modelo gerador, evitando autoavaliação).

---

## 3. O que o time humano decidiu, escreveu e revisou

O desenvolvimento seguiu um fluxo de issues pequenas (M1–M10, V1–V4, E1) com documentação viva em `docs/decisoes.md` e `docs/uso-de-ia.md`. Especificamente, coube ao time humano:

- **Definição de produto e escopo:** escolha do desafio 07, nível-alvo (Médio completo + itens selecionados do Difícil), stack sem build/CDN no frontend, deploy na Vercel (Hobby) e plano B em Docker.
- **Regras de domínio e prompts:** redação do prompt de sistema (`backend/prompts/sistema.md`) e dos ajustes da v2 (tom em primeira pessoa, citação sobre o assunto do pedido e prioridade 9.1 apenas em conflito), definição da regra de vigência implícita e da regra de aviso de mudança apenas para alterações numéricas.
- **Decisões de avaliação e curadoria:** revisão da divisão `dev`/`holdout` (33/15), reconhecimento explícito do sobreajuste no `dev`, criação da trava em código para execução única do `holdout`, conferência manual dos 5 casos de calibração do juiz e migração da métrica `sem_jargao` do juiz para regra determinística em código após identificar erro do LLM juiz em "trecho".
- **Operação e revisão de PRs:** configuração real do deploy na Vercel, segredos (chaves dos provedores de LLM, token do painel e Redis Upstash), execução do smoke test em produção (`12/12`) e revisão dos PRs antes do merge.

> **Nota de transparência:** conforme registrado em `docs/uso-de-ia.md`, alguns PRs das etapas finais (V1–V4, V6/V7 e os rascunhos de `docs/entrega/`) passam por revisão final do time antes da submissão definitiva.

---

## 4. Produção do vídeo

- **Link:** https://www.youtube.com/watch?v=2LOqOxAZqHE
- **Ferramenta:** skill `video-explainer` (petergyang/video-explainer). A narração e as legendas foram geradas pelo pipeline da skill.
- **Feito pelo time:** o roteiro (a história do João, narrada em primeira pessoa pela Lina) e o design do vídeo.

## 5. Créditos

- Mascote Lina: kit oficial do Hacklab Glina 2026, usado conforme o FAQ do evento (proporções e cores preservadas).

---

## 6. Governança aplicada: framework PAUSE (Joseph Yoder)

Adotamos o framework **PAUSE** (documentado em [`AGENTS.md`](../../AGENTS.md)) como guia prático para o uso responsável de IA durante o hackathon:

- **P — Protect (Proteger dados sensíveis):** toda a base é 100% FICTÍCIA, sem dados pessoais, sem cotações reais e sem informações internas da Glina. Chaves de API e o token do painel ficam exclusivamente em variáveis de ambiente marcadas como *Sensitive* (nunca commitadas). O log em produção não armazena IP, chaves nem o texto completo da resposta.
- **A — Assess (Avaliar se deve ser feito por IA):** tarefas críticas de conformidade foram deliberadamente mantidas **fora** do LLM, em código determinístico: filtro de vigência por data, verificação de citações e números (`verificador.py`), quarentena de documentos com ordens (`saneamento.py`), checagem de jargão (`jargao_encontrado`) e trava de execução única do `holdout`.
- **U — Understand (Entender e validar cada saída):** cada fatia entrou com testes automatizados; recuperação, ação, citação, abstenção e injection são medidos separadamente em `n/N`; o juiz tem calibração conferida à mão; o pacote enviado à Vercel é validado por teste para impedir vazamento de `data/gabarito/` ou `.env`.
- **S — Share/Review (Compartilhar e revisar):** trabalho organizado em branches e Pull Requests pequenos, com decisões técnicas e limites registrados em `docs/decisoes.md`, `docs/avaliacao.md` e `docs/testes-injection.md`.
- **E — Ensure accountability (Assumir responsabilidade):** o time humano (Bug do Hackaton) responde integralmente pelo código, pela operação do deploy público e pelas limitações documentadas na entrega.

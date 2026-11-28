# Decisões

Registro de decisões técnicas e de escopo. A mais nova fica no topo. Formato: data, decisão, motivo.

## 2026-11-28 — Rate limit é obrigatório

Os endpoints públicos terão limite de requisições desde o MVP. Motivo: a chave do Gemini é paga e o link do deploy é público; de quebra, cobre um item do nível Difícil.

## 2026-11-28 — LLM via API: Gemini principal, Groq reserva

Provedor configurável por `LLM_PROVIDER`. Motivo: o time tem Gemini pago (créditos mensais do Google Cloud); Groq tem nível gratuito e API compatível com OpenAI, útil se o Gemini falhar ou bater limite na demo.

## 2026-11-28 — RAG, sem treinar modelo

O modelo recebe os trechos na hora da pergunta. Motivo: precisamos citar o item exato, escolher a versão pela data e mudar regras só editando os documentos; a base tem ~10 itens, insuficiente para treino.

## 2026-11-28 — Chat web, sem WhatsApp

Motivo: o jurado precisa abrir um link e testar na hora; WhatsApp adiciona risco sem ganho de pontuação.

## 2026-11-28 — Nível-alvo

Médio completo + versionamento por vigência, testes de prompt injection e log (do Difícil). Proteções extras de API e triagem de logs com IA só se sobrar tempo.

## 2026-11-28 — Desafio escolhido

Desafio 07 · Compliance que fala português.

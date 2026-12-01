**Lina Responde** é um assistente web de compliance para o cenário fictício Estrutura Horizonte (Hacklab Glina 2026, desafio 07). Ele responde dúvidas de investidores e assessores em português simples, usando apenas os documentos oficiais vigentes na data de referência da pergunta, citando o item de origem e encaminhando a um humano tudo o que não tem evidência.

A garantia de não inventar regra fica no código: um registro de vigência filtra os documentos pela data informada (v1, v2 e v3 futura); a busca BM25 recupera itens numerados com quarentena contra ordens embutidas; o modelo de linguagem devolve JSON estruturado na voz da Lina; e um verificador determinístico transforma em abstenção qualquer resposta sem citação válida, vigente e com números sustentados. Quando uma regra mudou entre versões, o chat destaca o antes e o depois. Toda abstenção gera protocolo e vai para a fila humana em `/painel`, com log no Redis da Upstash.

A avaliação pública em `/metricas` reporta numerador e denominador em 48 perguntas (33 dev, 15 holdout): no dev, ação 33/33, citação 23/23 e abstenção 10/10; em prompt injection, 15/17 com quarentena; fidelidade 44/45 na conferência manual (45/45 pelo juiz); holdout {{HOLDOUT}} <!-- atual: não executado -->.

Demo: https://lina-responde.vercel.app
Código: https://github.com/Edupizzol/HacklabGina
<!-- Alternativa se o holdout não rodar a tempo: trocar "; holdout {{HOLDOUT}}" por "; o holdout de 15 perguntas permanece reservado para execução única após congelamento". -->
<!-- Contagem verificada: 1.479 caracteres com espaços (inclui placeholders e comentários inline `atual:`; limite <= 1.500). -->

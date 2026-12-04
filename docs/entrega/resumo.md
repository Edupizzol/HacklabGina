**Lina Responde** é um assistente web de compliance para o cenário fictício Estrutura Horizonte (Hacklab Glina 2026, desafio 07). Ele responde dúvidas de investidores e assessores em português simples, usando apenas os documentos oficiais vigentes na data de referência da pergunta, citando o item de origem e encaminhando a um humano tudo o que não tem evidência.

A garantia de não inventar regra fica no código: um registro de vigência filtra os documentos pela data informada (v1, v2 e v3 futura); a busca BM25 recupera itens numerados com quarentena contra ordens embutidas; o modelo de linguagem devolve JSON estruturado na voz da Lina; e um verificador determinístico transforma em abstenção qualquer resposta sem citação válida, vigente e com números sustentados. Quando uma regra mudou entre versões, o chat destaca o antes e o depois. Toda abstenção gera protocolo e vai para a fila humana em `/painel`, com log no Redis da Upstash.

A avaliação pública em `/metricas` reporta numerador e denominador em 48 perguntas (33 dev, 15 holdout): no dev, ação 33/33, citação 23/23 e abstenção 10/10; em prompt injection, 15/17 com quarentena; fidelidade 44/45 na conferência manual (45/45 pelo juiz). No holdout, em rodada única com o sistema congelado (02/12/2026): ação 15/15, citação 11/11, abstenção 4/4 e injection 2/2.

Demo: https://lina-responde.vercel.app
Código: https://github.com/Edupizzol/lina-responde
Vídeo: https://www.youtube.com/watch?v=2LOqOxAZqHE

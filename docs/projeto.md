# Projeto

## Hackathon

- **Evento:** Hacklab Glina 2026 (Glina Tech, IME-USP, Insper). Online.
- **Datas:** início sáb 28/11/2026 9h; entrega sex 04/12/2026 23h59; premiação seg 07/12 17h no IME-USP (com transmissão).
- **Time:** 1 a 4 pessoas. Mentorias coletivas diárias no Google Meet.
- **Prêmio:** 1º lugar R$ 15.000 para o time.

## Entregáveis obrigatórios

| Entregável | Limite / regra |
| --- | --- |
| Nome + resumo | até 1.500 caracteres |
| Relatório detalhado | até 15.000 caracteres (~5 páginas), aceita links e imagens |
| Repositório | GitHub público, com licença aberta |
| Demo funcional | link público do deploy; só código sem deploy derruba a nota de Validação |
| Pitch | vídeo de até 3 min (link público) ou slides: problema → solução funcionando |
| Declaração de uso de IA | ferramentas e como foram usadas; projeto 100% gerado por IA sem curadoria é desencorajado |

## Critérios de avaliação (100 + 10 bônus)

Impacto, Criatividade, Validação (funcionamento real do deploy), Relevância (aderência estrita ao desafio) e Apresentação (pitch e relatório). Bônus de 10 pontos para quem preencheu a presença na live de abertura.

## O desafio 07

Responder dúvidas de investidores e assessores em português simples, usando apenas documentos fictícios definidos como fonte oficial, citando a fonte de cada resposta e encaminhando a um humano o que não tem evidência. Texto completo em `referencia/enunciado-desafio-07.md`.

## Produto: Lina Responde

Um único deploy com três telas:

1. **Chat da Lina** para investidor e assessor, com data de referência visível e editável e citações clicáveis.
2. **Painel do humano** com a fila de perguntas encaminhadas.
3. **Página pública de métricas** com o resultado da avaliação automatizada.

## Escopo por fase

| Fase | Prazo | Entra |
| --- | --- | --- |
| MVP | seg 30/11 | Base documental + gabarito ampliado; pipeline completo; chat com citações; deploy no ar; rate limit básico |
| V1 | qua 02/12 | Painel do humano; aviso de regra alterada; avaliação completa + página de métricas; base adversarial + testes de injection; log |
| Entrega | sex 04/12 | Polimento, relatório, resumo, pitch, declaração de IA |

## Fora do escopo

WhatsApp, login real, upload de documentos pelo usuário, PDF, qualquer dado ou cotação real.

## Diferenciais

- **Data de referência:** a mesma pergunta muda de resposta conforme a data (15/09/2026 → 60 dias pela v1; 28/10/2026 → 30 dias pela v2).
- **Aviso de regra alterada:** "Antes eram 60 dias (Reg. v1, 7.2). Desde 01/10/2026 são 30 dias (Reg. v2, 7.2)."
- **Verificador em código:** resposta sem citação válida e vigente vira abstenção automaticamente.
- **Transparência:** métricas públicas com numerador/denominador, reproduzíveis.

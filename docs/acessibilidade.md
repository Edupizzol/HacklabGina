# Auditoria de acessibilidade (WCAG 2.2 AA) e Lighthouse

Auditoria realizada em 01/12/2026 nas três páginas do frontend (`/`, `/painel` e `/metricas`), em servidor local com provedor `fake`, `PAINEL_TOKEN` de teste e dados semeados via API (`POST /api/perguntar`, `POST /api/feedback`, `POST /api/painel/fila/{id}/responder` e evento de segurança).

Ferramentas usadas:
- **Lighthouse 12** (`npx lighthouse@12` com Chromium headless `/usr/bin/chromium`), em mobile (`--form-factor=mobile --screenEmulation.mobile`) e desktop (`--preset=desktop`).
- **axe-core 4.14.1** (`npx @axe-core/cli --tags wcag2a,wcag2aa,wcag21a,wcag21aa,wcag22aa`).
- **Checklist manual WCAG 2.2 AA** no Chromium (navegação por teclado, foco, contraste, zoom 200%, reflow a 320 px, `prefers-color-scheme: dark`, `prefers-reduced-motion`, alvos de toque, `aria-live` e associação de erros via `aria-describedby`).

## Notas do Lighthouse (antes → depois)

| Página | Formato | Performance | Accessibility | Best Practices | SEO |
| --- | --- | --- | --- | --- | --- |
| `/` | mobile | 68 → 90 | 99 → 100 | 100 → 100 | 100 → 100 |
| `/` | desktop | 100 → 100 | 99 → 100 | 100 → 100 | 100 → 100 |
| `/painel` | mobile | 100 → 98 | 100 → 100 | 96 → 100 | 50 → 60 |
| `/painel` | desktop | 100 → 100 | 100 → 100 | 96 → 100 | 50 → 60 |
| `/metricas` | mobile | 96 → 100 | 100 → 100 | 96 → 100 | 100 → 100 |
| `/metricas` | desktop | 99 → 100 | 100 → 100 | 96 → 100 | 100 → 100 |

Notas sobre os resultados:
- **Accessibility = 100** nas 3 páginas, em mobile e desktop (critério da issue #55: ≥ 95).
- **Best Practices = 100** nas 3 páginas após adicionar o favicon SVG inline (`data:image/svg+xml`) em `/painel` e `/metricas`, eliminando o 404 de `/favicon.ico` no console.
- **SEO em `/painel` (50 → 60):** o ganho veio de `<meta name="description">`. O único audit que permanece reprovado é `is-crawlable`, de forma intencional, pois `/painel` declara `<meta name="robots" content="noindex, nofollow">` por ser área restrita da equipe.
- **Performance em `/` (mobile, 68 → 90):** evitar a leitura de `campoPergunta.scrollHeight` quando o campo está vazio eliminou o *forced reflow* de ~382 ms no carregamento inicial. Os alertas residuais de cache longo e compressão gzip/brotli no ambiente local vêm do `uvicorn` sem CDN/proxy (em produção na Vercel a compressão e o cache de estáticos são tratados pela plataforma).

## Resultado do axe-core (WCAG 2.2 AA)

| Página | Antes | Depois | Detalhe |
| --- | --- | --- | --- |
| `/` | 0 violações | 0 violações | — |
| `/painel` | 0 violações | 0 violações | — |
| `/metricas` | 1 violação | 0 violações | `scrollable-region-focusable` em `.tabela-rolavel` corrigida com `tabindex="0"`, `role="region"` e `aria-label` |

## Checklist manual WCAG 2.2 AA

| Critério / checagem | Status | Observação |
| --- | --- | --- |
| Ordem e visibilidade do foco | OK | Anel `:focus-visible` de 3 px (`--foco`, e `#ffffff` no cabeçalho petróleo) em todos os controles. Adicionado link de salto ("Pular para a conversa" / "Pular para o conteúdo principal") nas 3 páginas e `tabindex="-1"` nos `<main>`. |
| Sem armadilha de foco | OK | Tabulação completa em `/`, `/painel` (tela de acesso e 6 abas com setas/Home/End) e `/metricas`. Tecla `Escape` fecha o painel de protocolo e devolve o foco para `#abrir-protocolo`; cancelar feedback negativo devolve o foco ao botão "Não ajudou". |
| `aria-live` nas respostas e estados novos | OK | `role="log"` + `aria-live="polite"` movidos de `<main>` para `#mensagens` (corrige `aria-allowed-role`). Regiões `#voz-estado`, `#voz-aviso` e `.feedback-estado` mantidas na árvore de acessibilidade (sem `hidden`, colapsadas quando `:empty`) para evitar perda de anúncio em NVDA/Orca. `#resultado-protocolo`, `#estado`, `#estado-painel`, `#conteudo-uso` e `#resultado-triagem` usam `aria-live="polite"` ou `role="status"`. |
| Nomes acessíveis de botões e campos | OK | Todos os campos possuem `<label for>` explícito. Botões "Ver histórico" / "Ocultar histórico" ganharam `aria-label` com o número do item (`Ver histórico do item X`) para desambiguação quando há várias citações abertas. Emojis e SVGs decorativos têm `aria-hidden="true"`. |
| Contraste nos temas claro e escuro | OK | Todas as combinações de texto e superfícies (incluindo selos, citações, histórico e bloco "Esta regra mudou") atingem ≥ 4,5:1 no tema claro. As 3 páginas declaram `<meta name="color-scheme" content="light">` e `:root { color-scheme: light; }`, seguindo o `DESIGN.md` (que define apenas paleta clara): com `prefers-color-scheme: dark` ativo no sistema, a página mantém o tema claro sem inversão nem perda de contraste. |
| Zoom de 200% e reflow a 320 px | OK | Sem scroll horizontal do documento em 320 px e 640 px (equivalente a 200% em 1280 px) nas 3 páginas e em todas as abas do painel; tabelas largas rolam dentro de `.tabela-rolavel` acessível por teclado (`tabindex="0"`). |
| `prefers-reduced-motion` | OK | `@media (prefers-reduced-motion: reduce)` desliga animações e transições em `styles.css`, e `app.js` alterna `scrollIntoView` para `behavior: 'auto'`. |
| Alvos de toque ≥ 24×24 px | OK | Controles primários têm 44 px (e secundários 36 px no desktop / 44 px em `pointer: coarse`). Links isolados `.voltar` (era 86×21 px) e `.link-protocolo` ajustados para `min-height: 28px` (44 px em `pointer: coarse`). Links inline em frases no rodapé e em `/metricas` seguem a exceção inline da WCAG 2.2 (2.5.8). |
| Erros ligados ao campo (`aria-describedby`) | OK | `#token` (em `/painel`) liga-se a `estado-painel` com `aria-invalid="true"` em erro de acesso; notas pendentes em `/painel` ganharam erro inline (`role="alert"`) ligado via `aria-describedby` e `aria-invalid="true"`; `#consulta-protocolo` e `#consulta-codigo` ligam-se a `resultado-protocolo` com foco no primeiro campo vazio; textarea de feedback negativo liga-se a `feedback-estado-*` em caso de erro. |

## Correções realizadas

1. **`frontend/index.html`**
   - Link de salto `<a class="pular-conteudo" href="#conversa">`.
   - `role="log" aria-live="polite" aria-relevant="additions" aria-label="Conversa com a Lina"` movidos de `<main>` para `<div id="mensagens">` (resolve `aria-allowed-role` no Lighthouse).
   - Removido `hidden` inicial de `#voz-estado` e `#voz-aviso` para mantê-los na árvore de acessibilidade.
2. **`frontend/painel.html`**
   - Favicon SVG inline (`data:image/svg+xml`) e `<meta name="description">`.
   - Link de salto `<a class="pular-conteudo" href="#conteudo">` e `tabindex="-1"` em `<main id="conteudo">`.
3. **`frontend/metricas.html`**
   - Favicon SVG inline (`data:image/svg+xml`).
   - Link de salto `<a class="pular-conteudo" href="#conteudo">` e `tabindex="-1"` em `<main id="conteudo">`.
4. **`frontend/styles.css`, `frontend/painel.css`, `frontend/metricas.css`**
   - Estilos do link `.pular-conteudo`, de `.erro-campo` e de `[aria-invalid="true"]`.
   - `.voltar` e `.link-protocolo` com `min-height: 28px` (e `44px` em `pointer: coarse`); `.exemplos-barra summary` incluído em `44px` para `pointer: coarse`.
   - `.voz-estado:empty`, `.voz-aviso:empty` e `.feedback-estado:empty` com `margin: 0` no lugar de `display: none`.
5. **`frontend/app.js`**
   - `atualizarCompositor()` evita `scrollHeight` quando o campo está vazio, eliminando o *forced reflow* inicial.
   - `aria-label` específico por item nos botões de histórico (`Ver histórico do item X` / `Ocultar histórico do item X`).
   - `Escape` fecha o painel de protocolo e retorna foco; "Cancelar" no feedback negativo retorna foco para "Não ajudou".
   - `aria-invalid` e `aria-describedby` nos campos de protocolo e no comentário de feedback em caso de erro.
   - Regiões `aria-live` de voz e feedback atualizadas só por `textContent`, sem alternar `hidden`.
6. **`frontend/painel.js`**
   - `aria-invalid` e `aria-describedby` em `#token` ao ocorrer erro de acesso (limpos ao digitar ou entrar).
   - Erro inline (`role="alert"`) ligado via `aria-describedby` e `aria-invalid` no formulário de nota de cada encaminhamento pendente.
7. **`frontend/metricas.js`**
   - `tabindex="0"`, `role="region"` e `aria-label` em `.tabela-rolavel` (resolve a violação `scrollable-region-focusable` do `axe-core`).

## O que ficou de fora (e propostas)

- **Tema escuro nativo (`prefers-color-scheme: dark`):** decidido que **não** entra na entrega (X14, `docs/guia-de-estilo.md`). o `DESIGN.md` define apenas o tema claro e as páginas declaram `color-scheme: light`, garantindo contraste adequado mesmo quando o sistema operacional está em modo escuro. Caso o time decida oferecer tema escuro no futuro, será preciso canonizar uma paleta escura no `DESIGN.md` antes de aplicá-la no CSS.
- **Auditoria na produção (Vercel):** as medições acima foram feitas no servidor local com provedor `fake`. Na produção, cabe uma conferência rápida do Lighthouse (onde compressão e cache de estáticos pela Vercel devem elevar ainda mais a nota de Performance em mobile).
- **Integração de `axe-core` nos testes E2E (item opcional da issue #55):** deixado fora deste escopo para não alterar arquivos fora de `frontend/` e `docs/acessibilidade.md`; pode ser acoplado à suíte E2E da X9.

## X14 (02/12/2026): consistência entre as telas

- **O que mudou:**
  - os tokens `--sobre-petroleo*` e `--sombra` mantêm os mesmos valores de cor;
  - o painel passou a usar `botao-topo`, o mesmo botão do chat e das métricas, com 44px e foco branco;
  - o rodapé curto no celular;
  - os textos revisados.
- **Conferido:**
  - `pytest e2e` verde;
  - sem rolagem horizontal e sem erro de console nas 3 páginas em 1280px e em 390px.
- **Pendente:** rodar de novo o Lighthouse Accessibility e o axe com os mesmos comandos do topo deste arquivo. Nesta sessão o `npx` não pôde baixar as ferramentas.

## Voz da Lina (03/12/2026, `fix/voz-da-lina`)

- **O que mudou:**
  - seletor "Voz da Lina" (`<label for>` + `<select>`, 44px de altura, foco global) no fim do contexto da conversa. Fica `hidden` quando há menos de duas vozes em português, então não aparece controle vazio;
  - o botão "Ouvir" continua com `aria-pressed` e com o rótulo "Ouvir"/"Parar leitura";
  - a dica de voz mais natural e o aviso de falta de voz em português saem em `#voz-aviso` (`aria-live="polite"`), só por `textContent`.
- **Conferido:**
  - axe-core 4.10 (tags `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa` e `wcag22aa`) no chat, com o seletor visível e a leitura ativa: 0 violações em 1280px e em 390px;
  - E2E em `e2e/test_voz.py`.
- **Pendente:** Lighthouse Accessibility. O `npx lighthouse` não foi rodado nesta sessão; use os comandos do topo deste arquivo.

## Voz de estúdio (03/12/2026, `feat/voz-estudio`)

- O áudio pré-gerado (`<audio>` criado por script, sem controles próprios na página) é controlado pelo mesmo botão "Ouvir", com `aria-pressed` e o rótulo "Ouvir"/"Parar leitura". O teclado e o leitor de tela continuam iguais.
- Nada toca sozinho: o áudio só começa com o clique em "Ouvir" (WCAG 1.4.2).
- O `title` do botão avisa que a voz é sintética e gravada em estúdio. O texto falado é o mesmo da tela, com a fonte no fim.

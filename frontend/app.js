/* Lina Responde: chat. JavaScript puro, sem dependências.
   Regra de segurança: todo texto vindo da API entra na página com textContent, nunca como marcação HTML. */
(() => {
  'use strict';

  const MAX_PERGUNTA = 500;
  const TIMEOUT_MS = 30000;
  const SVG_NS = 'http://www.w3.org/2000/svg';

  const $ = (id) => document.getElementById(id);
  const rolagem = $('rolagem');
  const mensagens = $('mensagens');
  const formulario = $('formulario');
  const campoPergunta = $('pergunta');
  const campoData = $('data-referencia');
  const botaoEnviar = $('enviar');
  const contador = $('contador');
  const estado = $('estado');
  const dataAtiva = $('data-ativa');
  const listaExemplos = $('exemplos');
  const barraExemplos = $('exemplos-barra');
  const destinoExemplos = $('exemplos-destino');
  const reduzirMovimento = window.matchMedia('(prefers-reduced-motion: reduce)');

  let enviando = false;
  let contadorCitacoes = 0;

  /* ---------- utilidades ---------- */

  function el(tag, opcoes = {}, filhos = []) {
    const no = document.createElement(tag);
    if (opcoes.classe) no.className = opcoes.classe;
    if (opcoes.texto !== undefined) no.textContent = String(opcoes.texto);
    for (const [nome, valor] of Object.entries(opcoes.attrs || {})) no.setAttribute(nome, valor);
    for (const filho of filhos) if (filho) no.appendChild(filho);
    return no;
  }

  const ICONES = {
    fonte: ['M7 3h7l4 4v14H7z', 'M14 3v4h4', 'M9.5 14.5l2 2 3.5-4'],
    encaminhar: ['M4 12h12', 'M12 7l5 5-5 5', 'M20 5v14'],
    fora: ['M12 3l8 3v6c0 4.5-3.2 7.8-8 9-4.8-1.2-8-4.5-8-9V6z', 'M9 12h6'],
    verificador: ['M12 3l8 3v6c0 4.5-3.2 7.8-8 9-4.8-1.2-8-4.5-8-9V6z', 'M9 12l2 2 4-4'],
    info: ['M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z', 'M12 11v5', 'M12 7.5v.01'],
    aviso: ['M12 8v5', 'M12 16.5v.01', 'M10.3 3.9L2.7 17a2 2 0 0 0 1.7 3h15.2a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z'],
    seta: ['M6 9l6 6 6-6'],
  };

  function icone(nome, tamanho = 16) {
    const svg = document.createElementNS(SVG_NS, 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('width', String(tamanho));
    svg.setAttribute('height', String(tamanho));
    svg.setAttribute('fill', 'none');
    svg.setAttribute('stroke', 'currentColor');
    svg.setAttribute('stroke-width', '2');
    svg.setAttribute('stroke-linecap', 'round');
    svg.setAttribute('stroke-linejoin', 'round');
    svg.setAttribute('aria-hidden', 'true');
    svg.setAttribute('focusable', 'false');
    for (const d of ICONES[nome]) {
      const caminho = document.createElementNS(SVG_NS, 'path');
      caminho.setAttribute('d', d);
      svg.appendChild(caminho);
    }
    return svg;
  }

  function formatarData(iso) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(iso || ''));
    return m ? `${m[3]}/${m[2]}/${m[1]}` : String(iso || '');
  }

  function hojeEmSaoPaulo() {
    try {
      return new Intl.DateTimeFormat('en-CA', {
        timeZone: 'America/Sao_Paulo', year: 'numeric', month: '2-digit', day: '2-digit',
      }).format(new Date());
    } catch (e) {
      const d = new Date();
      const dois = (n) => String(n).padStart(2, '0');
      return `${d.getFullYear()}-${dois(d.getMonth() + 1)}-${dois(d.getDate())}`;
    }
  }

  function rolarPara(no, bloco) {
    no.scrollIntoView({ block: bloco, behavior: reduzirMovimento.matches ? 'auto' : 'smooth' });
  }

  /* ---------- estados da resposta ---------- */

  const ESTADOS = {
    responder: { classe: 'ok', rotulo: 'Resposta com fonte', icone: 'fonte' },
    abster_e_encaminhar: { classe: 'enc', rotulo: 'Encaminhado para a equipe', icone: 'encaminhar' },
    manter_fontes: { classe: 'fora', rotulo: 'Pedido fora das regras', icone: 'fora' },
  };
  const ESTADO_PADRAO = { classe: 'info', rotulo: 'Resposta', icone: 'info' };

  const ERROS = {
    validacao: { classe: 'info', rotulo: 'Confira sua pergunta', icone: 'info' },
    limite: { classe: 'info', rotulo: 'Aguarde um pouco', icone: 'info', texto: 'Muitas perguntas em pouco tempo. Aguarde um minuto e tente de novo.' },
    indisponivel: { classe: 'erro', rotulo: 'Indisponível', icone: 'aviso', texto: 'A Lina está indisponível no momento. Tente de novo em instantes.' },
    rede: { classe: 'erro', rotulo: 'Sem conexão com o servidor', icone: 'aviso', texto: 'Não consegui falar com o servidor. Tente de novo.' },
  };

  function selo(estadoVisual) {
    return el('span', { classe: `selo ${estadoVisual.classe}` }, [
      icone(estadoVisual.icone),
      el('span', { texto: estadoVisual.rotulo }),
    ]);
  }

  /* ---------- mensagens ---------- */

  function mensagemLina(conteudo, rotuloAria) {
    const balao = el('div', { classe: 'balao' }, conteudo);
    const no = el('article', { classe: 'mensagem lina', attrs: { 'aria-label': rotuloAria } }, [
      el('span', { classe: 'avatar', texto: 'L', attrs: { 'aria-hidden': 'true' } }),
      balao,
    ]);
    mensagens.appendChild(no);
    return no;
  }

  function mensagemVoce(texto) {
    const no = el('article', { classe: 'mensagem voce', attrs: { 'aria-label': 'Sua pergunta' } }, [
      el('div', { classe: 'balao' }, [el('p', { classe: 'texto', texto })]),
    ]);
    mensagens.appendChild(no);
    return no;
  }

  function mensagemConsultando() {
    const no = mensagemLina([
      el('p', { classe: 'texto', texto: 'A Lina está consultando os documentos...' }),
    ], 'A Lina está consultando os documentos');
    no.classList.add('consultando');
    no.setAttribute('aria-hidden', 'true'); // o aviso falado vem do elemento role="status"
    return no;
  }

  // Aviso de regra alterada: a citação traz `mudanca` quando o texto do item mudou em relação à versão anterior.
  function blocoMudanca(c) {
    const m = c.mudanca;
    return el('div', { classe: 'mudanca', attrs: { role: 'group', 'aria-label': `Regra alterada, item ${c.item}` } }, [
      el('p', { classe: 'mudanca-titulo' }, [
        el('span', { texto: 'Esta regra mudou' }),
        el('span', { classe: 'mudanca-item', texto: `item ${c.item}` }),
      ]),
      el('p', { classe: 'mudanca-linha' }, [
        el('span', { classe: 'mudanca-rotulo', texto: `Antes (v${m.versao_anterior}, ${m.vigencia_anterior}): ` }),
        el('span', { texto: m.trecho_anterior }),
      ]),
      el('p', { classe: 'mudanca-linha' }, [
        el('span', { classe: 'mudanca-rotulo', texto: `Agora (desde ${m.desde}): ` }),
        el('span', { texto: c.trecho || '' }),
      ]),
    ]);
  }

  function linhaDeFonte(citacoes, dataReferencia, encaminhado) {
    const painelDestino = el('div', { classe: 'trechos' });
    const chips = el('ul', { classe: 'citacoes' });
    for (const c of citacoes) {
      contadorCitacoes += 1;
      const idPainel = `trecho-${contadorCitacoes}`;
      const documento = c.documento || c.doc || '';
      const botao = el('button', {
        classe: 'citacao',
        attrs: { type: 'button', 'aria-expanded': 'false', 'aria-controls': idPainel },
      }, [
        el('span', { texto: `${documento} · v${c.versao} · item ${c.item}` }),
        icone('seta', 14),
      ]);
      const painel = el('div', { classe: 'trecho', attrs: { id: idPainel, hidden: '' } }, [
        el('p', { classe: 'trecho-titulo', texto: `Item ${c.item}${c.titulo ? ` · ${c.titulo}` : ''}` }),
        el('p', { classe: 'trecho-texto', texto: c.trecho || '' }),
        el('p', { classe: 'trecho-origem', texto: `Trecho do documento, versão ${c.versao}.` }),
      ]);
      botao.addEventListener('click', () => {
        const aberto = botao.getAttribute('aria-expanded') === 'true';
        botao.setAttribute('aria-expanded', String(!aberto));
        painel.hidden = aberto;
      });
      chips.appendChild(el('li', {}, [botao]));
      painelDestino.appendChild(painel);
    }
    const conteudoFonte = citacoes.length
      ? chips
      : el('span', { classe: 'fonte-nenhuma', texto: encaminhado ? 'nenhum item encontrado' : 'nenhum item da base' });
    // Na abstenção o rótulo diz o que a Lina fez (consultou a base); nos demais estados, de onde veio a resposta.
    const rotulo = encaminhado ? 'Base consultada:' : (citacoes.length > 1 ? 'Fontes:' : 'Fonte:');
    const avisos = citacoes.filter((c) => c.mudanca).map(blocoMudanca);
    return el('div', { classe: 'fonte' }, [
      el('div', { classe: 'fonte-linha' }, [
        el('p', { classe: 'fonte-rotulo', texto: rotulo }),
        conteudoFonte,
        el('p', { classe: 'fonte-referencia', texto: `Referência: ${formatarData(dataReferencia)}` }),
      ]),
      ...avisos,
      painelDestino,
    ]);
  }

  function mensagemResposta(dados) {
    const visual = ESTADOS[dados.acao] || ESTADO_PADRAO;
    const conteudo = [
      el('div', { classe: 'cabecalho-resposta' }, [selo(visual)]),
      el('p', { classe: 'texto', texto: dados.resposta }),
    ];
    if (dados.acao === 'abster_e_encaminhar') {
      const textoNota = [el('span', { texto: 'Quando a base não tem a regra, a Lina não inventa: encaminha para uma pessoa.' })];
      if (dados.protocolo) textoNota.push(el('span', { classe: 'protocolo', texto: `Protocolo: ${dados.protocolo}` }));
      conteudo.push(el('p', { classe: 'nota enc' }, [icone('encaminhar'), el('span', { classe: 'nota-texto' }, textoNota)]));
    }
    if (dados.motivo_verificador) {
      conteudo.push(el('p', { classe: 'nota discreta' }, [
        icone('verificador'),
        el('span', { texto: 'O verificador barrou uma resposta sem fonte confirmada.' }),
      ]));
    }
    // Toda resposta fecha com a linha de fonte e a data de referência, mesmo sem citações.
    conteudo.push(linhaDeFonte(Array.isArray(dados.citacoes) ? dados.citacoes : [], dados.data_referencia, dados.acao === 'abster_e_encaminhar'));
    return mensagemLina(conteudo, `Resposta da Lina: ${visual.rotulo}`);
  }

  function mensagemErro(tipo, textoServidor) {
    const visual = ERROS[tipo] || ERROS.rede;
    const texto = (tipo === 'indisponivel' && textoServidor) || visual.texto || textoServidor;
    return mensagemLina([
      el('div', { classe: 'cabecalho-resposta' }, [selo(visual)]),
      el('p', { classe: 'texto', texto }),
    ], `Aviso da Lina: ${visual.rotulo}`);
  }

  /* ---------- chamada à API ---------- */

  async function chamarApi(corpo) {
    const controle = new AbortController();
    const relogio = setTimeout(() => controle.abort(), TIMEOUT_MS);
    try {
      let resposta;
      try {
        resposta = await fetch('/api/perguntar', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(corpo),
          signal: controle.signal,
        });
      } catch (e) {
        throw { tipo: 'rede' };
      }
      if (resposta.ok) {
        try {
          return await resposta.json();
        } catch (e) {
          throw { tipo: 'rede' };
        }
      }
      if (resposta.status === 422) {
        let detalhe = '';
        try {
          const json = await resposta.json();
          if (typeof json.detail === 'string') detalhe = json.detail;
        } catch (e) { /* mantém a mensagem padrão */ }
        throw { tipo: 'validacao', texto: detalhe || 'Não consegui entender a pergunta. Confira o texto e a data.' };
      }
      if (resposta.status === 429) throw { tipo: 'limite' };
      if (resposta.status >= 500) {
        // Erro do servidor: mostra a mensagem dele ({"erro": ...} ou {"detail": ...}) ou a frase padrão.
        let mensagem = '';
        try {
          const json = await resposta.json();
          mensagem = (typeof json.erro === 'string' && json.erro) || (typeof json.detail === 'string' && json.detail) || '';
        } catch (e) { /* sem corpo JSON: usa a frase padrão */ }
        throw { tipo: 'indisponivel', texto: mensagem };
      }
      throw { tipo: 'rede' };
    } finally {
      clearTimeout(relogio);
    }
  }

  /* ---------- fluxo de envio ---------- */

  function definirEnviando(valor) {
    enviando = valor;
    estado.textContent = valor ? 'A Lina está consultando os documentos...' : '';
    atualizarCompositor();
    for (const botao of document.querySelectorAll('.exemplo')) botao.disabled = valor;
  }

  function moverExemplosParaABarra() {
    if (!barraExemplos.hidden) return;
    destinoExemplos.appendChild(listaExemplos);
    barraExemplos.hidden = false;
    const chamada = document.querySelector('.chamada');
    if (chamada) chamada.remove(); // a chamada falava dos exemplos que acabaram de sair daqui
  }

  async function perguntar(texto) {
    const pergunta = texto.trim();
    if (enviando || !pergunta || pergunta.length > MAX_PERGUNTA) return;
    const corpo = { pergunta };
    if (/^\d{4}-\d{2}-\d{2}$/.test(campoData.value)) corpo.data_referencia = campoData.value;

    definirEnviando(true);
    moverExemplosParaABarra();
    mensagemVoce(pergunta);
    campoPergunta.value = '';
    atualizarCompositor();
    const espera = mensagemConsultando();
    rolarPara(espera, 'end');

    let novaMensagem;
    try {
      const dados = await chamarApi(corpo);
      novaMensagem = mensagemResposta(dados);
    } catch (erro) {
      novaMensagem = mensagemErro(erro && erro.tipo, erro && erro.texto);
    } finally {
      espera.remove();
      definirEnviando(false);
    }
    rolarPara(novaMensagem, 'start');
    // No celular, focar abriria o teclado por cima da resposta.
    if (!window.matchMedia('(pointer: coarse)').matches) campoPergunta.focus({ preventScroll: true });
  }

  /* ---------- compositor ---------- */

  function atualizarCompositor() {
    const tamanho = campoPergunta.value.length;
    contador.textContent = `${tamanho}/${MAX_PERGUNTA}`;
    contador.classList.toggle('limite', tamanho >= MAX_PERGUNTA);
    botaoEnviar.disabled = enviando || campoPergunta.value.trim() === '';
    campoPergunta.style.height = 'auto';
    campoPergunta.style.height = `${Math.min(campoPergunta.scrollHeight + 2, 144)}px`;
  }

  campoPergunta.addEventListener('input', atualizarCompositor);
  campoPergunta.addEventListener('keydown', (evento) => {
    if (evento.key === 'Enter' && !evento.shiftKey && !evento.isComposing) {
      evento.preventDefault();
      formulario.requestSubmit();
    }
  });
  formulario.addEventListener('submit', (evento) => {
    evento.preventDefault();
    perguntar(campoPergunta.value);
  });

  for (const botao of document.querySelectorAll('.exemplo')) {
    botao.addEventListener('click', () => {
      if (enviando) return;
      campoPergunta.value = botao.querySelector('.exemplo-texto').textContent;
      barraExemplos.open = false;
      perguntar(campoPergunta.value);
    });
  }

  /* ---------- data de referência ---------- */

  function valorDoAtalho(botao) {
    return botao.dataset.data === 'hoje' ? hojeEmSaoPaulo() : botao.dataset.data;
  }

  function marcarAtalhos() {
    dataAtiva.textContent = /^\d{4}-\d{2}-\d{2}$/.test(campoData.value) ? `Regras vigentes em ${formatarData(campoData.value)}` : '';
    for (const botao of document.querySelectorAll('.atalho')) {
      botao.setAttribute('aria-pressed', String(valorDoAtalho(botao) === campoData.value));
    }
  }

  for (const botao of document.querySelectorAll('.atalho')) {
    botao.addEventListener('click', () => {
      campoData.value = valorDoAtalho(botao);
      marcarAtalhos();
    });
  }
  campoData.addEventListener('input', marcarAtalhos);

  campoData.value = hojeEmSaoPaulo();
  marcarAtalhos();
  atualizarCompositor();
})();

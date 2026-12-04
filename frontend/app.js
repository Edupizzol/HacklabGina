/* Lina Responde: chat. JavaScript puro, sem dependências.
   Regra de segurança: todo texto vindo da API entra na página com textContent, nunca como marcação HTML. */
(() => {
  'use strict';

  const MAX_PERGUNTA = 500;
  const MAX_COMENTARIO = 300;
  const TIMEOUT_MS = 30000;
  const SVG_NS = 'http://www.w3.org/2000/svg';
  const LinaVoz = window.LinaVoz || null;

  const DICA_BOAS_VINDAS_PADRAO = 'As perguntas usam a data de referência selecionada.';

  const POSES_LINA = {
    ola: { src: '/assets/lina/lina-ola.png', w: 38, h: 57 },
    pensando: { src: '/assets/lina/lina-pensando.png', w: 52, h: 78 },
    explicando: { src: '/assets/lina/lina-explicando.png', w: 38, h: 57 },
    comparando: { src: '/assets/lina/lina-comparando.png', w: 38, h: 57 },
    alerta: { src: '/assets/lina/lina-alerta.png', w: 38, h: 57 },
    bracosCruzados: { src: '/assets/lina/lina-bracos-cruzados.png', w: 38, h: 53 },
    cofrinho: { src: '/assets/lina/lina-cofrinho.png', w: 38, h: 57 },
    prancheta: { src: '/assets/lina/lina-prancheta.png', w: 38, h: 57 },
    comemorando: { src: '/assets/lina/lina-comemorando.png', w: 38, h: 57 },
  };

  const $ = (id) => document.getElementById(id);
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
  const compositorTopoAcoes = $('compositor-topo-acoes');
  const botaoLimpar = $('limpar-conversa');
  const barraReperguntar = $('reperguntar-barra');
  const textoReperguntar = $('reperguntar-texto');
  const botaoReperguntar = $('botao-reperguntar');
  const boasVindas = $('boas-vindas');
  const imgBoasVindas = $('lina-boas-vindas-img');
  const dicaBoasVindas = $('lina-boas-vindas-dica');
  const botaoAbrirProtocolo = $('abrir-protocolo');
  const botaoFecharProtocolo = $('fechar-protocolo');
  const painelProtocolo = $('painel-protocolo');
  const formProtocolo = $('form-protocolo');
  const campoProtocolo = $('consulta-protocolo');
  const campoCodigo = $('consulta-codigo');
  const botaoConsultarProtocolo = $('consultar-protocolo');
  const resultadoProtocolo = $('resultado-protocolo');
  const botaoDitar = $('botao-ditar');
  const rotuloDitar = $('rotulo-ditar');
  const vozEstado = $('voz-estado');
  const vozAviso = $('voz-aviso');
  const reduzirMovimento = window.matchMedia('(prefers-reduced-motion: reduce)');

  let enviando = false;
  let contadorCitacoes = 0;
  let contadorFeedback = 0;
  let ultimaPergunta = '';
  let ultimaDataPergunta = '';
  let poseAtualBoasVindas = 'ola';
  let temporizadorPose = null;

  /* ---------- utilidades ---------- */

  function el(tag, opcoes = {}, filhos = []) {
    const no = document.createElement(tag);
    if (opcoes.classe) no.className = opcoes.classe;
    if (opcoes.texto !== undefined) no.textContent = String(opcoes.texto);
    for (const [nome, valor] of Object.entries(opcoes.attrs || {})) no.setAttribute(nome, valor);
    for (const filho of filhos) if (filho) no.appendChild(filho);
    return no;
  }

  function imagemPoseDecorativa(chavePose, classe = 'resposta-pose-img') {
    const info = POSES_LINA[chavePose] || POSES_LINA.explicando;
    return el('img', {
      classe,
      attrs: {
        src: info.src,
        alt: '',
        'aria-hidden': 'true',
        width: String(info.w),
        height: String(info.h),
        loading: 'lazy',
        decoding: 'async',
      },
    });
  }

  function atualizarPalcoBoasVindas(chavePose, dica, destacar = false) {
    if (!imgBoasVindas || !POSES_LINA[chavePose]) return;
    if (dicaBoasVindas && dica) {
      dicaBoasVindas.textContent = dica;
      dicaBoasVindas.classList.toggle('destacada', Boolean(destacar));
    }
    if (poseAtualBoasVindas === chavePose) return;
    poseAtualBoasVindas = chavePose;
    const alvoSrc = POSES_LINA[chavePose].src;
    if (temporizadorPose) clearTimeout(temporizadorPose);
    if (reduzirMovimento.matches) {
      imgBoasVindas.setAttribute('src', alvoSrc);
      return;
    }
    imgBoasVindas.classList.add('trocando');
    temporizadorPose = setTimeout(() => {
      imgBoasVindas.setAttribute('src', alvoSrc);
      imgBoasVindas.classList.remove('trocando');
    }, 90);
  }

  const ICONES = {
    fonte: ['M7 3h7l4 4v14H7z', 'M14 3v4h4', 'M9.5 14.5l2 2 3.5-4'],
    encaminhar: ['M4 12h12', 'M12 7l5 5-5 5', 'M20 5v14'],
    fora: ['M12 3l8 3v6c0 4.5-3.2 7.8-8 9-4.8-1.2-8-4.5-8-9V6z', 'M9 12h6'],
    verificador: ['M12 3l8 3v6c0 4.5-3.2 7.8-8 9-4.8-1.2-8-4.5-8-9V6z', 'M9 12l2 2 4-4'],
    info: ['M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z', 'M12 11v5', 'M12 7.5v.01'],
    aviso: ['M12 8v5', 'M12 16.5v.01', 'M10.3 3.9L2.7 17a2 2 0 0 0 1.7 3h15.2a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z'],
    seta: ['M6 9l6 6 6-6'],
    historico: ['M12 8v4l3 2', 'M3.05 11a9 9 0 1 1 .5 4m-.5 5v-5h5'],
    som: ['M11 5L6 9H2v6h4l5 4V5z', 'M15.5 8.5a5 5 0 0 1 0 7', 'M19 5a10 10 0 0 1 0 14'],
    polegarCima: ['M7 10v12', 'M15 5.88L14 10h5.83a2 2 0 0 1 1.92 2.56l-2.33 8A2 2 0 0 1 17.5 22H4a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h2.76a2 2 0 0 0 1.79-1.11L12 2a3.13 3.13 0 0 1 3 3.88z'],
    polegarBaixo: ['M17 14V2', 'M9 18.12L10 14H4.17a2 2 0 0 1-1.92-2.56l2.33-8A2 2 0 0 1 6.5 2H20a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-2.76a2 2 0 0 0-1.79 1.11L12 22a3.13 3.13 0 0 1-3-3.88z'],
    copiar: ['M9 9h10v11H9z', 'M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1'],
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

  function resumoVersaoNaData(iso) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(String(iso || ''))) return '';
    if (iso < campoData.min) return '';
    if (iso <= '2026-09-30') return 'Regulamento v1.0';
    if (iso <= '2026-12-31') return 'Regulamento v2.0';
    return 'Regulamento v3.0';
  }

  function formatarDataHora(iso) {
    if (!iso) return '';
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return String(iso);
    try {
      return new Intl.DateTimeFormat('pt-BR', {
        timeZone: 'America/Sao_Paulo',
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      }).format(d);
    } catch (e) {
      return d.toLocaleString('pt-BR');
    }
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

  function escolherPoseResposta(dados) {
    if (!dados) return 'explicando';
    if (dados.acao === 'abster_e_encaminhar') return 'alerta';
    if (dados.acao === 'manter_fontes') return 'bracosCruzados';
    const citacoes = Array.isArray(dados.citacoes) ? dados.citacoes : [];
    if (citacoes.some((c) => c && c.mudanca)) return 'comparando';
    const docs = citacoes.map((c) => `${c.doc || ''} ${c.documento || ''}`.toLowerCase()).join(' ');
    if (docs.includes('taxa')) return 'cofrinho';
    if (docs.includes('kyc') || docs.includes('cadastr')) return 'prancheta';
    return 'explicando';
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

  function mensagemVoce(texto, dataReferencia) {
    const filhos = [el('p', { classe: 'texto', texto })];
    if (dataReferencia) {
      filhos.push(el('p', { classe: 'meta-pergunta', texto: `Consulta em ${formatarData(dataReferencia)}` }));
    }
    const no = el('article', { classe: 'mensagem voce', attrs: { 'aria-label': 'Sua pergunta' } }, [
      el('div', { classe: 'balao' }, filhos),
    ]);
    mensagens.appendChild(no);
    return no;
  }

  function mensagemConsultando(dataReferencia) {
    const detalhe = dataReferencia
      ? `Conferindo vigência em ${formatarData(dataReferencia)} e citações oficiais.`
      : 'Conferindo vigência e citações oficiais.';
    const etapas = el('div', { classe: 'consultando-etapas' }, [
      el('span', { classe: 'consultando-etapa', texto: '1 · Filtro de vigência' }),
      el('span', { classe: 'consultando-etapa', texto: '2 · Documentos oficiais' }),
      el('span', { classe: 'consultando-etapa', texto: '3 · Verificador de citações' }),
    ]);
    const no = mensagemLina([
      el('div', { classe: 'consultando-layout' }, [
        imagemPoseDecorativa('pensando', 'consultando-pose'),
        el('div', { classe: 'consultando-corpo' }, [
          el('p', { classe: 'texto' }, [
            el('span', { texto: 'A Lina está consultando os documentos…' }),
          ]),
          el('p', { classe: 'consultando-detalhe', texto: detalhe }),
          etapas,
        ]),
      ]),
    ], 'A Lina está consultando os documentos');
    no.classList.add('consultando');
    no.setAttribute('aria-hidden', 'true'); // o aviso falado vem do elemento role="status"
    return no;
  }

  function nomeCurtoDocumento(documento) {
    return String(documento || '').replace(/\s*[—-]\s*FICT[ÍI]CIO$/i, '').trim();
  }

  function extrairNumeros(texto) {
    const encontrados = String(texto || '').match(/\d+(?:[.,]\d+)*/g) || [];
    return new Set(encontrados);
  }

  function nosComNumerosDestacados(textoAlvo, textoComparado, classeMarca = 'numero-mudou') {
    const referencia = extrairNumeros(textoComparado);
    const regex = /\d+(?:[.,]\d+)*/g;
    const str = String(textoAlvo || '');
    const nos = [];
    let ultimo = 0;
    let m;
    while ((m = regex.exec(str)) !== null) {
      if (m.index > ultimo) nos.push(document.createTextNode(str.slice(ultimo, m.index)));
      const token = m[0];
      if (!referencia.has(token)) {
        nos.push(el('mark', { classe: classeMarca, texto: token }));
      } else {
        nos.push(document.createTextNode(token));
      }
      ultimo = regex.lastIndex;
    }
    if (ultimo < str.length) nos.push(document.createTextNode(str.slice(ultimo)));
    return nos;
  }

  // Aviso de regra alterada: a citação traz `mudanca` quando o texto do item mudou em relação à versão anterior.
  function blocoMudanca(c) {
    const m = c.mudanca;
    return el('div', { classe: 'mudanca', attrs: { role: 'group', 'aria-label': `Regra alterada, item ${c.item}` } }, [
      el('p', { classe: 'mudanca-titulo' }, [
        icone('historico', 14),
        el('span', { texto: 'Esta regra mudou' }),
        el('span', { classe: 'mudanca-item', texto: `item ${c.item}` }),
      ]),
      el('p', { classe: 'mudanca-linha' }, [
        el('span', { classe: 'mudanca-rotulo', texto: `Antes (v${m.versao_anterior}, ${m.vigencia_anterior}): ` }),
        ...nosComNumerosDestacados(m.trecho_anterior, c.trecho, 'numero-mudou-antes'),
      ]),
      el('p', { classe: 'mudanca-linha' }, [
        el('span', { classe: 'mudanca-rotulo', texto: `Agora (desde ${m.desde}): ` }),
        ...nosComNumerosDestacados(c.trecho || '', m.trecho_anterior, 'numero-mudou'),
      ]),
    ]);
  }

  function linhaDeFonte(citacoes, dataReferencia, encaminhado) {
    const painelDestino = el('div', { classe: 'trechos' });
    const chips = el('ul', { classe: 'citacoes' });
    for (const c of citacoes) {
      contadorCitacoes += 1;
      const idPainel = `trecho-${contadorCitacoes}`;
      const idHistorico = `historico-${contadorCitacoes}`;
      const documento = c.documento || c.doc || '';
      const nomeChip = nomeCurtoDocumento(documento) || documento;
      const botao = el('button', {
        classe: 'citacao',
        attrs: { type: 'button', 'aria-expanded': 'false', 'aria-controls': idPainel },
      }, [
        el('span', { texto: `${nomeChip} · v${c.versao} · item ${c.item}` }),
        icone('seta', 14),
      ]);
      const rotuloHistorico = el('span', { texto: 'Ver histórico' });
      const botaoHistorico = el('button', {
        classe: 'botao-historico',
        attrs: {
          type: 'button',
          'aria-expanded': 'false',
          'aria-controls': idHistorico,
          'aria-label': `Ver histórico do item ${c.item}`,
        },
      }, [icone('historico', 14), rotuloHistorico]);
      const caixaHistorico = el('div', {
        classe: 'historico',
        attrs: { id: idHistorico, hidden: '', 'aria-live': 'polite' },
      });
      let historicoCarregado = false;
      let historicoCarregando = false;
      botaoHistorico.addEventListener('click', async () => {
        const aberto = botaoHistorico.getAttribute('aria-expanded') === 'true';
        botaoHistorico.setAttribute('aria-expanded', String(!aberto));
        botaoHistorico.setAttribute('aria-label', `${aberto ? 'Ver' : 'Ocultar'} histórico do item ${c.item}`);
        caixaHistorico.hidden = aberto;
        rotuloHistorico.textContent = aberto ? 'Ver histórico' : 'Ocultar histórico';
        if (!aberto && !historicoCarregado && !historicoCarregando) {
          historicoCarregando = true;
          historicoCarregado = await carregarHistorico(c, dataReferencia, caixaHistorico);
          historicoCarregando = false;
        }
      });
      const origemTexto = documento ? `${documento}, versão ${c.versao}.` : `Trecho do documento, versão ${c.versao}.`;
      const painel = el('div', { classe: 'trecho', attrs: { id: idPainel, hidden: '' } }, [
        el('p', { classe: 'trecho-titulo', texto: `Item ${c.item}${c.titulo ? ` · ${c.titulo}` : ''}` }),
        el('p', { classe: 'trecho-texto', texto: c.trecho || '' }),
        el('div', { classe: 'trecho-rodape' }, [
          el('p', { classe: 'trecho-origem', texto: origemTexto }),
          botaoHistorico,
        ]),
        caixaHistorico,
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
      : el('span', { classe: 'fonte-nenhuma', texto: encaminhado ? 'nenhum item encontrado' : 'nenhum item citado' });
    // Na abstenção o rótulo diz o que a Lina fez (consultou a base); nos demais estados, de onde veio a resposta.
    const rotulo = encaminhado ? 'Base consultada:' : (citacoes.length > 1 ? 'Fontes:' : 'Fonte:');
    const avisos = citacoes.filter((c) => c.mudanca).map(blocoMudanca);
    return el('div', { classe: 'fonte' }, [
      el('div', { classe: 'fonte-linha' }, [
        el('p', { classe: 'fonte-rotulo', texto: rotulo }),
        conteudoFonte,
        el('p', { classe: 'fonte-referencia', texto: `Referência: ${formatarData(dataReferencia)}` }),
      ]),
      painelDestino,
      ...avisos,
    ]);
  }

  /* ---------- histórico de versões (X2) ---------- */

  const ESTADOS_HISTORICO = {
    vigente: { classe: 'ok', rotulo: 'Vigente na data da pergunta' },
    futura: { classe: 'info', rotulo: 'Futura (ainda não vale)' },
    anterior: { classe: 'neutro', rotulo: 'Versão anterior' },
  };

  function construirTextoComNumerosDestacados(textoAtual, textoAnterior) {
    return el('p', { classe: 'historico-texto' }, nosComNumerosDestacados(textoAtual, textoAnterior, 'numero-mudou'));
  }

  function formatarVigenciaHistorico(inicio, fim) {
    if (inicio && fim) return `${formatarData(inicio)} a ${formatarData(fim)}`;
    if (inicio) return `a partir de ${formatarData(inicio)}`;
    return '';
  }

  async function carregarHistorico(citacao, dataReferencia, container) {
    container.replaceChildren(el('p', { classe: 'historico-estado', texto: 'Carregando o histórico…' }));
    const params = new URLSearchParams({
      doc: citacao.doc || '',
      item: citacao.item || '',
    });
    if (/^\d{4}-\d{2}-\d{2}$/.test(String(dataReferencia || ''))) {
      params.set('data', dataReferencia);
    }
    try {
      const resposta = await fetch(`/api/historico?${params.toString()}`);
      if (!resposta.ok) {
        let detalhe = 'Não consegui carregar o histórico deste item. Tente de novo.';
        if (resposta.status === 429) detalhe = 'Muitas consultas em pouco tempo. Aguarde um minuto e tente de novo.';
        else if (resposta.status === 404) detalhe = 'Histórico não encontrado para este item.';
        container.replaceChildren(el('p', { classe: 'historico-erro', texto: detalhe }));
        return false;
      }
      const dados = await resposta.json();
      const versoes = Array.isArray(dados.versoes) ? dados.versoes : [];
      if (!versoes.length) {
        container.replaceChildren(el('p', { classe: 'historico-estado', texto: 'Nenhuma versão encontrada.' }));
        return true;
      }
      const algumMudouNumero = versoes.some((v) => Boolean(v.mudou_numero));
      const filhos = [
        el('p', {
          classe: 'historico-cabecalho',
          texto: `Histórico de versões · Item ${dados.item}${dados.titulo ? ` — ${dados.titulo}` : ''}`,
        }),
      ];
      if (!algumMudouNumero) {
        filhos.push(el('p', {
          classe: 'historico-sem-mudanca',
          texto: versoes.length > 1
            ? 'Sem mudança de regra entre as versões.'
            : 'Sem mudança de regra (versão única).',
        }));
      }
      const lista = el('ol', { classe: 'historico-lista' });
      let anterior = null;
      for (const v of versoes) {
        const estadoInfo = ESTADOS_HISTORICO[v.estado] || ESTADOS_HISTORICO.anterior;
        const badges = [
          el('span', { classe: `selo-mini ${estadoInfo.classe}`, texto: estadoInfo.rotulo }),
        ];
        if (v.mudou_numero) {
          badges.push(el('span', { classe: 'selo-mini mudou', texto: 'Número alterado' }));
        }
        const meta = el('div', { classe: 'historico-meta' }, [
          el('span', { classe: 'historico-versao', texto: `v${v.versao}` }),
          el('span', { classe: 'historico-vigencia', texto: formatarVigenciaHistorico(v.inicio, v.fim) }),
          el('span', { classe: 'historico-selos' }, badges),
        ]);
        const paragrafoTexto = (v.mudou_numero && anterior)
          ? construirTextoComNumerosDestacados(v.texto, anterior.texto)
          : el('p', { classe: 'historico-texto', texto: v.texto || '' });
        const classesItem = `historico-item ${v.estado || 'anterior'}${v.mudou_numero ? ' mudou-numero' : ''}`;
        lista.appendChild(el('li', { classe: classesItem }, [meta, paragrafoTexto]));
        anterior = v;
      }
      filhos.push(lista);
      container.replaceChildren(...filhos);
      return true;
    } catch (e) {
      container.replaceChildren(el('p', { classe: 'historico-erro', texto: 'Não consegui falar com o servidor para carregar o histórico. Tente de novo.' }));
      return false;
    }
  }

  /* ---------- feedback por resposta (X3) ---------- */

  function blocoFeedback(dados, onUtilConfirmado) {
    contadorFeedback += 1;
    const sufixo = contadorFeedback;
    const idCampo = `feedback-comentario-${sufixo}`;
    const idAviso = `feedback-aviso-${sufixo}`;
    const idContador = `feedback-contador-${sufixo}`;
    const idStatus = `feedback-estado-${sufixo}`;

    let enviado = false;
    let enviandoFeedback = false;

    const botaoSim = el('button', {
      classe: 'botao-feedback',
      attrs: { type: 'button', 'aria-pressed': 'false' },
    }, [
      icone('polegarCima', 15),
      el('span', { texto: 'Ajudou' }),
    ]);

    const botaoNao = el('button', {
      classe: 'botao-feedback',
      attrs: { type: 'button', 'aria-pressed': 'false' },
    }, [
      icone('polegarBaixo', 15),
      el('span', { texto: 'Não ajudou' }),
    ]);

    const statusEl = el('p', { classe: 'feedback-estado', attrs: { id: idStatus, 'aria-live': 'polite' } });

    const campoComentario = el('textarea', {
      classe: 'feedback-textarea',
      attrs: {
        id: idCampo,
        maxlength: String(MAX_COMENTARIO),
        rows: '2',
        'aria-describedby': `${idAviso} ${idContador}`,
        placeholder: 'Conte em poucas palavras o que faltou…',
      },
    });
    const contadorComentario = el('span', {
      classe: 'contador',
      texto: `0/${MAX_COMENTARIO}`,
      attrs: { id: idContador, 'aria-live': 'off' },
    });
    const botaoEnviarRetorno = el('button', {
      classe: 'enviar botao-compacto',
      texto: 'Enviar retorno',
      attrs: { type: 'submit' },
    });
    const botaoCancelar = el('button', {
      classe: 'botao-secundario',
      texto: 'Cancelar',
      attrs: { type: 'button' },
    });

    const formNegativo = el('form', { classe: 'feedback-form', attrs: { hidden: '', novalidate: '' } }, [
      el('label', { classe: 'feedback-label', texto: 'O que faltou? (opcional)', attrs: { for: idCampo } }),
      campoComentario,
      el('div', { classe: 'feedback-rodape-campo' }, [
        el('span', { classe: 'feedback-aviso', texto: 'Não escreva dados pessoais.', attrs: { id: idAviso } }),
        contadorComentario,
      ]),
      el('div', { classe: 'feedback-acoes-form' }, [botaoEnviarRetorno, botaoCancelar]),
    ]);

    campoComentario.addEventListener('input', () => {
      const tam = campoComentario.value.length;
      contadorComentario.textContent = `${tam}/${MAX_COMENTARIO}`;
      contadorComentario.classList.toggle('limite', tam >= MAX_COMENTARIO);
      campoComentario.removeAttribute('aria-invalid');
      campoComentario.setAttribute('aria-describedby', `${idAviso} ${idContador}`);
    });

    function mostrarStatus(texto, erro = false) {
      statusEl.textContent = texto;
      statusEl.classList.toggle('erro', erro);
      if (erro && texto) {
        campoComentario.setAttribute('aria-invalid', 'true');
        campoComentario.setAttribute('aria-describedby', `${idAviso} ${idContador} ${idStatus}`);
      } else {
        campoComentario.removeAttribute('aria-invalid');
        campoComentario.setAttribute('aria-describedby', `${idAviso} ${idContador}`);
      }
    }

    async function enviarFeedback(util, comentario) {
      if (enviado || enviandoFeedback) return;
      enviandoFeedback = true;
      botaoSim.disabled = true;
      botaoNao.disabled = true;
      botaoEnviarRetorno.disabled = true;
      mostrarStatus('Enviando retorno…');

      try {
        const resposta = await fetch('/api/feedback', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            id_resposta: dados.id_resposta,
            util,
            comentario: comentario ? comentario.trim() : null,
          }),
        });
        if (resposta.status === 201 || resposta.status === 409) {
          enviado = true;
          formNegativo.hidden = true;
          botaoSim.setAttribute('aria-pressed', String(util));
          botaoNao.setAttribute('aria-pressed', String(!util));
          mostrarStatus('Obrigado pelo retorno');
          if (util && typeof onUtilConfirmado === 'function') onUtilConfirmado();
          return;
        }
        let mensagem = 'Não consegui enviar seu retorno agora. Tente de novo.';
        if (resposta.status === 422) {
          try {
            const json = await resposta.json();
            if (typeof json.detail === 'string' && json.detail) mensagem = json.detail;
          } catch (e) { /* mantém padrão */ }
        } else if (resposta.status === 429) {
          mensagem = 'Muitos envios em pouco tempo. Aguarde um minuto e tente de novo.';
        }
        mostrarStatus(mensagem, true);
        botaoSim.disabled = false;
        botaoNao.disabled = false;
        botaoEnviarRetorno.disabled = false;
      } catch (e) {
        mostrarStatus('Não consegui falar com o servidor para enviar o retorno. Tente de novo.', true);
        botaoSim.disabled = false;
        botaoNao.disabled = false;
        botaoEnviarRetorno.disabled = false;
      } finally {
        enviandoFeedback = false;
      }
    }

    botaoSim.addEventListener('click', () => {
      if (enviado || enviandoFeedback) return;
      formNegativo.hidden = true;
      botaoSim.setAttribute('aria-pressed', 'true');
      botaoNao.setAttribute('aria-pressed', 'false');
      enviarFeedback(true, null);
    });

    botaoNao.addEventListener('click', () => {
      if (enviado || enviandoFeedback) return;
      const abrindo = formNegativo.hidden;
      formNegativo.hidden = !abrindo;
      botaoNao.setAttribute('aria-pressed', String(abrindo));
      botaoSim.setAttribute('aria-pressed', 'false');
      mostrarStatus('');
      if (abrindo) campoComentario.focus();
    });

    botaoCancelar.addEventListener('click', () => {
      formNegativo.hidden = true;
      botaoNao.setAttribute('aria-pressed', 'false');
      mostrarStatus('');
      botaoNao.focus();
    });

    formNegativo.addEventListener('submit', (evento) => {
      evento.preventDefault();
      enviarFeedback(false, campoComentario.value);
    });

    return {
      botoes: el('div', { classe: 'feedback-botoes', attrs: { role: 'group', 'aria-label': 'Esta resposta ajudou?' } }, [
        botaoSim,
        botaoNao,
      ]),
      complemento: el('div', { classe: 'feedback-complemento' }, [formNegativo, statusEl]),
    };
  }

  /* Remove da resposta só o vazamento técnico de citação do modelo, como
     (doc="regulamento-v2.md", versao="2.0", item="7.2") ou "regulamento-v2.md" solto.
     A fonte de verdade continua nas citações estruturadas (linha de fonte e trechos), que não mudam.
     Função pura: não toca em "item 7.2" escrito em texto corrido, números nem datas. */
  const RE_GRUPO_CITACAO_TECNICA = /\s*[([][^()[\]]*\b(?:doc|vers[aã]o|item)\s*=\s*["'][^()[\]]*[)\]]/gi;
  const RE_ARQUIVO_MD = /["'“”]?\b[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*\.md\b["'“”]?/gi;

  function limparTextoResposta(texto) {
    const original = String(texto ?? '');
    const limpo = original
      .replace(RE_GRUPO_CITACAO_TECNICA, '')
      .replace(RE_ARQUIVO_MD, '')
      .split('\n')
      .map((linha) => linha
        .replace(/[ \t]{2,}/g, ' ')
        .replace(/[ \t]+([.,;:!?…)\]])/g, '$1')
        .trim())
      .join('\n');
    // Se só havia marcação técnica, fica o original: melhor um texto feio que uma resposta vazia.
    return limpo.trim() ? limpo : original;
  }

  window.LinaTexto = Object.freeze({ limparTextoResposta });

  function paragrafosResposta(texto) {
    const bruto = String(texto || '');
    const partes = bruto.split(/\n+/).map((s) => s.trim()).filter(Boolean);
    if (!partes.length) return [el('p', { classe: 'texto', texto: bruto })];
    return partes.map((linha) => el('p', { classe: 'texto', texto: linha }));
  }

  function botaoCopiar(valor, rotuloPadrao, rotuloCopiado) {
    const rotulo = el('span', { texto: rotuloPadrao });
    const botao = el('button', {
      classe: 'botao-copiar',
      attrs: { type: 'button' },
    }, [icone('copiar', 13), rotulo]);
    let temporizador = null;
    botao.addEventListener('click', async () => {
      try {
        if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
          await navigator.clipboard.writeText(String(valor || ''));
        } else {
          return;
        }
        rotulo.textContent = rotuloCopiado;
        estado.textContent = `${rotuloCopiado}.`;
        if (temporizador) clearTimeout(temporizador);
        temporizador = setTimeout(() => {
          rotulo.textContent = rotuloPadrao;
        }, 2000);
      } catch (e) { /* ambiente sem permissão de área de transferência */ }
    });
    return botao;
  }

  function mensagemResposta(dados) {
    const visual = ESTADOS[dados.acao] || ESTADO_PADRAO;
    const imgPose = imagemPoseDecorativa(escolherPoseResposta(dados), 'resposta-pose-img');
    const conteudo = [
      el('div', { classe: 'cabecalho-resposta' }, [
        selo(visual),
        el('span', { classe: 'resposta-pose-bloco', attrs: { 'aria-hidden': 'true' } }, [imgPose]),
      ]),
      ...paragrafosResposta(limparTextoResposta(dados.resposta)),
    ];
    if (dados.acao === 'abster_e_encaminhar') {
      const textoNota = [el('span', { texto: 'Quando a base não tem a regra, a Lina não inventa: encaminha para uma pessoa.' })];
      if (dados.protocolo) textoNota.push(el('span', { classe: 'protocolo', texto: `Protocolo: ${dados.protocolo}` }));
      if (dados.protocolo && dados.codigo_acesso) {
        const href = `/#protocolo=${encodeURIComponent(dados.protocolo)}&codigo=${encodeURIComponent(dados.codigo_acesso)}`;
        const linkCompleto = `${window.location.origin}${href}`;
        // O código só existe nesta resposta: mostrar em texto e oferecer cópia direta para evitar erro de digitação.
        textoNota.push(el('span', { classe: 'protocolo', texto: `Código de acesso: ${dados.codigo_acesso} (anote para consultar depois)` }));
        textoNota.push(el('div', { classe: 'protocolo-acoes-nota' }, [
          el('a', { classe: 'link-protocolo', texto: 'Acompanhar este protocolo', attrs: { href } }),
          botaoCopiar(dados.codigo_acesso, 'Copiar código', 'Código copiado'),
          botaoCopiar(linkCompleto, 'Copiar link', 'Link copiado'),
        ]));
      }
      conteudo.push(el('div', { classe: 'nota enc' }, [icone('encaminhar'), el('span', { classe: 'nota-texto' }, textoNota)]));
    }
    if (dados.motivo_verificador) {
      conteudo.push(el('p', { classe: 'nota discreta' }, [
        icone('verificador'),
        el('span', { texto: 'O verificador barrou uma resposta sem fonte confirmada.' }),
      ]));
    }
    // Toda resposta fecha com a linha de fonte e a data de referência, mesmo sem citações.
    conteudo.push(linhaDeFonte(Array.isArray(dados.citacoes) ? dados.citacoes : [], dados.data_referencia, dados.acao === 'abster_e_encaminhar'));

    const itensAcoes = [];
    let complementoFeedback = null;
    if (dados.id_resposta) {
      const fb = blocoFeedback(dados, () => {
        imgPose.setAttribute('src', POSES_LINA.comemorando.src);
        imgPose.setAttribute('height', String(POSES_LINA.comemorando.h));
        if (!reduzirMovimento.matches) imgPose.classList.add('comemorou');
      });
      itensAcoes.push(fb.botoes);
      complementoFeedback = fb.complemento;
    }
    if (LinaVoz && LinaVoz.suportaLeitura()) {
      const botaoOuvir = el('button', {
        classe: 'botao-ouvir',
        attrs: { type: 'button', 'aria-pressed': 'false' },
      }, [
        icone('som', 16),
        el('span', { classe: 'rotulo-ouvir', texto: 'Ouvir' }),
      ]);
      botaoOuvir.addEventListener('click', () => {
        // O texto da fala é preparado só para o áudio; o texto exibido não muda.
        const dadosFala = { ...dados, resposta: limparTextoResposta(dados.resposta) };
        LinaVoz.falarOuParar(LinaVoz.textoParaFala(dadosFala), botaoOuvir, {
          onAviso: (aviso) => {
            if (vozAviso) vozAviso.textContent = aviso;
          },
        });
      });
      itensAcoes.push(botaoOuvir);
    }
    if (itensAcoes.length) {
      conteudo.push(el('div', { classe: 'acoes-resposta' }, [
        el('div', { classe: 'acoes-resposta-linha' }, itensAcoes),
        complementoFeedback,
      ]));
    }
    return mensagemLina(conteudo, `Resposta da Lina: ${visual.rotulo}`);
  }

  function mensagemErro(tipo, textoServidor) {
    const visual = ERROS[tipo] || ERROS.rede;
    const texto = (tipo === 'indisponivel' && textoServidor) || visual.texto || textoServidor;
    return mensagemLina([
      el('div', { classe: 'cabecalho-resposta' }, [
        selo(visual),
        el('span', { classe: 'resposta-pose-bloco', attrs: { 'aria-hidden': 'true' } }, [
          imagemPoseDecorativa('alerta', 'resposta-pose-img'),
        ]),
      ]),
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

  function atualizarBarraReperguntar() {
    if (!barraReperguntar || !textoReperguntar) return;
    const dataValida = /^\d{4}-\d{2}-\d{2}$/.test(campoData.value);
    const mostrar = !enviando && Boolean(ultimaPergunta) && dataValida && campoData.value !== ultimaDataPergunta;
    barraReperguntar.hidden = !mostrar;
    if (mostrar) {
      textoReperguntar.textContent = `Data alterada para ${formatarData(campoData.value)} (última consulta em ${formatarData(ultimaDataPergunta)}).`;
    } else {
      textoReperguntar.textContent = '';
    }
  }

  function definirEnviando(valor) {
    enviando = valor;
    estado.textContent = valor ? 'A Lina está consultando os documentos…' : '';
    atualizarCompositor();
    atualizarBarraReperguntar();
    if (botaoLimpar) botaoLimpar.disabled = valor;
    if (botaoReperguntar) botaoReperguntar.disabled = valor;
    for (const botao of document.querySelectorAll('.exemplo')) botao.disabled = valor;
  }

  function moverExemplosParaABarra() {
    if (!barraExemplos.hidden) return;
    destinoExemplos.appendChild(listaExemplos);
    if (compositorTopoAcoes) compositorTopoAcoes.hidden = false;
    barraExemplos.hidden = false;
    if (botaoLimpar) botaoLimpar.hidden = false;
    boasVindas.hidden = true;
  }

  function limparConversa() {
    if (enviando) return;
    if (LinaVoz) {
      LinaVoz.pararLeitura();
      LinaVoz.pararDitado();
    }
    for (const item of Array.from(mensagens.querySelectorAll('.mensagem'))) {
      if (item.id !== 'boas-vindas') item.remove();
    }
    boasVindas.querySelector('.balao').appendChild(listaExemplos);
    boasVindas.hidden = false;
    barraExemplos.open = false;
    barraExemplos.hidden = true;
    if (botaoLimpar) botaoLimpar.hidden = true;
    if (compositorTopoAcoes) compositorTopoAcoes.hidden = true;
    ultimaPergunta = '';
    ultimaDataPergunta = '';
    atualizarBarraReperguntar();
    atualizarPalcoBoasVindas('ola', DICA_BOAS_VINDAS_PADRAO, false);
    estado.textContent = 'Conversa limpa.';
    if (!window.matchMedia('(pointer: coarse)').matches) campoPergunta.focus({ preventScroll: true });
  }

  async function perguntar(texto) {
    const pergunta = texto.trim();
    if (enviando || !pergunta || pergunta.length > MAX_PERGUNTA) return;
    if (LinaVoz) {
      LinaVoz.pararLeitura();
      LinaVoz.pararDitado();
    }
    const dataUsada = /^\d{4}-\d{2}-\d{2}$/.test(campoData.value) ? campoData.value : hojeEmSaoPaulo();
    const corpo = { pergunta };
    if (/^\d{4}-\d{2}-\d{2}$/.test(campoData.value)) corpo.data_referencia = campoData.value;

    ultimaPergunta = pergunta;
    ultimaDataPergunta = dataUsada;

    definirEnviando(true);
    moverExemplosParaABarra();
    mensagemVoce(pergunta, dataUsada);
    campoPergunta.value = '';
    atualizarCompositor();
    const espera = mensagemConsultando(dataUsada);
    rolarPara(espera, 'end');

    let novaMensagem;
    try {
      const dados = await chamarApi(corpo);
      if (dados && dados.data_referencia) ultimaDataPergunta = dados.data_referencia;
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

  /* ---------- compositor e atalhos de teclado ---------- */

  function atualizarCompositor() {
    const tamanho = campoPergunta.value.length;
    contador.textContent = `${tamanho}/${MAX_PERGUNTA}`;
    contador.classList.toggle('limite', tamanho >= MAX_PERGUNTA);
    botaoEnviar.disabled = enviando || campoPergunta.value.trim() === '';
    if (barraExemplos && barraExemplos.hidden && tamanho > 0) {
      atualizarPalcoBoasVindas('pensando', 'Pronta para conferir sua dúvida nos documentos vigentes.', true);
    }
    if (tamanho === 0) {
      campoPergunta.style.height = '';
      return;
    }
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
  document.addEventListener('keydown', (evento) => {
    if (evento.key !== '/' || evento.ctrlKey || evento.metaKey || evento.altKey) return;
    const ativo = document.activeElement;
    const tag = ativo ? ativo.tagName : '';
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || (ativo && ativo.isContentEditable)) return;
    evento.preventDefault();
    campoPergunta.focus({ preventScroll: true });
  });
  formulario.addEventListener('submit', (evento) => {
    evento.preventDefault();
    perguntar(campoPergunta.value);
  });

  for (const botao of document.querySelectorAll('.exemplo')) {
    const mostrarPrevia = () => {
      if (!barraExemplos.hidden) return;
      const pose = botao.dataset.pose || 'explicando';
      const dica = botao.dataset.dica || DICA_BOAS_VINDAS_PADRAO;
      atualizarPalcoBoasVindas(pose, dica, true);
    };
    const restaurarPrevia = () => {
      if (!barraExemplos.hidden || campoPergunta.value.length > 0) return;
      atualizarPalcoBoasVindas('ola', DICA_BOAS_VINDAS_PADRAO, false);
    };
    botao.addEventListener('pointerenter', mostrarPrevia);
    botao.addEventListener('focus', mostrarPrevia);
    botao.addEventListener('pointerleave', restaurarPrevia);
    botao.addEventListener('blur', restaurarPrevia);
    botao.addEventListener('click', () => {
      if (enviando) return;
      campoPergunta.value = botao.querySelector('.exemplo-texto').textContent;
      barraExemplos.open = false;
      perguntar(campoPergunta.value);
    });
  }

  /* ---------- data de referência e vitrine interativa ---------- */

  function valorDoAtalho(botao) {
    return botao.dataset.data === 'hoje' ? hojeEmSaoPaulo() : botao.dataset.data;
  }

  function atualizarVersoesDaBase() {
    const iso = campoData.value;
    const valida = /^\d{4}-\d{2}-\d{2}$/.test(iso);
    for (const botao of document.querySelectorAll('.botao-versao-base')) {
      const inicio = botao.dataset.inicio || '';
      const fim = botao.dataset.fim || '';
      const vigente = valida && (!inicio || iso >= inicio) && (!fim || iso <= fim);
      botao.classList.toggle('vigente-ativa', vigente);
      botao.setAttribute('aria-pressed', String(vigente));
    }
  }

  function marcarAtalhos(mostrarPoseComparando = false) {
    if (/^\d{4}-\d{2}-\d{2}$/.test(campoData.value)) {
      const versao = resumoVersaoNaData(campoData.value);
      dataAtiva.textContent = versao
        ? `${versao} vigente em ${formatarData(campoData.value)}`
        : 'Sem regulamento vigente nesta data';
    } else {
      dataAtiva.textContent = '';
    }
    for (const botao of document.querySelectorAll('.atalho')) {
      botao.setAttribute('aria-pressed', String(valorDoAtalho(botao) === campoData.value));
    }
    atualizarVersoesDaBase();
    atualizarBarraReperguntar();
    if (mostrarPoseComparando && barraExemplos && barraExemplos.hidden && /^\d{4}-\d{2}-\d{2}$/.test(campoData.value)) {
      const versao = resumoVersaoNaData(campoData.value);
      atualizarPalcoBoasVindas(
        'comparando',
        `Data ajustada para ${formatarData(campoData.value)} (${versao || 'vigência selecionada'}). Faça uma pergunta para comparar.`,
        true,
      );
    }
  }

  for (const botao of document.querySelectorAll('.atalho')) {
    botao.addEventListener('click', () => {
      campoData.value = valorDoAtalho(botao);
      marcarAtalhos(true);
    });
  }
  for (const botao of document.querySelectorAll('.botao-versao-base')) {
    botao.addEventListener('click', () => {
      const alvo = botao.dataset.irData === 'hoje' ? hojeEmSaoPaulo() : botao.dataset.irData;
      if (!alvo) return;
      campoData.value = alvo;
      marcarAtalhos(true);
    });
  }
  campoData.addEventListener('input', () => marcarAtalhos(true));
  if (botaoReperguntar) {
    botaoReperguntar.addEventListener('click', () => {
      if (ultimaPergunta && !enviando) perguntar(ultimaPergunta);
    });
  }
  if (botaoLimpar) {
    botaoLimpar.addEventListener('click', limparConversa);
  }

  /* ---------- consulta de protocolo (X1) ---------- */

  function abrirPainelProtocolo(focarCampo = false) {
    if (!painelProtocolo) return;
    painelProtocolo.hidden = false;
    if (botaoAbrirProtocolo) botaoAbrirProtocolo.setAttribute('aria-expanded', 'true');
    rolarPara(painelProtocolo, 'start');
    if (focarCampo && campoProtocolo) campoProtocolo.focus({ preventScroll: true });
  }

  function fecharPainelProtocolo() {
    if (!painelProtocolo) return;
    painelProtocolo.hidden = true;
    if (botaoAbrirProtocolo) {
      botaoAbrirProtocolo.setAttribute('aria-expanded', 'false');
      botaoAbrirProtocolo.focus();
    }
  }

  function mostrarNotaProtocolo(classe, iconeNome, texto) {
    if (!resultadoProtocolo) return;
    resultadoProtocolo.replaceChildren(
      el('p', { classe: `nota ${classe}` }, [
        icone(iconeNome),
        el('span', { texto }),
      ]),
    );
  }

  function renderizarResultadoProtocolo(dados, codigoAtual) {
    if (!resultadoProtocolo) return;
    const respondido = dados.status === 'respondido';
    const seloStatus = respondido
      ? selo({ classe: 'ok', rotulo: 'Respondido pela equipe', icone: 'fonte' })
      : selo({ classe: 'enc', rotulo: 'Aguardando resposta', icone: 'encaminhar' });

    const botaoAtualizar = el('button', {
      classe: 'botao-secundario',
      texto: 'Atualizar status',
      attrs: { type: 'button' },
    });
    botaoAtualizar.addEventListener('click', () => {
      consultarProtocolo(dados.protocolo, codigoAtual);
    });

    const linhasMeta = [];
    if (dados.criado_em) linhasMeta.push(`Aberto em ${formatarDataHora(dados.criado_em)}`);
    if (respondido && dados.respondido_em) linhasMeta.push(`Respondido em ${formatarDataHora(dados.respondido_em)}`);

    const corpo = [
      el('div', { classe: 'protocolo-resultado-topo' }, [
        el('span', { classe: 'protocolo', texto: `Protocolo ${dados.protocolo}` }),
        seloStatus,
        botaoAtualizar,
      ]),
    ];
    if (linhasMeta.length) {
      corpo.push(el('p', { classe: 'protocolo-datas', texto: linhasMeta.join(' · ') }));
    }
    if (respondido && dados.resposta_humana) {
      corpo.push(el('div', { classe: 'protocolo-resposta-equipe' }, [
        el('p', { classe: 'protocolo-resposta-rotulo', texto: 'Resposta da equipe' }),
        el('p', { classe: 'protocolo-resposta-texto', texto: dados.resposta_humana }),
      ]));
    } else {
      corpo.push(el('p', {
        classe: 'protocolo-aguardando',
        texto: 'Sua dúvida ainda está aguardando resposta da equipe.',
      }));
    }
    resultadoProtocolo.replaceChildren(el('div', { classe: 'protocolo-status-card' }, corpo));
  }

  function limparErroProtocolo() {
    for (const campo of [campoProtocolo, campoCodigo]) {
      if (!campo) continue;
      campo.removeAttribute('aria-invalid');
      campo.removeAttribute('aria-describedby');
    }
  }

  async function consultarProtocolo(protocoloBruto, codigoBruto) {
    const protocolo = String(protocoloBruto || '').trim();
    const codigo = String(codigoBruto || '').trim();
    limparErroProtocolo();
    if (!protocolo || !codigo) {
      mostrarNotaProtocolo('info', 'info', 'Informe o número do protocolo e o código de acesso.');
      if (!protocolo && campoProtocolo) {
        campoProtocolo.setAttribute('aria-invalid', 'true');
        campoProtocolo.setAttribute('aria-describedby', 'resultado-protocolo');
      }
      if (!codigo && campoCodigo) {
        campoCodigo.setAttribute('aria-invalid', 'true');
        campoCodigo.setAttribute('aria-describedby', 'resultado-protocolo');
      }
      if (!protocolo && campoProtocolo) campoProtocolo.focus();
      else if (!codigo && campoCodigo) campoCodigo.focus();
      return;
    }
    if (botaoConsultarProtocolo) botaoConsultarProtocolo.disabled = true;
    resultadoProtocolo.replaceChildren(el('p', { classe: 'protocolo-carregando', texto: 'Consultando o protocolo…' }));
    try {
      const resposta = await fetch(`/api/protocolo/${encodeURIComponent(protocolo)}`, {
        method: 'GET',
        headers: { 'X-Codigo-Acesso': codigo },
      });
      if (resposta.ok) {
        const dados = await resposta.json();
        renderizarResultadoProtocolo(dados, codigo);
        return;
      }
      let detalhe = '';
      try {
        const json = await resposta.json();
        if (typeof json.detail === 'string') detalhe = json.detail;
      } catch (e) { /* sem corpo JSON */ }

      if (resposta.status === 404) {
        mostrarNotaProtocolo('info', 'info', 'Protocolo não encontrado. Confira o número do protocolo e o código de acesso.');
      } else if (resposta.status === 429) {
        mostrarNotaProtocolo('info', 'info', detalhe || 'Muitas tentativas em pouco tempo. Aguarde alguns minutos e tente novamente.');
      } else {
        mostrarNotaProtocolo('erro', 'aviso', detalhe || 'Não consegui consultar o protocolo agora. Tente de novo em instantes.');
      }
    } catch (e) {
      mostrarNotaProtocolo('erro', 'aviso', 'Não consegui falar com o servidor para consultar o protocolo. Tente de novo.');
    } finally {
      if (botaoConsultarProtocolo) botaoConsultarProtocolo.disabled = false;
    }
  }

  function lerFragmentoProtocolo() {
    const hash = window.location.hash || '';
    if (!hash || hash.length <= 1) return;
    const params = new URLSearchParams(hash.slice(1));
    if (!params.has('protocolo') && !params.has('codigo')) return;
    const protocolo = (params.get('protocolo') || '').trim();
    const codigo = (params.get('codigo') || '').trim();
    // Limpa o fragmento da barra de endereço logo após ler para não expor o código no histórico visual.
    try {
      window.history.replaceState(null, '', window.location.pathname + window.location.search);
    } catch (e) { /* ambiente sem history */ }
    if (campoProtocolo) campoProtocolo.value = protocolo;
    if (campoCodigo) campoCodigo.value = codigo;
    abrirPainelProtocolo(!protocolo || !codigo);
    if (protocolo && codigo) {
      consultarProtocolo(protocolo, codigo);
    }
  }

  if (botaoAbrirProtocolo) {
    botaoAbrirProtocolo.addEventListener('click', () => {
      if (painelProtocolo.hidden) abrirPainelProtocolo(true);
      else fecharPainelProtocolo();
    });
  }
  if (botaoFecharProtocolo) {
    botaoFecharProtocolo.addEventListener('click', fecharPainelProtocolo);
  }
  if (formProtocolo) {
    formProtocolo.addEventListener('submit', (evento) => {
      evento.preventDefault();
      consultarProtocolo(campoProtocolo.value, campoCodigo.value);
    });
  }
  if (campoProtocolo) campoProtocolo.addEventListener('input', limparErroProtocolo);
  if (campoCodigo) campoCodigo.addEventListener('input', limparErroProtocolo);
  if (painelProtocolo) {
    painelProtocolo.addEventListener('keydown', (evento) => {
      if (evento.key === 'Escape' && !painelProtocolo.hidden) {
        evento.preventDefault();
        fecharPainelProtocolo();
      }
    });
  }
  window.addEventListener('hashchange', lerFragmentoProtocolo);

  /* ---------- voz da Lina: seletor de voz da leitura ---------- */

  if (LinaVoz && LinaVoz.suportaLeitura()) {
    LinaVoz.ligarSeletorVoz($('voz-escolha'), $('voz-da-lina'));
  }

  /* ---------- ditado por voz (X4) ---------- */

  if (LinaVoz && LinaVoz.suportaDitado() && botaoDitar) {
    botaoDitar.hidden = false;
    botaoDitar.addEventListener('click', () => {
      if (enviando) return;
      LinaVoz.iniciarOuPararDitado({
        onPrimeiroUso(aviso) {
          if (vozAviso) {
            vozAviso.textContent = aviso;
          }
        },
        onInicio() {
          botaoDitar.setAttribute('aria-pressed', 'true');
          if (rotuloDitar) rotuloDitar.textContent = 'Parar';
          if (vozEstado) {
            vozEstado.textContent = 'Ouvindo…';
            vozEstado.classList.remove('erro');
          }
        },
        onResultado(texto) {
          const atual = campoPergunta.value.trim();
          const combinado = atual ? `${atual} ${texto}` : texto;
          campoPergunta.value = combinado.slice(0, MAX_PERGUNTA);
          atualizarCompositor();
          campoPergunta.focus({ preventScroll: true });
          if (vozEstado) {
            vozEstado.textContent = 'Ditado inserido. Revise sua pergunta antes de enviar.';
            vozEstado.classList.remove('erro');
          }
        },
        onErro(mensagem) {
          if (vozEstado) {
            vozEstado.textContent = mensagem;
            vozEstado.classList.add('erro');
          }
        },
        onFim({ recebeuResultado, teveErro }) {
          botaoDitar.setAttribute('aria-pressed', 'false');
          if (rotuloDitar) rotuloDitar.textContent = 'Ditar';
          if (!recebeuResultado && !teveErro && vozEstado) {
            vozEstado.textContent = '';
          }
        },
      });
    });
  }

  campoData.value = hojeEmSaoPaulo();
  marcarAtalhos(false);
  atualizarCompositor();
  lerFragmentoProtocolo();
})();

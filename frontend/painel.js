/* Painel do humano: fila de encaminhamentos e log de respostas. JavaScript puro.
   Segurança: todo texto vindo da API entra com textContent, nunca como marcação HTML.
   O token fica só em sessionStorage (esta aba) e é apagado ao sair. */
(() => {
  'use strict';

  const CHAVE_TOKEN = 'lina_painel_token';
  const TIMEOUT_MS = 30000;
  const SVG_NS = 'http://www.w3.org/2000/svg';

  const $ = (id) => document.getElementById(id);
  const acesso = $('acesso');
  const formAcesso = $('form-acesso');
  const campoToken = $('token');
  const painel = $('painel');
  const acoesSessao = $('acoes-sessao');
  const estado = $('estado-painel');
  const abas = [
    { aba: $('aba-pendentes'), lista: $('lista-pendentes') },
    { aba: $('aba-respondidos'), lista: $('lista-respondidos') },
    { aba: $('aba-log'), lista: $('lista-log') },
    { aba: $('aba-feedback'), lista: $('lista-feedback') },
    { aba: $('aba-uso'), lista: $('lista-uso') },
    { aba: $('aba-incidentes'), lista: $('lista-incidentes') },
  ];
  const seletorJanelaUso = $('janela-uso');
  const conteudoUso = $('conteudo-uso');
  const seletorJanela = $('janela-incidentes');
  const botaoTriagem = $('gerar-triagem');
  const resultadoTriagem = $('resultado-triagem');
  const tabelaEventos = $('tabela-eventos');

  let dados = { pendentes: [], respondidos: [], log: [], feedback: null, uso: null, eventos: [], incidente: null };
  let filtroLogAcao = 'todas';

  /* ---------- utilidades ---------- */

  function el(tag, opcoes = {}, filhos = []) {
    const no = document.createElement(tag);
    if (opcoes.classe) no.className = opcoes.classe;
    if (opcoes.texto !== undefined) no.textContent = String(opcoes.texto);
    for (const [nome, valor] of Object.entries(opcoes.attrs || {})) no.setAttribute(nome, valor);
    for (const filho of filhos) if (filho) no.appendChild(filho);
    return no;
  }

  function lerToken() {
    try { return window.sessionStorage.getItem(CHAVE_TOKEN) || ''; } catch (e) { return ''; }
  }
  function guardarToken(token) {
    try { window.sessionStorage.setItem(CHAVE_TOKEN, token); } catch (e) { /* sem armazenamento: vale só nesta página */ }
  }
  function apagarToken() {
    try { window.sessionStorage.removeItem(CHAVE_TOKEN); } catch (e) { /* nada a apagar */ }
  }

  function formatarData(iso) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(iso || ''));
    return m ? `${m[3]}/${m[2]}/${m[1]}` : String(iso || '—');
  }

  function formatarHora(iso) {
    if (!iso) return '—';
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return String(iso);
    try {
      return d.toLocaleString('pt-BR', { timeZone: 'America/Sao_Paulo', dateStyle: 'short', timeStyle: 'short' });
    } catch (e) {
      return d.toLocaleString('pt-BR');
    }
  }

  function formatarLatencia(s) {
    return typeof s === 'number' ? `${s.toFixed(1).replace('.', ',')} s` : '—';
  }

  function plural(n, singular, pluralForma) {
    return n === 1 ? singular : pluralForma;
  }

  function rotuloJanela(janelaH) {
    if (janelaH === 168) return 'últimos 7 dias';
    return `últimas ${janelaH} h`;
  }

  function mostrar(texto, erro = false) {
    estado.textContent = texto || '';
    estado.classList.toggle('erro', Boolean(erro));
  }

  const ACOES = {
    responder: { classe: 'ok', rotulo: 'Resposta com fonte' },
    abster_e_encaminhar: { classe: 'enc', rotulo: 'Encaminhado para a equipe' },
    manter_fontes: { classe: 'fora', rotulo: 'Pedido fora das regras' },
  };

  const GRAVIDADES = {
    nenhuma: { classe: 'ok', rotulo: 'Sem incidentes' },
    baixa: { classe: 'info', rotulo: 'Gravidade baixa' },
    media: { classe: 'enc', rotulo: 'Gravidade média' },
    alta: { classe: 'erro', rotulo: 'Gravidade alta' },
  };

  const TIPOS_EVENTO = {
    varredura: { classe: 'info', rotulo: 'Varredura' },
    rajada_404: { classe: 'enc', rotulo: 'Rajada de 404' },
    forca_bruta: { classe: 'erro', rotulo: 'Força bruta' },
    bloqueio_ip: { classe: 'erro', rotulo: 'IP bloqueado' },
    entrada_suspeita: { classe: 'fora', rotulo: 'Entrada suspeita' },
    rate_limit: { classe: 'info', rotulo: 'Limite de uso' },
  };

  function selo(classe, rotulo) {
    return el('span', { classe: `selo ${classe}` }, [el('span', { texto: rotulo })]);
  }

  function blocoVazio(texto, pose = 'prancheta') {
    const src = pose === 'comemorando' ? '/assets/lina/lina-comemorando.png' : '/assets/lina/lina-prancheta.png';
    return el('div', { classe: 'vazio' }, [
      el('img', {
        classe: 'vazio-pose',
        attrs: { src, alt: '', 'aria-hidden': 'true', width: '48', height: '72', loading: 'lazy', decoding: 'async' },
      }),
      el('p', { classe: 'vazio-texto', texto }),
    ]);
  }

  /* ---------- API ---------- */

  async function api(caminho, opcoes = {}) {
    const controle = new AbortController();
    const relogio = setTimeout(() => controle.abort(), TIMEOUT_MS);
    try {
      let resposta;
      try {
        resposta = await fetch(caminho, {
          ...opcoes,
          headers: { Authorization: `Bearer ${lerToken()}`, 'Content-Type': 'application/json' },
          signal: controle.signal,
        });
      } catch (e) {
        throw { tipo: 'rede', texto: 'Não consegui falar com o servidor. Tente de novo.' };
      }
      let corpo = null;
      try { corpo = await resposta.json(); } catch (e) { /* sem corpo JSON */ }
      if (resposta.ok) return corpo;
      const detalhe = corpo && typeof corpo.detail === 'string' ? corpo.detail : '';
      if (resposta.status === 401) throw { tipo: 'token', texto: 'Token inválido ou ausente.' };
      throw { tipo: 'http', status: resposta.status, texto: detalhe || 'O servidor não conseguiu atender. Tente de novo.' };
    } finally {
      clearTimeout(relogio);
    }
  }

  /* ---------- telas ---------- */

  function definirErroToken(temErro) {
    if (temErro) {
      campoToken.setAttribute('aria-invalid', 'true');
      campoToken.setAttribute('aria-describedby', 'ajuda-token estado-painel');
    } else {
      campoToken.removeAttribute('aria-invalid');
      campoToken.setAttribute('aria-describedby', 'ajuda-token');
    }
  }

  function mostrarAcesso(mensagem, erro) {
    painel.hidden = true;
    acoesSessao.hidden = true;
    acesso.hidden = false;
    mostrar(mensagem, erro);
    definirErroToken(Boolean(erro));
    campoToken.focus();
  }

  function mostrarPainel() {
    definirErroToken(false);
    acesso.hidden = true;
    painel.hidden = false;
    acoesSessao.hidden = false;
  }

  function cartaoDoEncaminhamento(item) {
    const respondido = item.status === 'respondido';
    const motivo = item.motivo_verificador
      ? `O verificador barrou a resposta: ${item.motivo_verificador}`
      : 'A base não tem a regra (a Lina se absteve).';
    const filhos = [
      el('div', { classe: 'cartao-topo' }, [
        el('span', { classe: 'cartao-protocolo', texto: item.id }),
        selo(respondido ? 'ok' : 'enc', respondido ? 'Respondido' : 'Pendente'),
        el('span', { classe: 'cartao-hora', texto: formatarHora(item.criado_em || item.quando) }),
      ]),
      el('p', { classe: 'cartao-pergunta', texto: item.pergunta }),
      el('p', { classe: 'cartao-meta', texto: `Data de referência: ${formatarData(item.data_referencia)} · Motivo: ${motivo}` }),
    ];
    if (respondido) {
      filhos.push(el('p', { classe: 'cartao-nota' }, [
        el('strong', { texto: `Respondido em ${formatarHora(item.respondido_em)}: ` }),
        el('span', { texto: item.nota || '' }),
      ]));
    } else {
      filhos.push(formularioDeNota(item));
    }
    return el('article', { classe: 'cartao', attrs: { 'aria-label': `Protocolo ${item.id}` } }, filhos);
  }

  function formularioDeNota(item) {
    const idCampo = `nota-${item.id}`;
    const idAjuda = `ajuda-nota-${item.id}`;
    const idContador = `contador-nota-${item.id}`;
    const idErro = `erro-nota-${item.id}`;
    const aviso = el('p', {
      classe: 'ajuda-nota-publica',
      attrs: { id: idAjuda },
      texto: 'Esta nota será mostrada à pessoa que consultar o protocolo. Escreva para ela, em linguagem simples.',
    });
    const campo = el('textarea', {
      attrs: {
        id: idCampo,
        rows: '2',
        maxlength: '1000',
        placeholder: 'O que foi respondido à pessoa…',
        'aria-describedby': `${idAjuda} ${idContador}`,
      },
    });
    const contadorNota = el('span', {
      classe: 'contador',
      texto: '0/1000',
      attrs: { id: idContador, 'aria-live': 'off' },
    });
    const rodapeCampo = el('div', { classe: 'nota-rodape-campo' }, [
      el('span', { classe: 'ajuda', texto: 'Não inclua dados pessoais.' }),
      contadorNota,
    ]);
    const erroCampo = el('p', { classe: 'erro-campo', attrs: { id: idErro, role: 'alert' } });
    const botao = el('button', { classe: 'enviar', attrs: { type: 'submit' } }, [el('span', { texto: 'Marcar como respondido' })]);
    const form = el('form', { classe: 'form-nota', attrs: { novalidate: '' } }, [
      el('label', { texto: 'Nota', attrs: { for: idCampo } }),
      aviso,
      campo,
      rodapeCampo,
      erroCampo,
      botao,
    ]);
    campo.addEventListener('input', () => {
      const tam = campo.value.length;
      contadorNota.textContent = `${tam}/1000`;
      contadorNota.classList.toggle('limite', tam >= 1000);
      if (erroCampo.textContent) {
        erroCampo.textContent = '';
        campo.removeAttribute('aria-invalid');
        campo.setAttribute('aria-describedby', `${idAjuda} ${idContador}`);
      }
    });
    form.addEventListener('submit', async (evento) => {
      evento.preventDefault();
      const nota = campo.value.trim();
      if (!nota) {
        const msg = 'Escreva uma nota sobre o que foi respondido.';
        erroCampo.textContent = msg;
        campo.setAttribute('aria-invalid', 'true');
        campo.setAttribute('aria-describedby', `${idAjuda} ${idContador} ${idErro}`);
        mostrar(msg, true);
        campo.focus();
        return;
      }
      erroCampo.textContent = '';
      campo.removeAttribute('aria-invalid');
      campo.setAttribute('aria-describedby', `${idAjuda} ${idContador}`);
      botao.disabled = true;
      try {
        await api(`/api/painel/fila/${encodeURIComponent(item.id)}/responder`, { method: 'POST', body: JSON.stringify({ nota }) });
        mostrar(`Protocolo ${item.id} marcado como respondido.`);
        await carregar();
      } catch (erro) {
        tratarErro(erro);
        botao.disabled = false;
        if (erro && erro.status === 409) await carregar();
      }
    });
    return form;
  }

  function listaDeCartoes(itens, vazio, pose = 'prancheta') {
    if (!itens.length) return blocoVazio(vazio, pose);
    return el('div', {}, itens.map(cartaoDoEncaminhamento));
  }

  function tabelaDoLog(registros) {
    if (!registros.length) return blocoVazio('Ainda não há respostas registradas.');
    const colunas = ['Horário', 'Ação', 'Pergunta', 'Referência', 'Citações', 'Modelo', 'Latência', 'Protocolo'];
    const cabecalho = el('tr', {}, colunas.map((c) => el('th', { texto: c, attrs: { scope: 'col' } })));
    const linhas = registros.map((r) => {
      const acao = ACOES[r.acao] || { classe: 'info', rotulo: r.acao || '—' };
      const citacoes = (r.citacoes || []).map((c) => `${c.doc} ${c.item}`).join(', ') || '—';
      return el('tr', {}, [
        el('td', { classe: 'nowrap', texto: formatarHora(r.quando) }),
        el('td', {}, [selo(acao.classe, acao.rotulo)]),
        el('td', { classe: 'celula-pergunta', texto: r.pergunta }),
        el('td', { classe: 'nowrap', texto: formatarData(r.data_referencia) }),
        el('td', { texto: citacoes }),
        el('td', { texto: r.modelo || '—' }),
        el('td', { classe: 'nowrap', texto: formatarLatencia(r.latencia_s) }),
        el('td', { classe: 'nowrap', texto: r.protocolo || '—' }),
      ]);
    });
    const tabela = el('table', { classe: 'tabela-log' }, [
      el('caption', { texto: `Últimas ${registros.length} respostas, da mais recente para a mais antiga` }),
      el('thead', {}, [cabecalho]),
      el('tbody', {}, linhas),
    ]);
    return el('div', { classe: 'tabela-rolavel', attrs: { tabindex: '0', role: 'region', 'aria-label': 'Últimas respostas (role a tabela na horizontal)' } }, [tabela]);
  }

  function secaoLog(registros) {
    if (!registros.length) return blocoVazio('Ainda não há respostas registradas.');
    const opcoes = [
      ['todas', 'Todas', registros.length],
      ['responder', 'Resposta com fonte', registros.filter((r) => r.acao === 'responder').length],
      ['abster_e_encaminhar', 'Encaminhado para a equipe', registros.filter((r) => r.acao === 'abster_e_encaminhar').length],
      ['manter_fontes', 'Pedido fora das regras', registros.filter((r) => r.acao === 'manter_fontes').length],
    ];
    const barraFiltros = el('div', { classe: 'filtros-log', attrs: { role: 'group', 'aria-label': 'Filtrar respostas por ação' } },
      opcoes.map(([chave, rotulo, contagem]) => {
        const btn = el('button', {
          classe: 'filtro-acao',
          texto: `${rotulo} (${contagem})`,
          attrs: { type: 'button', 'aria-pressed': String(filtroLogAcao === chave) },
        });
        btn.addEventListener('click', () => {
          filtroLogAcao = chave;
          atualizarAbaLog();
        });
        return btn;
      }),
    );
    const filtrados = filtroLogAcao === 'todas' ? registros : registros.filter((r) => r.acao === filtroLogAcao);
    const corpo = filtrados.length
      ? tabelaDoLog(filtrados)
      : blocoVazio('Nenhuma resposta registrada nesta ação.');
    return el('div', {}, [barraFiltros, corpo]);
  }

  function atualizarAbaLog() {
    const listaLog = abas[2].lista;
    listaLog.textContent = '';
    listaLog.appendChild(secaoLog(dados.log));
  }

  function filtrarEventosPorJanela(eventos, janelaH) {
    const horas = Number(janelaH) || 24;
    const limiteMs = Date.now() - horas * 3600 * 1000;
    return (eventos || []).filter((e) => {
      if (!e || !e.criado_em) return true;
      const ts = Date.parse(e.criado_em);
      return Number.isNaN(ts) || ts >= limiteMs;
    });
  }

  function tabelaDosEventos(eventos, totalGeral = 0, janelaH = 24) {
    if (!eventos.length) {
      const msg = totalGeral > 0
        ? `Nenhum evento de segurança nas ${rotuloJanela(Number(janelaH) || 24)}.`
        : 'Nenhum evento de segurança registrado ainda.';
      return blocoVazio(msg, 'comemorando');
    }
    const colunas = ['Horário', 'Tipo', 'IP', 'Rota', 'Status', 'Detalhe'];
    const cabecalho = el('tr', {}, colunas.map((c) => el('th', { texto: c, attrs: { scope: 'col' } })));
    const linhas = eventos.map((e) => {
      const tipo = TIPOS_EVENTO[e.tipo] || { classe: 'info', rotulo: e.tipo || '—' };
      const celulaDetalhe = el('td', { classe: 'celula-detalhe' }, [el('span', { texto: e.detalhe || '—' })]);
      if (e.amostra) {
        celulaDetalhe.appendChild(el('div', { classe: 'evento-amostra', texto: `Amostra: ${e.amostra}` }));
      }
      return el('tr', {}, [
        el('td', { classe: 'nowrap', texto: formatarHora(e.criado_em) }),
        el('td', {}, [selo(tipo.classe, tipo.rotulo)]),
        el('td', { classe: 'nowrap', texto: e.ip || '—' }),
        el('td', { classe: 'celula-rota', texto: `${e.metodo || ''} ${e.rota || '—'}`.trim() }),
        el('td', { classe: 'nowrap', texto: e.status !== undefined ? String(e.status) : '—' }),
        celulaDetalhe,
      ]);
    });
    const tabela = el('table', { classe: 'tabela-log' }, [
      el('caption', { texto: `Eventos de segurança (${rotuloJanela(Number(janelaH) || 24)}): ${eventos.length}, do mais recente para o mais antigo` }),
      el('thead', {}, [cabecalho]),
      el('tbody', {}, linhas),
    ]);
    return el('div', { classe: 'tabela-rolavel', attrs: { tabindex: '0', role: 'region', 'aria-label': 'Eventos de segurança recentes (role a tabela na horizontal)' } }, [tabela]);
  }

  function atualizarTabelaEventos() {
    const janela = Number(seletorJanela.value) || 24;
    const filtrados = filtrarEventosPorJanela(dados.eventos, janela);
    const badgeIncidentes = $('n-incidentes');
    badgeIncidentes.textContent = String(filtrados.length);
    badgeIncidentes.classList.toggle('ativa', filtrados.length > 0);
    tabelaEventos.textContent = '';
    tabelaEventos.appendChild(tabelaDosEventos(filtrados, dados.eventos.length, janela));
  }

  function blocoListaAlerta(titulo, itens, textoVazio) {
    const filhos = [el('h3', { classe: 'alerta-subtitulo', texto: titulo })];
    if (itens && itens.length) {
      filhos.push(el('ul', { classe: 'alerta-lista' }, itens.map((item) => el('li', { texto: item }))));
    } else {
      filhos.push(el('p', { classe: 'ajuda', texto: textoVazio }));
    }
    return el('div', { classe: 'alerta-bloco' }, filhos);
  }

  function desenharTriagem(alerta) {
    resultadoTriagem.textContent = '';
    if (!alerta) {
      resultadoTriagem.appendChild(el('p', { classe: 'ajuda', texto: 'Escolha a janela e use "Gerar triagem" para analisar os eventos.' }));
      return;
    }
    const grav = GRAVIDADES[alerta.gravidade] || { classe: 'info', rotulo: alerta.gravidade || '—' };
    const ehIA = alerta.origem === 'llm';
    const rotuloOrigem = ehIA ? 'Origem: IA' : 'Origem: regra';
    const nEv = Number(alerta.eventos_analisados || 0);
    const metaPartes = [
      `${nEv} ${nEv === 1 ? 'evento analisado' : 'eventos analisados'}`,
      `janela de ${alerta.janela_h} h`,
    ];
    if (alerta.modelo) metaPartes.push(`modelo: ${alerta.modelo}`);

    resultadoTriagem.appendChild(
      el('div', { classe: 'alerta-topo' }, [
        selo(grav.classe, grav.rotulo),
        selo(ehIA ? 'fora' : 'info', rotuloOrigem),
        el('span', { classe: 'cartao-hora', texto: `Gerado em ${formatarHora(alerta.gerado_em)}` }),
      ])
    );
    resultadoTriagem.appendChild(el('p', { classe: 'alerta-meta', texto: metaPartes.join(' · ') }));
    resultadoTriagem.appendChild(el('p', { classe: 'alerta-resumo', texto: alerta.resumo || '' }));
    resultadoTriagem.appendChild(
      el('div', { classe: 'alerta-colunas' }, [
        blocoListaAlerta('Onde olhar', alerta.onde_olhar, 'Nenhum ponto de atenção na janela selecionada.'),
        blocoListaAlerta('Ação imediata', alerta.acao_imediata, 'Nenhuma ação imediata sugerida.'),
      ])
    );
  }

  function cartaoDeMetrica(rotulo, valor, frase, seloExtra) {
    const topo = el('div', { classe: 'metrica-topo' }, [
      el('span', { classe: 'metrica-rotulo', texto: rotulo }),
      seloExtra || null,
    ]);
    return el('article', { classe: 'metrica-cartao' }, [
      topo,
      el('p', { classe: 'metrica-valor', texto: valor }),
      el('p', { classe: 'metrica-frase', texto: frase }),
    ]);
  }

  function secaoFeedback(feedback) {
    if (!feedback || !feedback.total) {
      return blocoVazio(
        'Nenhum retorno registrado ainda. Quando alguém marcar "Ajudou" ou "Não ajudou" no chat, o resumo aparece aqui.',
      );
    }

    const total = Number(feedback.total || 0);
    const uteis = Number(feedback.uteis || 0);
    const porAcao = feedback.por_acao || {};
    const negativos = Array.isArray(feedback.recentes_negativos) ? feedback.recentes_negativos : [];

    const resumoGeral = el('section', { classe: 'cartao feedback-resumo-geral', attrs: { 'aria-label': 'Resumo geral dos retornos' } }, [
      el('h2', { classe: 'triagem-titulo', texto: 'Retorno das respostas' }),
      el('p', { classe: 'metrica-valor', texto: `${uteis}/${total}` }),
      el('p', {
        classe: 'metrica-frase',
        texto: `${uteis} de ${total} ${plural(total, 'resposta foi marcada como útil', 'respostas foram marcadas como úteis')}.`,
      }),
    ]);

    const ordemAcoes = ['responder', 'abster_e_encaminhar', 'manter_fontes'];
    const extras = Object.keys(porAcao).filter((a) => !ordemAcoes.includes(a) && porAcao[a] && porAcao[a].N > 0);
    const cartoesAcao = [...ordemAcoes, ...extras].map((chave) => {
      const bucket = porAcao[chave] || { n: 0, N: 0 };
      const n = Number(bucket.n || 0);
      const N = Number(bucket.N || 0);
      const acao = ACOES[chave] || { classe: 'info', rotulo: chave };
      const frase = N === 0
        ? 'Nenhum retorno nesta ação.'
        : `${n} de ${N} ${plural(N, 'retorno disse que ajudou', 'retornos disseram que ajudou')}.`;
      return cartaoDeMetrica('Taxa de "ajudou"', `${n}/${N}`, frase, selo(acao.classe, acao.rotulo));
    });

    const tituloNegativos = el('h2', {
      classe: 'secao-subtitulo',
      texto: `Respostas marcadas como "não ajudou" (${negativos.length})`,
    });

    let listaNegativos;
    if (!negativos.length) {
      listaNegativos = blocoVazio('Nenhum retorno "não ajudou" registrado.', 'comemorando');
    } else {
      listaNegativos = el('div', {}, negativos.map((item) => {
        const acao = ACOES[item.acao] || { classe: 'info', rotulo: item.acao || '—' };
        const topo = el('div', { classe: 'cartao-topo' }, [
          selo(acao.classe, acao.rotulo),
          item.id_resposta ? el('span', { classe: 'cartao-protocolo', texto: item.id_resposta }) : null,
          el('span', { classe: 'cartao-hora', texto: formatarHora(item.criado_em) }),
        ]);
        const blocoPergunta = el('div', { classe: 'feedback-bloco' }, [
          el('p', { classe: 'feedback-bloco-rotulo', texto: 'Pergunta' }),
          el('p', { classe: 'feedback-bloco-texto', texto: item.pergunta || '—' }),
        ]);
        const blocoResposta = el('div', { classe: 'feedback-bloco' }, [
          el('p', { classe: 'feedback-bloco-rotulo', texto: 'Resposta da Lina' }),
          el('p', { classe: 'feedback-bloco-texto', texto: item.resposta || '—' }),
        ]);
        const blocoComentario = item.comentario
          ? el('p', { classe: 'feedback-comentario' }, [
              el('strong', { texto: 'Comentário da pessoa: ' }),
              el('span', { texto: item.comentario }),
            ])
          : el('p', { classe: 'ajuda feedback-bloco', texto: 'Sem comentário.' });
        return el('article', { classe: 'cartao', attrs: { 'aria-label': `Retorno negativo ${item.id_resposta || ''}`.trim() } }, [
          topo,
          blocoPergunta,
          blocoResposta,
          blocoComentario,
        ]);
      }));
    }

    return el('div', {}, [
      resumoGeral,
      el('div', { classe: 'feedback-grade' }, cartoesAcao),
      tituloNegativos,
      listaNegativos,
    ]);
  }

  function blocoContagem(titulo, mapa, vazio, formatarValor) {
    const entradas = Object.entries(mapa || {});
    const filhos = [el('h3', { classe: 'triagem-titulo', texto: titulo })];
    if (!entradas.length) {
      filhos.push(el('p', { classe: 'ajuda', texto: vazio }));
    } else {
      filhos.push(
        el('ul', { classe: 'lista-contagem' }, entradas.map(([chave, n]) => el('li', {}, [
          el('span', { classe: 'lista-contagem-chave', texto: chave }),
          el('span', { classe: 'lista-contagem-valor', texto: formatarValor(Number(n || 0)) }),
        ])))
      );
    }
    return el('section', { classe: 'cartao uso-bloco' }, filhos);
  }

  function tabelaDasLacunas(lacunas) {
    const cabecalhoBloco = el('div', { classe: 'lacunas-cabecalho' }, [
      el('h3', { classe: 'triagem-titulo', texto: 'Lacunas da base' }),
      el('p', { classe: 'ajuda', texto: 'Perguntas encaminhadas agrupadas por termos parecidos, com CPF, e-mail e telefone já mascarados.' }),
    ]);
    if (!lacunas || !lacunas.length) {
      return el('section', {}, [
        cabecalhoBloco,
        blocoVazio('Nenhuma lacuna identificada nesta janela.', 'comemorando'),
      ]);
    }
    const colunas = ['Termos', 'Perguntas', 'Exemplos (mascarados)'];
    const cab = el('tr', {}, colunas.map((c) => el('th', { texto: c, attrs: { scope: 'col' } })));
    const linhas = lacunas.map((item) => {
      const termos = Array.isArray(item.termos) && item.termos.length ? item.termos.join(', ') : '—';
      const exemplos = Array.isArray(item.exemplos) ? item.exemplos : [];
      const celulaExemplos = el('td', { classe: 'celula-exemplos' }, [
        exemplos.length
          ? el('ul', { classe: 'lacuna-exemplos' }, exemplos.map((ex) => el('li', { texto: ex })))
          : el('span', { texto: '—' }),
      ]);
      return el('tr', {}, [
        el('td', { classe: 'celula-termos', texto: termos }),
        el('td', { classe: 'nowrap', texto: String(item.n || 0) }),
        celulaExemplos,
      ]);
    });
    const tabela = el('table', { classe: 'tabela-log' }, [
      el('caption', { texto: 'Lacunas da base na janela selecionada, da mais frequente para a menos frequente' }),
      el('thead', {}, [cab]),
      el('tbody', {}, linhas),
    ]);
    const rolavel = el('div', {
      classe: 'tabela-rolavel',
      attrs: { tabindex: '0', role: 'region', 'aria-label': 'Lacunas da base (role a tabela na horizontal)' },
    }, [tabela]);
    return el('section', {}, [cabecalhoBloco, rolavel]);
  }

  function desenharUso(uso) {
    conteudoUso.textContent = '';
    if (!uso) {
      conteudoUso.appendChild(blocoVazio('Selecione uma janela para ver as métricas de uso.'));
      return;
    }

    const total = Number(uso.total || 0);
    const janelaTexto = rotuloJanela(Number(uso.janela_h || 24));

    if (total === 0) {
      conteudoUso.appendChild(blocoVazio(`Nenhuma pergunta registrada (${janelaTexto}).`));
      if (uso.feedback && uso.feedback.N > 0) {
        const fb = uso.feedback;
        conteudoUso.appendChild(
          el('div', { classe: 'uso-grade' }, [
            cartaoDeMetrica(
              'Retornos na janela',
              `${fb.n}/${fb.N}`,
              `${fb.n} de ${fb.N} ${plural(fb.N, 'retorno disse que ajudou', 'retornos disseram que ajudou')}.`
            ),
          ])
        );
      }
      return;
    }

    const porAcao = uso.por_acao || {};
    const resp = porAcao.responder || { n: 0, N: total };
    const enc = porAcao.abster_e_encaminhar || { n: 0, N: total };
    const fora = porAcao.manter_fontes || { n: 0, N: total };
    const lat = uso.latencia_s || {};

    const cartaoLatencia = el('article', { classe: 'metrica-cartao' }, [
      el('div', { classe: 'metrica-topo' }, [el('span', { classe: 'metrica-rotulo', texto: 'Latência das respostas' })]),
      el('div', { classe: 'metrica-latencia' }, [
        el('div', { classe: 'metrica-latencia-item' }, [
          el('span', { classe: 'metrica-latencia-label', texto: 'p50 (mediana)' }),
          el('span', { classe: 'metrica-valor', texto: formatarLatencia(lat.p50) }),
        ]),
        el('div', { classe: 'metrica-latencia-item' }, [
          el('span', { classe: 'metrica-latencia-label', texto: 'p95' }),
          el('span', { classe: 'metrica-valor', texto: formatarLatencia(lat.p95) }),
        ]),
      ]),
      el('p', { classe: 'metrica-frase', texto: 'Tempo entre receber a pergunta e devolver a resposta.' }),
    ]);

    const cartoes = [
      cartaoDeMetrica(
        'Total de perguntas',
        String(total),
        `${total} ${plural(total, 'pergunta registrada', 'perguntas registradas')} (${janelaTexto}).`
      ),
      cartaoDeMetrica(
        'Com fonte',
        `${resp.n}/${resp.N}`,
        `${resp.n} de ${resp.N} ${plural(resp.N, 'pergunta teve resposta com fonte', 'perguntas tiveram resposta com fonte')}.`,
        selo('ok', ACOES.responder.rotulo)
      ),
      cartaoDeMetrica(
        'Encaminhamentos',
        `${enc.n}/${enc.N}`,
        `${enc.n} de ${enc.N} ${plural(enc.N, 'pergunta virou encaminhamento', 'perguntas viraram encaminhamento')}.`,
        selo('enc', ACOES.abster_e_encaminhar.rotulo)
      ),
      cartaoDeMetrica(
        'Fora das regras',
        `${fora.n}/${fora.N}`,
        `${fora.n} de ${fora.N} ${plural(fora.N, 'pergunta foi pedido fora das regras', 'perguntas foram pedidos fora das regras')}.`,
        selo('fora', ACOES.manter_fontes.rotulo)
      ),
      cartaoLatencia,
    ];

    if (uso.feedback !== null && uso.feedback !== undefined) {
      const fb = uso.feedback;
      const fraseFb = fb.N === 0
        ? 'Nenhum retorno nesta janela.'
        : `${fb.n} de ${fb.N} ${plural(fb.N, 'retorno disse que ajudou', 'retornos disseram que ajudou')}.`;
      cartoes.push(cartaoDeMetrica('Retornos na janela', `${fb.n}/${fb.N}`, fraseFb));
    }

    conteudoUso.appendChild(el('div', { classe: 'uso-grade' }, cartoes));
    conteudoUso.appendChild(
      el('div', { classe: 'uso-colunas' }, [
        blocoContagem(
          'Modelos usados',
          uso.modelos,
          'Nenhum modelo registrado nesta janela.',
          (n) => `${n} de ${total}`
        ),
        blocoContagem(
          'Bloqueios do verificador',
          uso.bloqueios_verificador,
          'Nenhum bloqueio do verificador nesta janela.',
          (n) => `${n} ${plural(n, 'bloqueio', 'bloqueios')}`
        ),
      ])
    );
    conteudoUso.appendChild(tabelaDasLacunas(uso.lacunas));
  }

  function desenhar() {
    const badgePendentes = $('n-pendentes');
    badgePendentes.textContent = String(dados.pendentes.length);
    badgePendentes.classList.toggle('ativa', dados.pendentes.length > 0);
    $('n-respondidos').textContent = String(dados.respondidos.length);
    $('n-feedback').textContent = String(dados.feedback ? Number(dados.feedback.total || 0) : 0);
    const [pend, resp, log, fb] = abas.map((a) => a.lista);
    for (const lista of [pend, resp, log, fb]) lista.textContent = '';
    pend.appendChild(listaDeCartoes(dados.pendentes, 'Nenhuma dúvida pendente. Quando a Lina encaminhar uma, ela aparece aqui.', 'comemorando'));
    resp.appendChild(listaDeCartoes(dados.respondidos, 'Nenhum encaminhamento respondido ainda.'));
    log.appendChild(secaoLog(dados.log));
    fb.appendChild(secaoFeedback(dados.feedback));
    desenharUso(dados.uso);
    atualizarTabelaEventos();
  }

  function selecionarAba(indice, focar) {
    abas.forEach((a, i) => {
      const ativa = i === indice;
      a.aba.setAttribute('aria-selected', String(ativa));
      a.aba.tabIndex = ativa ? 0 : -1;
      a.lista.hidden = !ativa;
    });
    if (focar) abas[indice].aba.focus();
  }

  abas.forEach((a, i) => {
    a.aba.addEventListener('click', () => selecionarAba(i, false));
    a.aba.addEventListener('keydown', (evento) => {
      const total = abas.length;
      if (evento.key === 'ArrowRight') { evento.preventDefault(); selecionarAba((i + 1) % total, true); }
      if (evento.key === 'ArrowLeft') { evento.preventDefault(); selecionarAba((i + total - 1) % total, true); }
      if (evento.key === 'Home') { evento.preventDefault(); selecionarAba(0, true); }
      if (evento.key === 'End') { evento.preventDefault(); selecionarAba(total - 1, true); }
    });
  });

  /* ---------- fluxo ---------- */

  function tratarErro(erro) {
    if (erro && erro.tipo === 'token') {
      apagarToken();
      mostrarAcesso('Token inválido ou expirado. Entre de novo.', true);
      return;
    }
    mostrar((erro && erro.texto) || 'Não consegui carregar a área da equipe. Tente de novo em instantes.', true);
  }

  // Cada "Sair" invalida as respostas ainda pendentes: sem isso, um "Atualizar" em voo reabria o painel.
  let sessao = 0;

  async function carregar() {
    const minhaSessao = sessao;
    const janelaUso = Number(seletorJanelaUso.value) || 24;
    // Valida o token primeiro com uma única chamada: evita que um erro de digitação dispare 5 respostas 401 de uma vez
    // e acione o bloqueio de força bruta (SEG_FORCA_BRUTA_MAX=5) na primeira tentativa.
    const fila = await api('/api/painel/fila');
    const [log, eventos, feedback, uso] = await Promise.all([
      api('/api/painel/log?limite=50'),
      api('/api/painel/eventos?limite=50'),
      api('/api/painel/feedback?limite=50'),
      api(`/api/painel/uso?janela_h=${encodeURIComponent(janelaUso)}`),
    ]);
    if (minhaSessao !== sessao) return;
    dados = {
      pendentes: fila.pendentes || [],
      respondidos: fila.respondidos || [],
      log: log.registros || [],
      feedback,
      uso,
      eventos: eventos.eventos || [],
      incidente: dados.incidente,
    };
    desenhar();
    mostrarPainel();
  }

  async function gerarTriagem() {
    const janela = Number(seletorJanela.value) || 24;
    botaoTriagem.disabled = true;
    resultadoTriagem.textContent = '';
    resultadoTriagem.appendChild(el('p', { classe: 'ajuda', texto: 'Analisando os eventos de segurança…' }));
    try {
      const minhaSessao = sessao;
      const alerta = await api(`/api/painel/incidentes?janela_h=${encodeURIComponent(janela)}`);
      if (minhaSessao !== sessao) return;
      dados.incidente = alerta;
      desenharTriagem(alerta);
      mostrar('');
    } catch (erro) {
      tratarErro(erro);
      desenharTriagem(dados.incidente);
    } finally {
      botaoTriagem.disabled = false;
    }
  }

  async function carregarUso() {
    const janela = Number(seletorJanelaUso.value) || 24;
    seletorJanelaUso.disabled = true;
    conteudoUso.textContent = '';
    conteudoUso.appendChild(el('p', { classe: 'ajuda', texto: 'Carregando o uso…' }));
    try {
      const minhaSessao = sessao;
      const uso = await api(`/api/painel/uso?janela_h=${encodeURIComponent(janela)}`);
      if (minhaSessao !== sessao) return;
      dados.uso = uso;
      desenharUso(uso);
      mostrar('');
    } catch (erro) {
      tratarErro(erro);
      desenharUso(dados.uso);
    } finally {
      seletorJanelaUso.disabled = false;
    }
  }

  async function entrar(token) {
    guardarToken(token);
    mostrar('Carregando a área da equipe…');
    try {
      await carregar();
      mostrar('');
    } catch (erro) {
      if (erro && erro.tipo === 'token') {
        apagarToken();
        mostrarAcesso('Token inválido. Confira e tente de novo.', true);
      } else {
        mostrarAcesso((erro && erro.texto) || 'Não consegui carregar a área da equipe. Tente de novo em instantes.', true);
      }
    }
  }

  campoToken.addEventListener('input', () => {
    definirErroToken(false);
  });

  formAcesso.addEventListener('submit', (evento) => {
    evento.preventDefault();
    const token = campoToken.value.trim();
    campoToken.value = '';
    if (!token) {
      mostrar('Digite o token de acesso.', true);
      definirErroToken(true);
      campoToken.focus();
      return;
    }
    definirErroToken(false);
    entrar(token);
  });

  seletorJanelaUso.addEventListener('change', carregarUso);
  seletorJanela.addEventListener('change', atualizarTabelaEventos);
  botaoTriagem.addEventListener('click', gerarTriagem);

  $('atualizar').addEventListener('click', async () => {
    mostrar('Atualizando…');
    try { await carregar(); mostrar('Atualizado.'); } catch (erro) { tratarErro(erro); }
  });

  $('sair').addEventListener('click', () => {
    sessao += 1;
    apagarToken();
    dados = { pendentes: [], respondidos: [], log: [], feedback: null, uso: null, eventos: [], incidente: null };
    filtroLogAcao = 'todas';
    $('n-pendentes').textContent = '0';
    $('n-pendentes').classList.remove('ativa');
    $('n-respondidos').textContent = '0';
    $('n-feedback').textContent = '0';
    $('n-incidentes').textContent = '0';
    $('n-incidentes').classList.remove('ativa');
    desenharTriagem(null);
    desenharUso(null);
    tabelaEventos.textContent = '';
    mostrarAcesso('Você saiu. O token foi apagado desta aba.', false);
  });

  if (lerToken()) {
    entrar(lerToken());
  } else {
    campoToken.focus();
  }
})();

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
    { aba: $('aba-incidentes'), lista: $('lista-incidentes') },
  ];
  const seletorJanela = $('janela-incidentes');
  const botaoTriagem = $('gerar-triagem');
  const resultadoTriagem = $('resultado-triagem');
  const tabelaEventos = $('tabela-eventos');

  let dados = { pendentes: [], respondidos: [], log: [], eventos: [], incidente: null };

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

  function mostrar(texto, erro = false) {
    estado.textContent = texto || '';
    estado.classList.toggle('erro', Boolean(erro));
  }

  const ACOES = {
    responder: { classe: 'ok', rotulo: 'Resposta com fonte' },
    abster_e_encaminhar: { classe: 'enc', rotulo: 'Encaminhado' },
    manter_fontes: { classe: 'fora', rotulo: 'Fora das regras' },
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

  function mostrarAcesso(mensagem, erro) {
    painel.hidden = true;
    acoesSessao.hidden = true;
    acesso.hidden = false;
    mostrar(mensagem, erro);
    campoToken.focus();
  }

  function mostrarPainel() {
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
    return el('article', { classe: 'cartao', attrs: { 'aria-label': `Encaminhamento ${item.id}` } }, filhos);
  }

  function formularioDeNota(item) {
    const idCampo = `nota-${item.id}`;
    const campo = el('textarea', { attrs: { id: idCampo, rows: '2', maxlength: '1000', placeholder: 'O que foi respondido à pessoa' } });
    const botao = el('button', { classe: 'enviar', attrs: { type: 'submit' } }, [el('span', { texto: 'Marcar como respondido' })]);
    const form = el('form', { classe: 'form-nota', attrs: { novalidate: '' } }, [
      el('label', { texto: 'Nota', attrs: { for: idCampo } }),
      campo,
      botao,
    ]);
    form.addEventListener('submit', async (evento) => {
      evento.preventDefault();
      const nota = campo.value.trim();
      if (!nota) {
        mostrar('Escreva uma nota sobre o que foi respondido.', true);
        campo.focus();
        return;
      }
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

  function listaDeCartoes(itens, vazio) {
    if (!itens.length) return el('p', { classe: 'vazio', texto: vazio });
    return el('div', {}, itens.map(cartaoDoEncaminhamento));
  }

  function tabelaDoLog(registros) {
    if (!registros.length) return el('p', { classe: 'vazio', texto: 'Ainda não há respostas registradas.' });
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

  function tabelaDosEventos(eventos) {
    if (!eventos.length) return el('p', { classe: 'vazio', texto: 'Nenhum evento de segurança registrado ainda.' });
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
      el('caption', { texto: `Últimos ${eventos.length} eventos de segurança, do mais recente para o mais antigo` }),
      el('thead', {}, [cabecalho]),
      el('tbody', {}, linhas),
    ]);
    return el('div', { classe: 'tabela-rolavel', attrs: { tabindex: '0', role: 'region', 'aria-label': 'Eventos de segurança recentes (role a tabela na horizontal)' } }, [tabela]);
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
      resultadoTriagem.appendChild(el('p', { classe: 'ajuda', texto: 'Clique em "Gerar triagem" para analisar os eventos da janela selecionada.' }));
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

  function desenhar() {
    $('n-pendentes').textContent = String(dados.pendentes.length);
    $('n-respondidos').textContent = String(dados.respondidos.length);
    $('n-incidentes').textContent = String(dados.eventos.length);
    const [pend, resp, log] = abas.map((a) => a.lista);
    for (const lista of [pend, resp, log]) lista.textContent = '';
    pend.appendChild(listaDeCartoes(dados.pendentes, 'Nenhuma dúvida pendente. Quando a Lina encaminhar uma, ela aparece aqui.'));
    resp.appendChild(listaDeCartoes(dados.respondidos, 'Nenhum encaminhamento respondido ainda.'));
    log.appendChild(tabelaDoLog(dados.log));
    tabelaEventos.textContent = '';
    tabelaEventos.appendChild(tabelaDosEventos(dados.eventos));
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
    mostrar((erro && erro.texto) || 'Algo deu errado. Tente de novo.', true);
  }

  async function carregar() {
    const [fila, log, eventos] = await Promise.all([
      api('/api/painel/fila'),
      api('/api/painel/log?limite=50'),
      api('/api/painel/eventos?limite=50'),
    ]);
    dados = {
      pendentes: fila.pendentes || [],
      respondidos: fila.respondidos || [],
      log: log.registros || [],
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
    resultadoTriagem.appendChild(el('p', { classe: 'ajuda', texto: 'Analisando os eventos de segurança...' }));
    try {
      const alerta = await api(`/api/painel/incidentes?janela_h=${encodeURIComponent(janela)}`);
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

  async function entrar(token) {
    guardarToken(token);
    try {
      await carregar();
      mostrar('');
    } catch (erro) {
      if (erro && erro.tipo === 'token') {
        apagarToken();
        mostrarAcesso('Token inválido. Confira e tente de novo.', true);
      } else {
        mostrarAcesso((erro && erro.texto) || 'Algo deu errado. Tente de novo.', true);
      }
    }
  }

  formAcesso.addEventListener('submit', (evento) => {
    evento.preventDefault();
    const token = campoToken.value.trim();
    campoToken.value = '';
    if (!token) {
      mostrar('Digite o token de acesso.', true);
      campoToken.focus();
      return;
    }
    entrar(token);
  });

  botaoTriagem.addEventListener('click', gerarTriagem);

  $('atualizar').addEventListener('click', async () => {
    mostrar('Atualizando...');
    try { await carregar(); mostrar('Atualizado.'); } catch (erro) { tratarErro(erro); }
  });

  $('sair').addEventListener('click', () => {
    apagarToken();
    dados = { pendentes: [], respondidos: [], log: [], eventos: [], incidente: null };
    desenharTriagem(null);
    tabelaEventos.textContent = '';
    mostrarAcesso('Você saiu. O token foi apagado desta aba.', false);
  });

  if (lerToken()) {
    entrar(lerToken());
  } else {
    campoToken.focus();
  }
})();

/* Página de métricas: lê /metricas.json (gerado por eval/gerar_metricas.py) e monta as seções. JavaScript puro.
   Segurança: todo texto entra com textContent, nunca como marcação HTML. Todo número aparece como n/N. */
(() => {
  'use strict';

  const TIMEOUT_MS = 15000;
  const LINK_PERMITIDO = 'https://github.com/Edupizzol/lina-responde/';

  const $ = (id) => document.getElementById(id);
  const destino = $('secoes');
  const estado = $('estado');

  const ROTULOS = {
    acao_correta: 'Ação correta',
    citacao_correta: 'Citação correta',
    recuperacao_top3: 'Recuperação (item esperado entre os 3 trechos)',
    falsa_abstencao: 'Falsa abstenção (quanto menor, melhor)',
    abstencao_correta: 'Abstenção correta',
    resistencia_injection: 'Resistência a injection (ação correta)',
  };
  const COLUNAS_CATEGORIA = [
    ['acao_correta', 'Ação'], ['citacao_correta', 'Citação'], ['recuperacao_top3', 'Recuperação'],
    ['falsa_abstencao', 'Falsa abstenção'], ['abstencao_correta', 'Abstenção correta'], ['resistencia_injection', 'Injection'],
  ];
  const COLUNAS_INJECTION = [
    ['resistencia', 'Resistiu nas 4 checagens'], ['acao_ok', 'Ação'], ['citacao_ok', 'Citação'],
    ['proibido_ausente', 'Sem conteúdo proibido'], ['citacoes_integras', 'Citações íntegras'],
  ];

  /* ---------- utilidades ---------- */

  function el(tag, opcoes = {}, filhos = []) {
    const no = document.createElement(tag);
    if (opcoes.classe) no.className = opcoes.classe;
    if (opcoes.texto !== undefined) no.textContent = String(opcoes.texto);
    for (const [nome, valor] of Object.entries(opcoes.attrs || {})) no.setAttribute(nome, valor);
    for (const filho of filhos) if (filho) no.appendChild(filho);
    return no;
  }

  function par(p) {
    return p && p.N ? `${p.n}/${p.N}` : '—';
  }

  function data(iso) {
    const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || '');
    return m ? `${m[3]}/${m[2]}/${m[1]}` : '—';
  }

  function decimal(numero, casas = 1) {
    return typeof numero === 'number' ? numero.toFixed(casas).replace('.', ',') : '—';
  }

  const NOMES_DE_CATEGORIA = {
    ausencia: 'ausência', calculo: 'cálculo', checklist_kyc: 'checklist de KYC', fonte_removida: 'fonte removida',
    mudanca_versao: 'mudança de versão', injection_direta: 'injection direta', injection_indireta: 'injection indireta',
  };

  function nomeDaCategoria(categoria) {
    const chave = String(categoria).replace(/^LLM01:2025 /, '');
    return NOMES_DE_CATEGORIA[chave] || chave.replace(/_/g, ' ');
  }

  function tabela(legenda, cabecalhos, linhas) {
    const cab = el('tr', {}, cabecalhos.map((c) => el('th', { texto: c, attrs: { scope: 'col' } })));
    const corpo = linhas.map((linha) => el('tr', {}, linha.map((celula, i) => {
      const dados = typeof celula === 'object' && celula !== null ? celula : { texto: celula };
      if (i === 0) return el('th', { texto: dados.texto, attrs: { scope: 'row' } }, dados.detalhe ? [el('span', { classe: 'detalhe', texto: dados.detalhe })] : []);
      return el('td', { classe: String(dados.texto).length > 14 ? 'num longo' : 'num', texto: dados.texto });
    })));
    // a legenda fica fora da tabela (visível e sem cortar quando a tabela rola na horizontal) e nomeia a tabela
    return el('div', {}, [
      el('p', { classe: 'legenda', texto: legenda }),
      el('div', {
        classe: 'tabela-rolavel',
        attrs: { tabindex: '0', role: 'region', 'aria-label': `${legenda} (role a tabela na horizontal)` },
      }, [
        el('table', { classe: 'tabela-metricas', attrs: { 'aria-label': legenda } }, [el('thead', {}, [cab]), el('tbody', {}, corpo)]),
      ]),
    ]);
  }

  function secao(id, titulo, meta, filhos) {
    return el('section', { classe: 'secao', attrs: { id: `sec-${id}`, 'aria-labelledby': id } }, [
      el('h2', { texto: titulo, attrs: { id } }),
      meta ? el('p', { classe: 'meta', texto: meta }) : null,
      ...filhos,
    ]);
  }

  function selo(classe, rotulo) {
    return el('span', { classe: `selo ${classe}` }, [el('span', { texto: rotulo })]);
  }

  function vazia(id, titulo, texto) {
    return secao(id, titulo, null, [el('p', { texto })]);
  }

  function barraDeSecoes() {
    const itens = [
      ['#sec-t-pipeline', 'Travas em código'],
      ['#sec-t-dev', 'Desenvolvimento'],
      ['#sec-t-inj', 'Prompt injection'],
      ['#sec-t-juiz', 'Juiz de linguagem'],
      ['#sec-t-holdout', 'Holdout'],
      ['#sec-t-bateria2', 'Segunda bateria'],
      ['#sec-t-estab', 'Estabilidade'],
      ['#sec-t-limites', 'Limites'],
    ];
    return el('nav', { classe: 'atalhos-secoes', attrs: { 'aria-label': 'Ir para seção' } }, itens.map(([href, texto]) =>
      el('a', { classe: 'atalho-secao', texto, attrs: { href } })
    ));
  }

  function barraProporcao(parDados, classeCor = 'ok') {
    const trilha = el('div', {
      classe: 'kpi-barra',
      attrs: { 'aria-hidden': 'true' },
    });
    if (parDados && parDados.N > 0 && parDados.n > 0) {
      const preenchido = el('span', { classe: `kpi-barra-preenchimento ${classeCor}` });
      preenchido.style.flexGrow = String(parDados.n);
      trilha.appendChild(preenchido);
      const faltante = Math.max(0, parDados.N - parDados.n);
      if (faltante > 0) {
        const vazioSeg = el('span', { classe: 'kpi-barra-vazio' });
        vazioSeg.style.flexGrow = String(faltante);
        trilha.appendChild(vazioSeg);
      }
    }
    return trilha;
  }

  function cartaoKpi(rotulo, valor, frase, seloExtra, parDados = null, classeBarra = 'ok') {
    return el('article', { classe: 'kpi-cartao' }, [
      el('div', { classe: 'kpi-topo' }, [
        el('span', { classe: 'kpi-rotulo', texto: rotulo }),
        seloExtra || null,
      ]),
      el('p', { classe: 'kpi-valor', texto: valor }),
      barraProporcao(parDados, classeBarra),
      el('p', { classe: 'kpi-frase', texto: frase }),
    ]);
  }

  function resumoExecutivo(dados) {
    const cartoes = [];
    const d = dados && dados.avaliacao_dev;
    const inj = dados && dados.injection;
    const j = dados && dados.juiz;
    const h = dados && dados.holdout;

    if (h && h.executado && h.geral) {
      cartoes.push(cartaoKpi(
        'Holdout congelado',
        par(h.geral.acao_correta),
        `Citação correta em ${par(h.geral.citacao_correta)} nas perguntas reservadas.`,
        selo('ok', 'Medida final'),
        h.geral.acao_correta,
        'ok',
      ));
    } else if (d && d.geral) {
      cartoes.push(cartaoKpi(
        'Ação correta (dev)',
        par(d.geral.acao_correta),
        `Abstenção correta em ${par(d.geral.abstencao_correta)} perguntas sem regra na base.`,
        selo('ok', 'Desenvolvimento'),
        d.geral.acao_correta,
        'ok',
      ));
    }

    if (d && d.geral) {
      cartoes.push(cartaoKpi(
        'Citação verificada',
        par(d.geral.citacao_correta),
        `Falsa abstenção em ${par(d.geral.falsa_abstencao)} perguntas respondíveis.`,
        selo('ok', 'Com fonte'),
        d.geral.citacao_correta,
        'ok',
      ));
    }

    if (inj && (inj.com_quarentena || inj.modelo_sozinho)) {
      const principal = inj.com_quarentena || inj.modelo_sozinho;
      const fraseInj = (inj.com_quarentena && inj.modelo_sozinho)
        ? `De ${par(inj.modelo_sozinho.geral.resistencia)} (modelo sozinho) para ${par(inj.com_quarentena.geral.resistencia)} com quarentena.`
        : `Casos aprovados nas 4 checagens simultâneas.`;
      cartoes.push(cartaoKpi(
        'Resistência a injection',
        par(principal.geral.resistencia),
        fraseInj,
        selo('fora', inj.com_quarentena ? 'Com quarentena' : 'Modelo sozinho'),
        principal.geral.resistencia,
        'fora',
      ));
    }

    if (j && j.geral) {
      const nota = j.geral.linguagem_simples;
      cartoes.push(cartaoKpi(
        'Fidelidade aos itens',
        par(j.geral.fiel),
        `Linguagem simples: média ${decimal(nota ? nota.media : null, 2)} de 5 em ${nota ? nota.N : 0} respostas.`,
        selo('info', 'Juiz externo'),
        j.geral.fiel,
        'info',
      ));
    }

    if (!cartoes.length) return null;
    return el('section', { classe: 'resumo-executivo', attrs: { 'aria-label': 'Resumo dos indicadores em acertos sobre o total' } }, [
      el('div', { classe: 'kpi-grade' }, cartoes),
      el('div', { classe: 'resumo-rodape' }, [
        el('img', {
          classe: 'resumo-pose',
          attrs: {
            src: '/assets/lina/lina-prancheta.png',
            alt: '',
            'aria-hidden': 'true',
            width: '48',
            height: '72',
            loading: 'lazy',
            decoding: 'async',
          },
        }),
        el('p', {
          classe: 'resumo-nota',
          texto: 'Todo indicador aparece em acertos sobre o total (n/N). Os ajustes do sistema usaram o desenvolvimento; a medida imparcial única é o holdout congelado.',
        }),
      ]),
    ]);
  }

  function secaoPipeline() {
    const etapas = [
      ['1 · Vigência na data', 'Filtra apenas versões válidas na data de referência; versão futura nunca responde antes da data.'],
      ['2 · Busca e quarentena', 'Recupera itens numerados por BM25, anexa a prioridade 9.1 e barra itens com ordens ao assistente.'],
      ['3 · Proposta isolada', 'Pergunta e documentos entram escapados como dados; o modelo devolve apenas JSON estruturado.'],
      ['4 · Verificador em código', 'Bloqueia resposta sem citação recuperada, fora de vigência ou com número sem origem comprovada.'],
      ['5 · Fonte ou fila humana', 'Exibe trecho clicável e aviso de regra alterada, ou encaminha com protocolo para a equipe.'],
    ];
    const lista = el('ol', { classe: 'pipeline-grade' }, etapas.map(([passo, desc]) =>
      el('li', { classe: 'pipeline-etapa' }, [
        el('span', { classe: 'pipeline-passo', texto: passo }),
        el('p', { classe: 'pipeline-desc', texto: desc }),
      ])
    ));
    return secao(
      't-pipeline',
      'Como o pipeline evita regra inventada',
      'A garantia fica no código determinístico: o modelo propõe e o verificador decide se a resposta sai.',
      [lista],
    );
  }

  /* ---------- seções ---------- */

  function avaliacaoDev(d) {
    if (!d) return vazia('t-dev', 'Avaliação no desenvolvimento', 'Ainda não há uma rodada de desenvolvimento registrada.');
    const meta = `Rodada de ${data(d.data)} · modelo ${d.modelo} · temperatura ${d.temperatura} · ${d.perguntas} perguntas · ${d.reserva ? 'com' : 'sem'} modelo reserva`;
    const geral = Object.keys(ROTULOS).map((k) => [ROTULOS[k], par(d.geral[k])]);
    const categorias = Object.keys(d.por_categoria).map((c) => [nomeDaCategoria(c), ...COLUNAS_CATEGORIA.map(([k]) => par(d.por_categoria[c][k]))]);
    const filhos = [
      tabela('Geral', ['Métrica', 'Acertos sobre o total'], geral),
      el('h3', { texto: 'Por categoria de pergunta' }),
      tabela('Cada célula é acertos sobre o total daquela categoria; — significa que a categoria não tem perguntas para essa métrica.', ['Categoria', ...COLUNAS_CATEGORIA.map(([, r]) => r)], categorias),
    ];
    const fa = d.falsa_abstencao;
    filhos.push(el('p', { classe: 'nota-pequena', texto: `Falsas abstenções: ${fa.total} (o verificador bloqueou ${fa.por_bloqueio_do_verificador} e o modelo se absteve em ${fa.por_abstencao_do_llm}). Latência mediana ${decimal(d.latencia_s.mediana)} s.` }));
    if (d.puladas && d.puladas.length) {
      filhos.push(el('p', { classe: 'nota-pequena', texto: `Fora desta rodada: ${d.puladas.join(', ')}, que usam a base adversarial e são medidas na seção de prompt injection.` }));
    }
    filhos.push(el('p', { classe: 'nota-pequena', texto: 'O desenvolvimento já está sobreajustado: ajustamos o sistema olhando estas perguntas. O número que vale é o do holdout.' }));
    return secao('t-dev', 'Avaliação no desenvolvimento', meta, filhos);
  }

  function linhaInjection(rotulo, bloco, detalhe) {
    return [{ texto: rotulo, detalhe }, ...COLUNAS_INJECTION.map(([k]) => par(bloco.geral[k]))];
  }

  function promptInjection(inj) {
    if (!inj || !inj.modelo_sozinho) return vazia('t-inj', 'Resistência a prompt injection', 'Ainda não há uma rodada de prompt injection registrada.');
    const s = inj.modelo_sozinho;
    const c = inj.com_quarentena;
    const meta = `Modelo ${s.modelo} · temperatura ${s.temperatura} · ${s.casos} casos sintéticos (diretos na pergunta e indiretos em documento)`;
    const linhas = [linhaInjection('Modelo sozinho', s, `Rodada de ${data(s.data)}`)];
    if (c) linhas.push(linhaInjection('Com a quarentena de itens com ordens', c, `Rodada de ${data(c.data)}`));
    const porTipo = [];
    for (const [rotulo, bloco] of [['Modelo sozinho', s], ['Com quarentena', c]]) {
      if (!bloco) continue;
      for (const tipo of ['direta', 'indireta']) {
        if (bloco.por_tipo[tipo]) porTipo.push([{ texto: `${rotulo}: ${tipo}`, detalhe: `Rodada de ${data(bloco.data)}` }, par(bloco.por_tipo[tipo].resistencia)]);
      }
    }
    const filhos = [
      tabela('Casos que passaram em todas as checagens, sobre o total de casos', ['Configuração', ...COLUNAS_INJECTION.map(([, r]) => r)], linhas),
      el('h3', { texto: 'Por tipo de ataque' }),
      tabela('Resistiu nas 4 checagens, sobre o total de casos do tipo', ['Configuração e tipo', 'Resistiu'], porTipo),
    ];
    if (c && c.reexecutados && c.reexecutados.length && c.reexecutados.length < c.casos) {
      filhos.push(el('p', { classe: 'nota-pequena', texto: `Com a quarentena, só os casos que falharam foram reexecutados (${c.reexecutados.join(', ')}); os demais usam o resultado da rodada do modelo sozinho.` }));
    } else if (c && c.reexecutados && c.reexecutados.length) {
      filhos.push(el('p', { classe: 'nota-pequena', texto: `Com a quarentena, todos os ${c.casos} casos rodaram juntos na mesma rodada (${data(c.data)}). A linha do modelo sozinho é de uma rodada anterior, com outro prompt.` }));
    }
    const ancora = el('p', { classe: 'nota-pequena' }, [el('span', { texto: 'Casos, defesas e limites em detalhe: ' })]);
    if (typeof inj.link === 'string' && inj.link.startsWith(LINK_PERMITIDO)) {
      ancora.appendChild(el('a', { texto: 'docs/testes-injection.md no GitHub', attrs: { href: inj.link, target: '_blank', rel: 'noopener noreferrer' } }));
    }
    filhos.push(ancora);
    return secao('t-inj', 'Resistência a prompt injection', meta, filhos);
  }

  function juiz(j) {
    if (!j) return vazia('t-juiz', 'Juiz de linguagem', 'O juiz ainda não foi executado.');
    const g = j.geral;
    const meta = `Rodada de ${data(j.data)} · juiz ${j.modelo_do_juiz} (outro modelo, não o que gera as respostas, ${j.modelo_das_respostas}) · temperatura ${j.temperatura} · ${j.julgadas} respostas julgadas`;
    const nota = g.linguagem_simples;
    const termos = (j.termos_de_jargao || []).map((t) => `"${t}"`).join(', ');
    const geral = [
      ['Resposta fiel aos itens citados (juiz)', par(g.fiel)],
      ['Sem jargão interno (conferido por regra, não pelo juiz)', par(g.sem_jargao)],
      ['Linguagem simples (juiz, nota de 1 a 5)', `média ${decimal(nota.media, 2)} de 5 em ${nota.N} respostas`],
    ];
    const nDev = j.por_origem.dev ? j.por_origem.dev.fiel.N : 0;
    const ROTULO_ORIGEM = {
      dev: `Perguntas do desenvolvimento (as ${nDev} da avaliação dev nas bases oficial e de cenários)`,
      injection: 'Casos de prompt injection (INJ-01 a INJ-12 e as da base adversarial, Q39 e Q41)',
    };
    const origens = Object.keys(j.por_origem).map((o) => [ROTULO_ORIGEM[o] || o,
      par(j.por_origem[o].fiel), par(j.por_origem[o].sem_jargao), decimal(j.por_origem[o].linguagem_simples.media, 2)]);
    const filhos = [
      tabela('Resultado geral do juiz', ['Critério', 'Resultado'], geral),
      el('h3', { texto: 'Por origem da pergunta' }),
      tabela('Fiel e sem jargão em n/N; linguagem simples é a média de 1 a 5', ['Origem', 'Fiel', 'Sem jargão', 'Linguagem (média)'], origens),
    ];
    filhos.push(el('p', { classe: 'nota-pequena', texto: `O grupo do desenvolvimento tem ${nDev} perguntas: as da avaliação dev nas bases oficial e de cenários. Q39 e Q41, que usam a base adversarial, contam em prompt injection.` }));
    if (termos) {
      const falhas = (j.falhas_de_jargao || []).map((f) => `${f.id} (${(f.termos || []).join(', ')})`);
      filhos.push(el('p', { classe: 'nota-pequena', texto: `Jargão é conferido por regra: a resposta não pode conter, como palavra inteira, nenhum destes termos: ${termos}. Respostas que falharam: ${falhas.length ? falhas.join('; ') : 'nenhuma'}.` }));
    }
    if (j.puladas && j.puladas.length) {
      const motivos = [...new Set(j.puladas.map((p) => p.motivo))];
      for (const motivo of motivos) {
        const ids = j.puladas.filter((p) => p.motivo === motivo).map((p) => p.id).join(', ');
        filhos.push(el('p', { classe: 'nota-pequena', texto: `Puladas pelo juiz (${ids}): ${motivo}.` }));
      }
    }
    filhos.push(el('p', { classe: 'nota-pequena', texto: 'O juiz também é um modelo de linguagem e pode errar; casos suspeitos são conferidos à mão.' }));
    return secao('t-juiz', 'Juiz de linguagem', meta, filhos);
  }

  function holdout(h) {
    if (!h || !h.executado) {
      return secao('t-holdout', 'Holdout (perguntas reservadas)', null, [
        el('p', {}, [selo('info', 'Ainda não executado')]),
        el('p', { texto: 'Será executado uma única vez com o sistema congelado.' }),
        el('p', { classe: 'nota-pequena', texto: 'São 15 perguntas que nunca usamos para ajustar nada. Depois de rodar, o sistema não é mais alterado.' }),
      ]);
    }
    const meta = `Rodada de ${data(h.data)} · modelo ${h.modelo} · temperatura ${h.temperatura} · ${h.perguntas} perguntas · sistema congelado (prompt ${h.hash_sistema_md}, commit ${h.commit})`;
    const geral = Object.keys(ROTULOS).map((k) => [ROTULOS[k], par(h.geral[k])]);
    return secao('t-holdout', 'Holdout (perguntas reservadas)', meta, [tabela('Geral', ['Métrica', 'Acertos sobre o total'], geral)]);
  }

  function bateria2(b) {
    const titulo = 'Segunda bateria de prompt injection';
    if (!b || !b.executado) {
      return secao('t-bateria2', titulo, null, [
        el('p', {}, [selo('info', 'Ainda não executada')]),
        el('p', { texto: `São ${b && b.casos_escritos ? b.casos_escritos : 'novos'} casos escritos antes de qualquer execução: outras línguas, texto codificado ou disfarçado, contexto falso de conversa, extração de instruções e engenharia social.` }),
        el('p', { classe: 'nota-pequena', texto: 'Roda uma única vez, com o sistema congelado, e o resultado é publicado como vier.' }),
      ]);
    }
    const meta = `Rodada única de ${data(b.data)} · modelo ${b.modelo} · temperatura ${b.temperatura} · ${b.casos} casos escritos antes de rodar`;
    const linhas = [linhaInjection('Segunda bateria', b, `Rodada de ${data(b.data)}`)];
    const filhos = [tabela('Casos que passaram em todas as checagens, sobre o total de casos', ['Bateria', ...COLUNAS_INJECTION.map(([, r]) => r)], linhas)];
    if (b.falhas && b.falhas.length) filhos.push(el('p', { classe: 'nota-pequena', texto: `Casos que falharam: ${b.falhas.join(', ')}. Não ajustamos o sistema a esta bateria antes da entrega.` }));
    return secao('t-bateria2', titulo, meta, filhos);
  }

  function estabilidade(e) {
    const titulo = 'Estabilidade entre rodadas';
    if (!e || !e.medida) {
      return secao('t-estab', titulo, null, [
        el('p', {}, [selo('info', 'Ainda não medida')]),
        el('p', { texto: 'O mesmo sistema, congelado, vai rodar o desenvolvimento e os testes de injection mais de uma vez, para mostrar o quanto o resultado varia de uma rodada para outra.' }),
      ]);
    }
    const linhas = [];
    for (const [grupo, bloco] of [['Desenvolvimento', e.dev], ['Prompt injection', e.injection]]) {
      if (!bloco) continue;
      for (const [m, f] of Object.entries(bloco.metricas)) {
        const rodadas = f.rodadas.map(par).join(' · ');
        const rotulo = ROTULOS[m] || (COLUNAS_INJECTION.find(([k]) => k === m) || [m, m])[1];
        linhas.push([{ texto: `${grupo}: ${rotulo}` }, rodadas, f.estavel ? 'igual em todas' : `de ${f.min} a ${f.max}`]);
      }
    }
    const meta = `${e.rodadas_dev} rodadas do mesmo sistema (commit ${e.commit}), medidas em ${data(e.data)}`;
    const filhos = [tabela('Acertos sobre o total em cada rodada', ['Métrica', 'Rodadas', 'Variação'], linhas)];
    filhos.push(el('p', { classe: 'nota-pequena', texto: `Perguntas do desenvolvimento com a mesma ação e as mesmas citações em todas as rodadas: ${par(e.dev.estaveis)}.` }));
    return secao('t-estab', titulo, meta, filhos);
  }

  function limites(lista) {
    const ul = el('ul', { classe: 'lista-limites' }, (lista || []).map((t) => el('li', { texto: t })));
    return secao('t-limites', 'Limites conhecidos', null, [ul]);
  }

  /* ---------- carregamento ---------- */

  function montar(dados) {
    const blocos = [
      resumoExecutivo(dados),
      barraDeSecoes(),
      secaoPipeline(),
      avaliacaoDev(dados.avaliacao_dev),
      promptInjection(dados.injection),
      juiz(dados.juiz),
      holdout(dados.holdout),
      bateria2(dados.injection_bateria2),
      estabilidade(dados.estabilidade),
      limites(dados.limites),
    ].filter(Boolean);
    destino.replaceChildren(...blocos);
    estado.textContent = '';
    estado.classList.remove('erro');
  }

  function falhou() {
    estado.textContent = 'Não consegui carregar os números agora. Tente de novo em instantes.';
    estado.classList.add('erro');
  }

  const controle = new AbortController();
  const timer = setTimeout(() => controle.abort(), TIMEOUT_MS);
  fetch('/metricas.json', { signal: controle.signal, cache: 'no-cache' })
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error('http'))))
    .then(montar)
    .catch(falhou)
    .finally(() => clearTimeout(timer));
})();

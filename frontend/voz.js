/* Lina Responde: voz em pt-BR (X4) usando a Web Speech API do navegador.
   Sem dependências externas, sem rede própria e sem uso de innerHTML.
   A leitura escolhe a voz feminina pt-BR mais natural que o navegador oferece
   (escolherVoz) e lê um texto preparado para a fala (textoParaFala), dividido em
   frases curtas, sem alterar o texto exibido. */
(() => {
  'use strict';

  const SpeechRecognitionCtor = window.SpeechRecognition || window.webkitSpeechRecognition || null;
  const CHAVE_AVISO_VOZ = 'lina_aviso_voz_visto';
  const CHAVE_VOZ_PREFERIDA = 'lina_voz_preferida';
  const CHAVE_DICA_VOZ = 'lina_dica_voz_vista';

  const AVISO_SEM_VOZ_PT = 'Este navegador não tem voz em português. Para ouvir a resposta, use o Edge ou o Chrome.';
  const DICA_VOZ_NATURAL = 'Para uma voz mais natural, use o Edge ou o Chrome.';

  // Ajustes da fala: pitch levemente acima do neutro (no máximo 1.1; mais que isso soa artificial).
  const AJUSTES_FALA = Object.freeze({ rate: 1.0, pitch: 1.05, volume: 1, lang: 'pt-BR' });
  const LIMITE_FRASE = 200;
  const LIMITE_ESPERA_VOZES_MS = 1000;

  // Ordem de preferência por nome (contém, sem diferenciar maiúsculas). "Natural" pega as vozes neurais do Edge.
  const NOMES_PREFERIDOS = [
    'francisca', 'thalita', 'natural', 'google português do brasil', 'luciana',
    'maria', 'fernanda', 'vitória', 'vitoria', 'helena',
  ];
  // Voz sintética antiga ou masculina vai para o fim da fila (inclui as vozes masculinas neurais do Edge).
  const NOMES_REBAIXADOS = /espeak|\b(?:daniel|antonio|antônio|felipe|ricardo|donato|fabio|fábio|humberto|julio|júlio|nicolau|valerio|valério|male)\b/i;

  const MESES = [
    '', 'janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho',
    'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro',
  ];

  let reconhecimentoAtivo = null;
  let botaoLeituraAtivo = null;
  let sessaoLeitura = 0;
  let vozesCache = [];
  // Voz de estúdio: áudios gerados offline (VoiceStudio) para textos fixos, indexados pelo SHA-256 do texto falado.
  const URL_MANIFESTO_VOZ = '/voz/manifest.json';
  const ARQUIVO_VOZ_VALIDO = /^[0-9a-f]{64}\.mp3$/;
  const TITULO_VOZ_ESTUDIO = 'Voz sintética da Lina, gravada em estúdio';
  let manifestoVoz = null;
  let promessaManifesto = null;
  let audioAtivo = null;
  const ouvintesVozes = [];

  function suportaDitado() {
    return typeof SpeechRecognitionCtor === 'function';
  }

  function suportaLeitura() {
    return typeof window.speechSynthesis === 'object'
      && window.speechSynthesis !== null
      && typeof window.SpeechSynthesisUtterance === 'function';
  }

  /* ---------- escolha da voz (funções puras) ---------- */

  function idiomaDe(voz) {
    return String((voz && voz.lang) || '').replace(/_/g, '-').toLowerCase();
  }

  function ehPtBr(voz) {
    return idiomaDe(voz) === 'pt-br';
  }

  function ehPt(voz) {
    const lang = idiomaDe(voz);
    return lang === 'pt' || lang.startsWith('pt-');
  }

  function indicePreferido(voz) {
    const nome = String((voz && voz.name) || '').toLowerCase();
    return NOMES_PREFERIDOS.findIndex((trecho) => nome.includes(trecho));
  }

  function ehRebaixada(voz) {
    return NOMES_REBAIXADOS.test(String((voz && voz.name) || ''));
  }

  function pontuarVoz(voz) {
    if (ehRebaixada(voz)) return 1000 + (voz.localService === false ? 0 : 1);
    const indice = indicePreferido(voz);
    if (indice >= 0) return indice;
    if (voz.localService === false) return 50;
    return 100;
  }

  /* Vozes candidatas, da melhor para a pior: pt-BR; se não houver, qualquer pt. */
  function ordenarVozes(vozes) {
    const lista = Array.isArray(vozes) ? vozes.filter(Boolean) : Array.from(vozes || []);
    const ptBr = lista.filter(ehPtBr);
    const candidatas = ptBr.length ? ptBr : lista.filter(ehPt);
    return candidatas
      .map((voz, posicao) => ({ voz, posicao, nota: pontuarVoz(voz) }))
      .sort((a, b) => a.nota - b.nota || a.posicao - b.posicao)
      .map((item) => item.voz);
  }

  /* Escolhe a voz da Lina. `preferida` é o nome salvo pelo usuário e vence se existir. */
  function escolherVoz(vozes, preferida) {
    const candidatas = ordenarVozes(vozes);
    if (!candidatas.length) return null;
    if (preferida) {
      const lista = Array.isArray(vozes) ? vozes : Array.from(vozes || []);
      const salva = lista.find((v) => v && v.name === preferida && ehPt(v));
      if (salva) return salva;
    }
    return candidatas[0];
  }

  /* Baixa qualidade: eSpeak, ou voz local sem nome conhecido de voz natural. */
  function ehVozBaixaQualidade(voz) {
    if (/espeak/i.test(String((voz && voz.name) || ''))) return true;
    return voz.localService !== false && indicePreferido(voz) < 0;
  }

  function soVozesBaixaQualidade(vozes) {
    const candidatas = ordenarVozes(vozes);
    return candidatas.length > 0 && candidatas.every(ehVozBaixaQualidade);
  }

  function nomeAmigavelVoz(voz) {
    return String((voz && voz.name) || '')
      .replace(/^Microsoft\s+/i, '')
      .replace(/\s+-\s+Portuguese.*$/i, '')
      .trim() || String((voz && voz.name) || '');
  }

  /* ---------- texto preparado para a fala (funções puras) ---------- */

  function moedaFalada(inteiroTexto, centavosTexto, singular, plural) {
    const inteiro = parseInt(String(inteiroTexto).replace(/\./g, ''), 10);
    if (Number.isNaN(inteiro)) return inteiroTexto;
    let saida = `${inteiro} ${inteiro === 1 ? singular : plural}`;
    const centavos = centavosTexto ? parseInt(centavosTexto.padEnd(2, '0'), 10) : 0;
    if (centavos > 0) saida += ` e ${centavos} ${centavos === 1 ? 'centavo' : 'centavos'}`;
    return saida;
  }

  function dataFalada(diaTexto, mesTexto, anoTexto, original) {
    const dia = parseInt(diaTexto, 10);
    const mes = parseInt(mesTexto, 10);
    if (Number.isNaN(dia) || Number.isNaN(mes) || mes < 1 || mes > 12 || dia < 1 || dia > 31) return original;
    return `${dia === 1 ? 'primeiro' : dia} de ${MESES[mes]} de ${anoTexto}`;
  }

  const VALOR_MOEDA = '(\\d{1,3}(?:\\.\\d{3})+|\\d+)(?:,(\\d{1,2}))?';
  const RE_DOLAR = new RegExp(`US\\$\\s*${VALOR_MOEDA}`, 'g');
  const RE_REAL = new RegExp(`R\\$\\s*${VALOR_MOEDA}`, 'g');

  function normalizarParaFala(texto) {
    let s = String(texto || '').replace(/\r/g, '');
    // Marcadores de lista no início da linha e quebras de linha viram pausas.
    s = s.replace(/^[ \t]*(?:[-*•▪◦·]|\d+[.)])[ \t]+/gm, '');
    s = s.replace(/([^\s.!?…:;,])[ \t]*\n+\s*/g, '$1. ').replace(/\s*\n+\s*/g, ' ');
    // Moedas: "US$ 10" -> "10 dólares"; "R$ 10,50" -> "10 reais e 50 centavos".
    s = s.replace(RE_DOLAR, (_, i, c) => moedaFalada(i, c, 'dólar', 'dólares'));
    s = s.replace(RE_REAL, (_, i, c) => moedaFalada(i, c, 'real', 'reais'));
    // Porcentagem: "15%" -> "15 por cento".
    s = s.replace(/(\d+(?:,\d+)?)\s*%/g, '$1 por cento');
    // Datas: dd/mm/aaaa e aaaa-mm-dd -> "3 de dezembro de 2026".
    s = s.replace(/\b(\d{1,2})\/(\d{1,2})\/(\d{4})\b/g, (m, d, me, a) => dataFalada(d, me, a, m));
    s = s.replace(/\b(\d{4})-(\d{2})-(\d{2})\b/g, (m, a, me, d) => dataFalada(d, me, a, m));
    // Versões: "v2.0" -> "versão 2"; "v2.1" -> "versão 2 ponto 1"; "versão 2.0" -> "versão 2".
    s = s.replace(/\bv(\d+)(?:\.(\d+))?\b/gi, (_, maior, menor) => (
      menor && !/^0+$/.test(menor) ? `versão ${maior} ponto ${menor}` : `versão ${maior}`
    ));
    s = s.replace(/\b(versão|versao)\s+(\d+)\.0+\b/gi, '$1 $2');
    // Números de item: "7.2" -> "7 ponto 2" (milhar tem 3 dígitos e não entra).
    s = s.replace(/(\d)\.(?=\d{1,2}(?!\d))/g, '$1 ponto ');
    // Símbolos que o sintetizador soletra ou lê como pausa estranha.
    s = s.replace(/\s*[·•|]\s*/g, ', ');
    s = s.replace(/\s*[—–]\s*/g, ', ');
    s = s.replace(/\s+-\s+/g, ', ');
    s = s.replace(/\s*(?:→|⇒|->)\s*/g, ' para ');
    s = s.replace(/\s*&\s*/g, ' e ');
    s = s.replace(/[*_#`>~^<{}[\]"“”«»]/g, '');
    // Palavra toda em maiúsculas (ex.: FICTÍCIO) é lida como palavra, não soletrada; siglas curtas ficam.
    s = s.replace(/(^|[^A-Za-zÀ-ÿ])([A-ZÀ-Ý]{4,})(?=[^A-Za-zÀ-ÿ]|$)/g, (_, antes, palavra) => antes + palavra.toLowerCase());
    // Limpeza de pontuação e espaços.
    s = s.replace(/\s+([,.;:!?])/g, '$1');
    s = s.replace(/,(\s*,)+/g, ',').replace(/,\s*([.;:!?])/g, '$1');
    s = s.replace(/^[\s,.;:]+/, '');
    return s.replace(/\s{2,}/g, ' ').trim();
  }

  function nomeDaFonte(citacao) {
    let nome = String(citacao.documento || '')
      .replace(/\s*[—–-]\s*FICT[ÍI]CIO\s*$/i, '')
      .replace(/\s+d[aoe]\s+Estrutura Horizonte\b/i, '')
      .trim();
    if (!nome) {
      nome = String(citacao.doc || '')
        .replace(/\.md$/i, '')
        .replace(/-v\d+(?:\.\d+)*$/i, '')
        .replace(/[-_]+/g, ' ')
        .trim();
    }
    return nome ? nome.charAt(0).toUpperCase() + nome.slice(1) : '';
  }

  /* Texto só para o áudio: a resposta da Lina e, ao fim, a fonte principal em uma frase curta.
     Nunca altera o texto exibido. */
  function textoParaFala(resposta) {
    const dados = resposta || {};
    let corpo = String(dados.resposta || '').trim();
    if (corpo && !/[.!?…]$/.test(corpo)) corpo += '.';
    const partes = [corpo];
    const citacoes = Array.isArray(dados.citacoes) ? dados.citacoes : [];
    const principal = citacoes[0];
    if (principal && dados.acao !== 'abster_e_encaminhar') {
      const nome = nomeDaFonte(principal);
      const item = principal.item ? `item ${principal.item}` : '';
      const fonte = [nome, item].filter(Boolean).join(', ');
      if (fonte) partes.push(`Fonte: ${fonte}.`);
    }
    return normalizarParaFala(partes.filter(Boolean).join(' '));
  }

  function quebrarPorTamanho(pedacosBrutos, max) {
    const pedacos = pedacosBrutos.filter((p) => p.trim());
    const saida = [];
    let atual = '';
    pedacos.forEach((pedaco) => {
      const junto = atual ? `${atual} ${pedaco.trim()}` : pedaco.trim();
      if (junto.length <= max || !atual) {
        atual = junto;
      } else {
        saida.push(atual);
        atual = pedaco.trim();
      }
    });
    if (atual) saida.push(atual);
    return saida;
  }

  /* Divide em frases de até ~200 caracteres: o Chrome corta falas longas. */
  function dividirEmFrases(texto, max = LIMITE_FRASE) {
    const frases = String(texto || '').match(/[^.!?…]+(?:[.!?…]+|$)/g) || [];
    const saida = [];
    frases.forEach((bruta) => {
      const frase = bruta.trim();
      if (!/[0-9A-Za-zÀ-ÿ]/.test(frase)) return;
      if (frase.length <= max) {
        saida.push(frase);
        return;
      }
      // Sem lookbehind (Safari antigo não aceita): marca o ponto de corte depois de , ; :
      const porVirgula = frase.replace(/([,;:])\s+/g, '$1\u0000').split('\u0000');
      quebrarPorTamanho(porVirgula, max).forEach((parte) => {
        if (parte.length <= max) saida.push(parte);
        else quebrarPorTamanho(parte.split(/\s+/), max).forEach((p) => saida.push(p));
      });
    });
    return saida;
  }

  /* Compatibilidade: nome antigo do texto de leitura. */
  function montarTextoLeitura(dados) {
    return textoParaFala(dados);
  }

  /* ---------- ditado (SpeechRecognition) ---------- */

  function mensagemErroDitado(codigo) {
    if (codigo === 'not-allowed' || codigo === 'service-not-allowed') {
      return 'Permissão de microfone negada. Libere o microfone no navegador para ditar.';
    }
    if (codigo === 'no-speech') {
      return 'Não ouvi nenhuma fala. Tente de novo, falando perto do microfone.';
    }
    if (codigo === 'audio-capture') {
      return 'Nenhum microfone foi encontrado neste dispositivo.';
    }
    if (codigo === 'network') {
      return 'Não consegui falar com o serviço de reconhecimento de voz. Digite a pergunta ou tente de novo.';
    }
    return 'Não consegui usar o ditado agora. Digite a pergunta ou tente de novo.';
  }

  function marcarAvisoPrivacidadeVisto() {
    try {
      const jaViu = sessionStorage.getItem(CHAVE_AVISO_VOZ) === '1';
      if (!jaViu) sessionStorage.setItem(CHAVE_AVISO_VOZ, '1');
      return !jaViu;
    } catch (e) {
      return true;
    }
  }

  function pararDitado() {
    if (!reconhecimentoAtivo) return;
    const rec = reconhecimentoAtivo;
    reconhecimentoAtivo = null;
    try {
      rec.stop();
    } catch (e) { /* já encerrado */ }
  }

  function iniciarOuPararDitado(opcoes) {
    if (!suportaDitado()) return false;
    if (reconhecimentoAtivo) {
      pararDitado();
      return false;
    }
    pararLeitura();
    const primeiroUso = marcarAvisoPrivacidadeVisto();
    if (primeiroUso && typeof opcoes.onPrimeiroUso === 'function') {
      opcoes.onPrimeiroUso('Aviso de privacidade: no Chrome, o áudio do ditado pode ser processado pelos servidores do Google.');
    }

    const rec = new SpeechRecognitionCtor();
    rec.lang = 'pt-BR';
    rec.interimResults = false;
    rec.continuous = false;
    rec.maxAlternatives = 1;
    reconhecimentoAtivo = rec;

    let recebeuResultado = false;
    let teveErro = false;

    rec.onstart = () => {
      if (typeof opcoes.onInicio === 'function') opcoes.onInicio();
    };
    rec.onresult = (evento) => {
      const resultados = evento && evento.results;
      if (!resultados || !resultados.length) return;
      const partes = [];
      for (let i = 0; i < resultados.length; i += 1) {
        if (resultados[i][0] && resultados[i][0].transcript) {
          partes.push(resultados[i][0].transcript.trim());
        }
      }
      const texto = partes.join(' ').trim();
      if (texto) {
        recebeuResultado = true;
        if (typeof opcoes.onResultado === 'function') opcoes.onResultado(texto);
      }
    };
    rec.onerror = (evento) => {
      const codigo = evento && evento.error ? evento.error : 'desconhecido';
      if (codigo === 'aborted') return;
      teveErro = true;
      if (typeof opcoes.onErro === 'function') opcoes.onErro(mensagemErroDitado(codigo));
    };
    rec.onend = () => {
      if (reconhecimentoAtivo === rec) reconhecimentoAtivo = null;
      if (typeof opcoes.onFim === 'function') opcoes.onFim({ recebeuResultado, teveErro });
    };

    try {
      rec.start();
      return true;
    } catch (e) {
      reconhecimentoAtivo = null;
      if (typeof opcoes.onErro === 'function') opcoes.onErro('Não consegui ligar o microfone. Digite a pergunta ou tente de novo.');
      if (typeof opcoes.onFim === 'function') opcoes.onFim({ recebeuResultado: false, teveErro: true });
      return false;
    }
  }

  /* ---------- leitura (speechSynthesis) ---------- */

  function lerVozes() {
    if (!suportaLeitura()) return [];
    try {
      return Array.from(window.speechSynthesis.getVoices() || []);
    } catch (e) {
      return [];
    }
  }

  function lerPreferida() {
    try {
      return localStorage.getItem(CHAVE_VOZ_PREFERIDA) || '';
    } catch (e) {
      return '';
    }
  }

  function salvarPreferida(nome) {
    try {
      if (nome) localStorage.setItem(CHAVE_VOZ_PREFERIDA, nome);
      else localStorage.removeItem(CHAVE_VOZ_PREFERIDA);
    } catch (e) { /* armazenamento indisponível: vale só nesta página */ }
  }

  function marcarDicaVozVista() {
    try {
      if (localStorage.getItem(CHAVE_DICA_VOZ) === '1') return false;
      localStorage.setItem(CHAVE_DICA_VOZ, '1');
      return true;
    } catch (e) {
      return false;
    }
  }

  function avisarVozesMudaram() {
    vozesCache = lerVozes();
    ouvintesVozes.forEach((fn) => {
      try {
        fn(vozesCache);
      } catch (e) { /* um ouvinte com erro não derruba os demais */ }
    });
  }

  if (suportaLeitura()) {
    vozesCache = lerVozes();
    const sintese = window.speechSynthesis;
    if (typeof sintese.addEventListener === 'function') {
      sintese.addEventListener('voiceschanged', avisarVozesMudaram);
    } else if ('onvoiceschanged' in sintese) {
      sintese.onvoiceschanged = avisarVozesMudaram;
    }
  }

  /* As vozes chegam de forma assíncrona: resolve com a lista assim que houver vozes
     (evento voiceschanged) ou no tempo limite, com o que houver. */
  function carregarVozes(limiteMs = LIMITE_ESPERA_VOZES_MS) {
    return new Promise((resolve) => {
      const atuais = lerVozes();
      if (atuais.length || !suportaLeitura()) {
        vozesCache = atuais;
        resolve(atuais);
        return;
      }
      let concluido = false;
      let relogio = null;
      const concluir = () => {
        if (concluido) return;
        concluido = true;
        clearTimeout(relogio);
        const i = ouvintesVozes.indexOf(concluir);
        if (i >= 0) ouvintesVozes.splice(i, 1);
        vozesCache = lerVozes();
        resolve(vozesCache);
      };
      ouvintesVozes.push(concluir);
      relogio = setTimeout(concluir, limiteMs);
    });
  }

  function aoMudarVozes(fn) {
    if (typeof fn === 'function') ouvintesVozes.push(fn);
  }

  function atualizarBotaoLeitura(botao, falando) {
    if (!botao) return;
    botao.setAttribute('aria-pressed', String(falando));
    const rotulo = botao.querySelector('.rotulo-ouvir');
    if (rotulo) rotulo.textContent = falando ? 'Parar leitura' : 'Ouvir';
  }

  /* ---------- voz de estúdio (áudio pré-gerado) ---------- */

  /* Carrega o manifesto uma vez; qualquer falha vira manifesto vazio (cai na voz do navegador). */
  function carregarManifestoVoz() {
    if (!promessaManifesto) {
      promessaManifesto = (typeof fetch === 'function' ? fetch(URL_MANIFESTO_VOZ) : Promise.reject(new Error('sem fetch')))
        .then((r) => (r.ok ? r.json() : {}))
        .catch(() => ({}))
        .then((m) => {
          manifestoVoz = m && typeof m === 'object' && !Array.isArray(m) ? m : {};
          return manifestoVoz;
        });
    }
    return promessaManifesto;
  }

  async function hashTexto(texto) {
    if (!(window.crypto && window.crypto.subtle && window.TextEncoder)) return null;
    const bytes = await window.crypto.subtle.digest('SHA-256', new TextEncoder().encode(texto));
    return Array.from(new Uint8Array(bytes)).map((b) => b.toString(16).padStart(2, '0')).join('');
  }

  /* O arquivo de estúdio para este texto, ou null. Só aceita nomes no formato <sha256>.mp3 do próprio site. */
  async function audioDeEstudio(texto) {
    const manifesto = await carregarManifestoVoz();
    if (!manifesto || !Object.keys(manifesto).length) return null;
    const hash = await hashTexto(texto);
    const entrada = hash ? manifesto[hash] : null;
    const arquivo = entrada && entrada.arquivo;
    return arquivo && ARQUIVO_VOZ_VALIDO.test(arquivo) && arquivo.startsWith(hash) ? `/voz/${arquivo}` : null;
  }

  function pararAudioEstudio() {
    if (!audioAtivo) return;
    const audio = audioAtivo;
    audioAtivo = null;
    try {
      audio.pause();
      audio.removeAttribute('src');
    } catch (e) { /* ignora */ }
  }

  /* Para a leitura e cancela a fila inteira de frases. */
  function pararLeitura() {
    sessaoLeitura += 1;
    pararAudioEstudio();
    if (botaoLeituraAtivo) {
      atualizarBotaoLeitura(botaoLeituraAtivo, false);
      botaoLeituraAtivo = null;
    }
    if (suportaLeitura()) {
      try {
        window.speechSynthesis.cancel();
      } catch (e) { /* ignora erro de síntese */ }
    }
  }

  function criarFala(frase, voz) {
    const fala = new window.SpeechSynthesisUtterance(frase);
    fala.lang = AJUSTES_FALA.lang;
    fala.rate = AJUSTES_FALA.rate;
    fala.pitch = AJUSTES_FALA.pitch;
    fala.volume = AJUSTES_FALA.volume;
    if (voz) fala.voice = voz;
    return fala;
  }

  /* Lê o texto em frases enfileiradas; um segundo clique no mesmo botão para tudo.
     opcoes.onAviso(texto) recebe o aviso de falta de voz pt ou a dica de voz mais natural. */
  function falarOuParar(texto, botao, opcoes = {}) {
    if (!suportaLeitura()) return false;
    const mesmoBotao = botaoLeituraAtivo === botao;
    pararLeitura();
    if (mesmoBotao) return false;

    const frases = dividirEmFrases(texto);
    if (!frases.length) return false;

    const sessao = sessaoLeitura;
    botaoLeituraAtivo = botao;
    atualizarBotaoLeitura(botao, true);
    const avisar = (mensagem) => {
      if (typeof opcoes.onAviso === 'function') opcoes.onAviso(mensagem);
    };
    const encerrar = () => {
      if (sessao !== sessaoLeitura) return;
      if (botaoLeituraAtivo === botao) {
        atualizarBotaoLeitura(botao, false);
        botaoLeituraAtivo = null;
      }
    };
    const vozNavegador = () => {
      if (botao) botao.removeAttribute('title');
      falarComNavegador(frases, sessao, avisar, encerrar);
    };

    // Manifesto vazio (ou ainda não pedido e sem áudio nenhum): fala no mesmo clique, como antes.
    if (manifestoVoz && !Object.keys(manifestoVoz).length) {
      vozNavegador();
      return true;
    }
    audioDeEstudio(texto).then((src) => {
      if (sessao !== sessaoLeitura) return; // parou enquanto procurava o áudio
      if (!src) {
        vozNavegador();
        return;
      }
      const audio = new window.Audio(src);
      audioAtivo = audio;
      if (botao) botao.setAttribute('title', TITULO_VOZ_ESTUDIO);
      audio.onended = () => {
        if (audioAtivo === audio) audioAtivo = null;
        encerrar();
      };
      audio.onerror = () => {
        if (sessao !== sessaoLeitura || audioAtivo !== audio) return;
        audioAtivo = null;
        vozNavegador(); // arquivo faltando ou bloqueado: lê com a voz do navegador
      };
      const tocando = audio.play();
      if (tocando && typeof tocando.catch === 'function') tocando.catch(() => audio.onerror());
    }, () => {
      if (sessao === sessaoLeitura) vozNavegador();
    });
    return true;
  }

  function falarComNavegador(frases, sessao, avisar, encerrar) {
    const iniciar = (vozes) => {
      if (sessao !== sessaoLeitura) return; // parou enquanto as vozes carregavam
      const voz = escolherVoz(vozes, lerPreferida());
      if (!voz) {
        encerrar();
        avisar(AVISO_SEM_VOZ_PT);
        return;
      }
      if (soVozesBaixaQualidade(vozes) && marcarDicaVozVista()) avisar(DICA_VOZ_NATURAL);

      const falas = frases.map((frase) => criarFala(frase, voz));
      falas.forEach((fala, i) => {
        fala.onerror = () => {
          if (sessao !== sessaoLeitura) return;
          pararLeitura();
        };
        if (i === falas.length - 1) fala.onend = encerrar;
      });
      try {
        falas.forEach((fala) => window.speechSynthesis.speak(fala));
      } catch (e) {
        pararLeitura();
      }
    };

    // Com as vozes já carregadas, fala no mesmo clique; senão, espera pouco e sem travar a página.
    const vozes = vozesCache.length ? vozesCache : lerVozes();
    if (vozes.length) iniciar(vozes);
    else carregarVozes().then(iniciar);
    return true;
  }

  /* Seletor "Voz da Lina": só aparece com mais de uma voz pt; a escolha fica salva. */
  function ligarSeletorVoz(caixa, select) {
    if (!caixa || !select || !suportaLeitura()) return;
    const preencher = (vozes) => {
      const candidatas = ordenarVozes(vozes);
      if (candidatas.length < 2) {
        caixa.hidden = true;
        return;
      }
      const escolhida = escolherVoz(vozes, lerPreferida());
      while (select.firstChild) select.removeChild(select.firstChild);
      candidatas.forEach((voz) => {
        const opcao = document.createElement('option');
        opcao.value = voz.name;
        opcao.textContent = nomeAmigavelVoz(voz);
        if (escolhida && voz.name === escolhida.name) opcao.selected = true;
        select.appendChild(opcao);
      });
      caixa.hidden = false;
    };
    select.addEventListener('change', () => salvarPreferida(select.value));
    aoMudarVozes(preencher);
    preencher(vozesCache.length ? vozesCache : lerVozes());
  }

  window.LinaVoz = {
    suportaDitado,
    suportaLeitura,
    escolherVoz,
    ordenarVozes,
    soVozesBaixaQualidade,
    textoParaFala,
    dividirEmFrases,
    normalizarParaFala,
    montarTextoLeitura,
    carregarVozes,
    ligarSeletorVoz,
    iniciarOuPararDitado,
    pararDitado,
    falarOuParar,
    pararLeitura,
    carregarManifestoVoz,
    AJUSTES_FALA,
  };
  if (suportaLeitura()) carregarManifestoVoz(); // pede o manifesto cedo: no clique, só falta o hash
})();

/* Lina Responde: voz em pt-BR (X4) usando a Web Speech API do navegador.
   Sem dependências externas, sem rede própria e sem uso de innerHTML. */
(() => {
  'use strict';

  const SpeechRecognitionCtor = window.SpeechRecognition || window.webkitSpeechRecognition || null;
  const CHAVE_AVISO_VOZ = 'lina_aviso_voz_visto';

  const UNIDADES = [
    'zero', 'um', 'dois', 'três', 'quatro', 'cinco', 'seis', 'sete', 'oito', 'nove',
    'dez', 'onze', 'doze', 'treze', 'catorze', 'quinze', 'dezesseis', 'dezessete', 'dezoito', 'dezenove',
  ];
  const DEZENAS = ['', '', 'vinte', 'trinta', 'quarenta', 'cinquenta', 'sessenta', 'setenta', 'oitenta', 'noventa'];
  const CENTENAS = ['', 'cento', 'duzentos', 'trezentos', 'quatrocentos', 'quinhentos', 'seiscentos', 'setecentos', 'oitocentos', 'novecentos'];
  const MESES = [
    '', 'janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho',
    'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro',
  ];

  let reconhecimentoAtivo = null;
  let botaoLeituraAtivo = null;

  function suportaDitado() {
    return typeof SpeechRecognitionCtor === 'function';
  }

  function suportaLeitura() {
    return typeof window.speechSynthesis === 'object'
      && window.speechSynthesis !== null
      && typeof window.SpeechSynthesisUtterance === 'function';
  }

  /* ---------- normalização para leitura natural em pt-BR ---------- */

  function ateNovecentosENoventaENove(n) {
    if (n < 20) return UNIDADES[n];
    if (n < 100) {
      const d = Math.floor(n / 10);
      const u = n % 10;
      return u ? `${DEZENAS[d]} e ${UNIDADES[u]}` : DEZENAS[d];
    }
    if (n === 100) return 'cem';
    const c = Math.floor(n / 100);
    const resto = n % 100;
    return resto ? `${CENTENAS[c]} e ${ateNovecentosENoventaENove(resto)}` : CENTENAS[c];
  }

  function inteiroPorExtenso(n) {
    if (!Number.isFinite(n) || n < 0 || n > 999999) return String(n);
    if (n < 1000) return ateNovecentosENoventaENove(n);
    const milhares = Math.floor(n / 1000);
    const resto = n % 1000;
    const prefixo = milhares === 1 ? 'mil' : `${ateNovecentosENoventaENove(milhares)} mil`;
    if (resto === 0) return prefixo;
    const conector = (resto < 100 || resto % 100 === 0) ? ' e ' : ' ';
    return `${prefixo}${conector}${ateNovecentosENoventaENove(resto)}`;
  }

  function formatarMoedaFalada(valorTexto, singular, plural) {
    const limpo = valorTexto.replace(/\./g, '');
    const partes = limpo.split(',');
    const inteiro = parseInt(partes[0], 10);
    if (Number.isNaN(inteiro)) return valorTexto;
    const centavos = partes[1] ? parseInt(partes[1].padEnd(2, '0').slice(0, 2), 10) : 0;
    const unidade = inteiro === 1 ? singular : plural;
    let saida = `${inteiroPorExtenso(inteiro)} ${unidade}`;
    if (centavos > 0) {
      const unCentavo = centavos === 1 ? 'centavo' : 'centavos';
      saida += ` e ${inteiroPorExtenso(centavos)} ${unCentavo}`;
    }
    return saida;
  }

  function formatarDataFalada(diaStr, mesStr, anoStr) {
    const dia = parseInt(diaStr, 10);
    const mes = parseInt(mesStr, 10);
    if (Number.isNaN(dia) || Number.isNaN(mes) || mes < 1 || mes > 12 || dia < 1 || dia > 31) {
      return `${diaStr}/${mesStr}/${anoStr}`;
    }
    const diaFalado = dia === 1 ? 'primeiro' : String(dia);
    return `${diaFalado} de ${MESES[mes]} de ${anoStr}`;
  }

  function normalizarParaFala(texto) {
    let s = String(texto || '');
    // Moedas: "US$ 10" -> "dez dólares", "R$ 10,50" -> "dez reais e cinquenta centavos"
    s = s.replace(/\bUS\$\s*(\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?|\d+(?:,\d{1,2})?)/g, (_, val) =>
      formatarMoedaFalada(val, 'dólar', 'dólares'),
    );
    s = s.replace(/\bR\$\s*(\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?|\d+(?:,\d{1,2})?)/g, (_, val) =>
      formatarMoedaFalada(val, 'real', 'reais'),
    );
    // Datas DD/MM/AAAA e AAAA-MM-DD
    s = s.replace(/\b(\d{2})\/(\d{2})\/(\d{4})\b/g, (_, d, m, a) => formatarDataFalada(d, m, a));
    s = s.replace(/\b(\d{4})-(\d{2})-(\d{2})\b/g, (_, a, m, d) => formatarDataFalada(d, m, a));
    // Versões e separadores visuais
    s = s.replace(/\bv(\d+)\.0\b/gi, 'versão $1');
    s = s.replace(/\bv(\d+\.\d+)\b/gi, 'versão $1');
    s = s.replace(/\s*·\s*/g, ', ');
    return s.replace(/\s{2,}/g, ' ').trim();
  }

  function montarTextoLeitura(dados) {
    const partes = [String(dados && dados.resposta ? dados.resposta : '')];
    const citacoes = Array.isArray(dados && dados.citacoes) ? dados.citacoes : [];
    if (citacoes.length > 0) {
      const lista = citacoes.map((c) => {
        const doc = c.documento || c.doc || '';
        return `${doc}, versão ${c.versao}, item ${c.item}`;
      });
      const rotulo = citacoes.length > 1 ? 'Fontes' : 'Fonte';
      partes.push(`${rotulo}: ${lista.join('; ')}.`);
    }
    return normalizarParaFala(partes.join(' '));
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

  function escolherVozPtBr() {
    if (!suportaLeitura()) return null;
    const vozes = window.speechSynthesis.getVoices() || [];
    return vozes.find((v) => /^pt[-_]BR$/i.test(v.lang))
      || vozes.find((v) => /^pt\b/i.test(v.lang))
      || null;
  }

  function atualizarBotaoLeitura(botao, falando) {
    if (!botao) return;
    botao.setAttribute('aria-pressed', String(falando));
    const rotulo = botao.querySelector('.rotulo-ouvir');
    if (rotulo) rotulo.textContent = falando ? 'Parar leitura' : 'Ouvir';
  }

  function pararLeitura() {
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

  function falarOuParar(texto, botao) {
    if (!suportaLeitura()) return false;
    const mesmoBotao = botaoLeituraAtivo === botao;
    pararLeitura();
    if (mesmoBotao) return false;

    const fala = new window.SpeechSynthesisUtterance(texto);
    fala.lang = 'pt-BR';
    const voz = escolherVozPtBr();
    if (voz) fala.voice = voz;

    botaoLeituraAtivo = botao;
    atualizarBotaoLeitura(botao, true);

    const encerrar = () => {
      if (botaoLeituraAtivo === botao) {
        atualizarBotaoLeitura(botao, false);
        botaoLeituraAtivo = null;
      }
    };
    fala.onend = encerrar;
    fala.onerror = encerrar;

    try {
      window.speechSynthesis.speak(fala);
      return true;
    } catch (e) {
      encerrar();
      return false;
    }
  }

  window.LinaVoz = {
    suportaDitado,
    suportaLeitura,
    normalizarParaFala,
    montarTextoLeitura,
    iniciarOuPararDitado,
    pararDitado,
    falarOuParar,
    pararLeitura,
  };
})();

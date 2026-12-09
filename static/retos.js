// Retos de vocabulario: opción múltiple, escribir, formas y emparejar, con puntos, racha y contrarreloj.
(() => {
  const root = document.getElementById('reto');
  const $ = id => document.getElementById(id);
  const csrf = document.querySelector('meta[name="csrf"]').content;
  const TIPO = { en_es: 'Inglés → español', es_en: 'Español → inglés', escribir: 'Escríbela', forma: 'Forma correcta',
    frase: 'Completa la frase', dictado: 'Dictado', emparejar: 'Emparejar' };
  const TIEMPO = { escribir: 20, emparejar: 35 };

  let preguntas = [], i = 0, puntos = 0, racha = 0, mejorRacha = 0, aciertos = 0, respondida = false;
  let resultados = [];
  // Puntos por tipo: producir (escribir, completar frases, dictado) vale más que reconocer; las palabras maduras suman extra.
  const BASE = { escribir: 15, frase: 12, dictado: 15, forma: 10, en_es: 8, es_en: 8, emparejar: 5 };
  const base = q => (BASE[q.tipo] || 10) + (q.madura ? 5 : 0);
  // Nivel de la voz en las preguntas de audio: cambia la voz, la velocidad, las ayudas y los puntos del dictado.
  const VOZ = {
    facil: { mult: 0.7, seg: 60, escuchas: Infinity, lento: true },
    normal: { mult: 1, seg: 45, escuchas: Infinity, lento: true },
    dificil: { mult: 1.5, seg: 40, escuchas: 3, lento: false },
  };
  let nivelVoz = TaapVoz.nivel(), escuchas = 0;
  const anotar = (q, ok, tipo) => { if (q && q.id) resultados.push({ id: q.id, tipo: tipo || q.tipo, ok: !!ok, fiable: !!q.fiable }); };
  let fallos = new Map(), modo = 'mixto', reloj = false, tLimite = 0, tFin = 0, tTimer = null, pistaUsada = false;
  let segundos = 0, ultimaAccion = Date.now(), contador = null, ultimoCfg = null;

  // ---------- Configuración ----------
  const radioVoz = document.querySelector(`input[name="voz"][value="${TaapVoz.nivel()}"]`);
  if (radioVoz) radioVoz.checked = true;
  document.querySelectorAll('input[name="voz"]').forEach(r => r.addEventListener('change', () => {
    TaapVoz.setNivel(r.value); TaapVoz.hablar('Listen and write what you hear.', 1, null, r.value);
  }));
  $('fuente').addEventListener('change', () => { $('nivelBox').hidden = !conNivel(); });
  const conNivel = () => ['nivel', 'no_estudiadas'].includes($('fuente').value);
  $('bEmpezar').addEventListener('click', () => empezar());
  $('bOtro').addEventListener('click', () => { $('fin').hidden = true; $('setup').hidden = false; });
  $('bRepetir').addEventListener('click', () => empezar({ ...ultimoCfg, ids: [...fallos.keys()].join(',') }));

  async function empezar(cfg) {
    cfg = cfg || {
      modo: document.querySelector('input[name="modo"]:checked').value,
      fuente: $('fuente').value, nivel: conNivel() ? $('nivel').value : '',
      n: document.querySelector('input[name="n"]:checked').value, reloj: $('reloj').checked,
      voz: (document.querySelector('input[name="voz"]:checked') || {}).value || 'normal',
    };
    ultimoCfg = { ...cfg, ids: undefined };
    const qs = new URLSearchParams({ modo: cfg.modo, fuente: cfg.fuente, nivel: cfg.nivel || '', n: cfg.n });
    if (cfg.ids) qs.set('ids', cfg.ids);
    $('bEmpezar').disabled = true;
    try {
      const r = await fetch(root.dataset.api + '?' + qs, { credentials: 'same-origin' });
      if (!r.ok) throw new Error('No se pudo crear el reto (¿sesión expirada?)');
      const d = await r.json();
      if (!d.preguntas.length) throw new Error(d.aviso || 'No hay suficientes palabras para este reto.');
      preguntas = d.preguntas; modo = cfg.modo; reloj = !!cfg.reloj; nivelVoz = VOZ[cfg.voz] ? cfg.voz : 'normal';
      i = puntos = racha = mejorRacha = aciertos = segundos = 0; fallos = new Map(); resultados = [];
      $('setup').hidden = true; $('fin').hidden = true; $('juego').hidden = false;
      $('gRelojBar').hidden = !reloj;
      $('qSub').dataset.aviso = d.aviso || '';
      clearInterval(contador);
      contador = setInterval(() => { if (!document.hidden && Date.now() - ultimaAccion < 90000) segundos++; }, 1000);
      mostrar();
    } catch (e) { $('setupErr').textContent = e.message; $('setupErr').hidden = false; }
    $('bEmpezar').disabled = false;
  }

  // ---------- Pregunta ----------
  function mostrar() {
    const q = preguntas[i];
    respondida = false; pistaUsada = false;
    $('gProg').style.width = (i / preguntas.length * 100) + '%';
    $('gCount').textContent = `${i + 1} / ${preguntas.length}`;
    $('qTipo').textContent = TIPO[q.tipo];
    $('qNivel').textContent = q.nivel || ''; $('qNivel').hidden = !q.nivel;
    $('qFeedback').hidden = true; $('bSiguiente').hidden = true;
    $('qOpciones').replaceChildren(); $('qOpciones').hidden = true;
    $('qEscribir').hidden = true; $('qPista').hidden = true; $('qMatch').hidden = true;
    $('qDictado').hidden = true; $('qDiff').hidden = true;
    $('qInput').placeholder = 'Escribe en inglés…';
    $('qSub').textContent = i === 0 && $('qSub').dataset.aviso ? $('qSub').dataset.aviso : '';
    $('qPrompt').classList.toggle('es', q.tipo === 'es_en' || q.tipo === 'escribir');
    $('qPrompt').classList.toggle('pregunta', q.tipo === 'forma' || q.tipo === 'emparejar' || q.tipo === 'frase');

    if (q.tipo === 'emparejar') {
      $('qPrompt').textContent = 'Une cada palabra con su traducción';
      prepararEmparejar(q);
    } else if (q.tipo === 'dictado') {
      $('qPrompt').textContent = 'Escucha y escribe la frase';
      const n = q.frase.trim().split(/\s+/).length;
      $('qSub').textContent = {
        facil: `Voz clara y lenta · la frase tiene ${n} palabras. Repítela las veces que quieras.`,
        normal: 'Puedes repetirla las veces que quieras. La pista muestra la traducción.',
        dificil: `Ritmo nativo y acento variado · solo ${VOZ.dificil.escuchas} escuchas, sin modo lento · puntos ×${VOZ.dificil.mult}.`,
      }[nivelVoz];
      escuchas = 0; $('qPlay').disabled = false; $('qLento').hidden = !VOZ[nivelVoz].lento;
      $('qDictado').hidden = false; $('qEscribir').hidden = false; $('qPista').hidden = false;
      $('qInput').value = ''; $('qInput').disabled = false; $('qInput').className = 'form-control form-control-lg';
      $('qInput').placeholder = 'Lo que oíste…';
      setTimeout(() => { escuchar(q.frase, 1); $('qInput').focus(); }, 250);
    } else if (q.tipo === 'escribir') {
      $('qPrompt').textContent = q.prompt;
      $('qSub').textContent = 'Escribe la palabra en inglés';
      $('qEscribir').hidden = false; $('qPista').hidden = false;
      $('qInput').value = ''; $('qInput').disabled = false; $('qInput').className = 'form-control form-control-lg';
      setTimeout(() => $('qInput').focus(), 50);
    } else {
      if (q.tipo === 'frase') {
        const [a, b] = q.prompt.split('_____');
        const h = document.createElement('span'); h.className = 'hueco'; h.id = 'qHueco'; h.textContent = ' '.repeat(6);
        $('qPrompt').replaceChildren(document.createTextNode(a), h, document.createTextNode(b || ''));
        $('qSub').textContent = '«' + q.sub + '»';
      } else {
        $('qPrompt').textContent = q.prompt;
      }
      if (q.tipo === 'en_es') $('qSub').textContent = '¿Qué significa?';
      if (q.tipo === 'es_en') $('qSub').textContent = '¿Cómo se dice en inglés?';
      $('qOpciones').hidden = false;
      q.opciones.forEach((o, k) => {
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'opcion'; b.dataset.k = k;
        const n = document.createElement('kbd'); n.textContent = k + 1;
        const t = document.createElement('span'); t.className = 'txt'; t.textContent = o.t;
        const x = document.createElement('span'); x.className = 'otra'; x.hidden = true; x.textContent = o.otra ? '= ' + o.otra : '';
        b.append(n, t, x);
        b.addEventListener('click', () => elegir(k));
        $('qOpciones').append(b);
      });
    }
    $('qCard').classList.remove('flip'); void $('qCard').offsetWidth; $('qCard').classList.add('flip');
    iniciarReloj(q.tipo === 'dictado' ? VOZ[nivelVoz].seg : (TIEMPO[q.tipo] || 15));
  }

  // ---------- Reloj ----------
  function iniciarReloj(seg) {
    clearInterval(tTimer);
    if (!reloj) return;
    tLimite = seg * 1000; tFin = Date.now() + tLimite;
    $('gReloj').style.width = '100%';
    tTimer = setInterval(() => {
      const r = Math.max(0, tFin - Date.now());
      $('gReloj').style.width = (r / tLimite * 100) + '%';
      $('gReloj').classList.toggle('bg-danger', r < 5000);
      if (r <= 0) { clearInterval(tTimer); tiempoAgotado(); }
    }, 100);
  }
  const bonusTiempo = () => reloj ? Math.floor(Math.max(0, tFin - Date.now()) / 1500) : 0;
  function tiempoAgotado() {
    if (respondida) return;
    const q = preguntas[i];
    if (q.tipo === 'emparejar') { matchState.errores += 2; terminarEmparejar(true); return; }
    if (q.tipo === 'escribir') { calificarEscrito('', true); return; }
    elegir(-1);
  }

  // ---------- Puntuación ----------
  function sumar(ok, base = 10, extra = 0) {
    if (ok) {
      racha++; mejorRacha = Math.max(mejorRacha, racha);
      puntos += base + Math.min(racha - 1, 5) * 2 + extra;
    } else {
      racha = 0;
    }
    $('gPuntos').textContent = puntos + ' pts';
    $('gRacha').textContent = '🔥 ' + racha;
    $('gRacha').classList.toggle('on', racha >= 3);
  }
  function fallar(q) { if (q.id && q.w) fallos.set(q.id, { w: q.w, tr: q.tr }); }

  // ---------- Opción múltiple (traducción y formas) ----------
  function elegir(k) {
    if (respondida) return;
    respondida = true; clearInterval(tTimer);
    const q = preguntas[i];
    const ok = k === q.correcta;
    if (ok) aciertos++; else fallar(q);
    anotar(q, ok);
    sumar(ok, base(q), ok ? bonusTiempo() : 0);
    [...$('qOpciones').children].forEach((b, j) => {
      b.disabled = true;
      b.classList.toggle('ok', j === q.correcta);
      b.classList.toggle('bad', j === k && !ok);
      const x = b.querySelector('.otra'); if (x.textContent) x.hidden = false;  // compara: a qué palabra corresponde cada opción
    });
    const elegida = k >= 0 ? q.opciones[k] : null;
    if (q.tipo === 'frase' && $('qHueco')) { $('qHueco').textContent = q.opciones[q.correcta].t; $('qHueco').classList.add(ok ? 'ok' : 'bad'); }
    let msg;
    if (ok) msg = '¡Correcto!';
    else if (k < 0) msg = `Se acabó el tiempo. Era «${q.opciones[q.correcta].t}».`;
    else if (q.tipo === 'forma') msg = `No: «${elegida.t}» no es correcto. Era «${q.opciones[q.correcta].t}».`;
    else if (q.tipo === 'frase') msg = `No: aquí va «${q.opciones[q.correcta].t}», no «${elegida.t}».`;
    else if (q.tipo === 'en_es') msg = `No: «${elegida.t}» es la traducción de «${elegida.otra}». La correcta era «${q.opciones[q.correcta].t}».`;
    else msg = `No: «${elegida.t}» significa «${elegida.otra}». La correcta era «${q.opciones[q.correcta].t}».`;
    feedback(ok, msg, q);
  }

  // ---------- Escribir ----------
  const norm = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/^to\s+/, '')
    .replace(/[.!?¡¿,;:]+/g, '').replace(/[’`]/g, "'").replace(/\s+/g, ' ').trim();
  function lev(a, b) {
    const d = Array.from({ length: a.length + 1 }, (_, x) => [x, ...Array(b.length).fill(0)]);
    for (let y = 1; y <= b.length; y++) d[0][y] = y;
    for (let x = 1; x <= a.length; x++) for (let y = 1; y <= b.length; y++)
      d[x][y] = Math.min(d[x - 1][y] + 1, d[x][y - 1] + 1, d[x - 1][y - 1] + (a[x - 1] === b[y - 1] ? 0 : 1));
    return d[a.length][b.length];
  }
  $('qEscribir').addEventListener('submit', e => { e.preventDefault(); calificarEscrito($('qInput').value); });
  $('qPista').addEventListener('click', () => {
    if (respondida || pistaUsada) return;
    pistaUsada = true; puntos = Math.max(0, puntos - 3);
    $('gPuntos').textContent = puntos + ' pts';
    const qq = preguntas[i];
    $('qSub').textContent = qq.tipo === 'dictado' ? 'Traducción: «' + qq.es + '»' : 'Pista: ' + qq.pista + `  (${qq.w.length} letras)`;
    $('qInput').focus();
  });
  function calificarEscrito(txt, agotado) {
    if (respondida) return;
    const q = preguntas[i];
    if (q.tipo === 'dictado') return calificarDictado(txt, agotado);
    if (!agotado && !txt.trim()) return;
    respondida = true; clearInterval(tTimer);
    const r = norm(txt), buenas = q.aceptadas.map(norm);
    const sinonimo = !buenas.includes(r) && (q.sinonimos || []).map(norm).includes(r);
    const exacto = buenas.includes(r) || sinonimo;
    const casi = !exacto && r.length >= 4 && buenas.some(b => lev(r, b) === 1);
    $('qInput').disabled = true;
    $('qInput').classList.add(exacto ? 'is-valid' : casi ? 'is-casi' : 'is-invalid');
    if (exacto || casi) aciertos++; else fallar(q);
    anotar(q, exacto || casi);
    sumar(exacto || casi, exacto ? base(q) : Math.round(base(q) / 2), exacto ? bonusTiempo() : 0);
    let msg;
    if (sinonimo) msg = `¡Correcto! «${txt.trim()}» también significa eso. La palabra de esta tarjeta era «${q.w}».`;
    else if (exacto) msg = `¡Correcto! «${q.w}»`;
    else if (casi) msg = `Casi: escribiste «${txt.trim()}», se escribe «${q.w}».`;
    else msg = agotado && !txt.trim() ? `Se acabó el tiempo. Era «${q.w}».` : `No. Escribiste «${txt.trim()}»; la respuesta es «${q.w}».`;
    feedback(exacto, msg, q, casi);
  }

  // ---------- Dictado ----------
  // Cada reproducción cuenta; en «difícil» hay un máximo de escuchas por frase.
  function escuchar(texto, mult) {
    const max = VOZ[nivelVoz].escuchas;
    if (escuchas >= max) return;
    escuchas++;
    TaapVoz.hablar(texto, mult, null, nivelVoz);
    if (max !== Infinity) {
      $('qPlay').disabled = escuchas >= max;
      $('qPlay').title = escuchas >= max ? 'Ya usaste tus escuchas' : `Te quedan ${max - escuchas} escucha(s)`;
    }
  }
  $('qPlay').addEventListener('click', () => escuchar(preguntas[i].frase || preguntas[i].w, 1));
  $('qLento').addEventListener('click', () => escuchar(preguntas[i].frase || preguntas[i].w, 0.65));
  const CONTR = { "i'm": 'i am', "you're": 'you are', "he's": 'he is', "she's": 'she is', "it's": 'it is', "we're": 'we are',
    "they're": 'they are', "i've": 'i have', "you've": 'you have', "we've": 'we have', "they've": 'they have', "i'll": 'i will',
    "you'll": 'you will', "he'll": 'he will', "she'll": 'she will', "we'll": 'we will', "they'll": 'they will', "i'd": 'i would',
    "don't": 'do not', "doesn't": 'does not', "didn't": 'did not', "isn't": 'is not', "aren't": 'are not', "wasn't": 'was not',
    "weren't": 'were not', "can't": 'cannot', "won't": 'will not', "couldn't": 'could not', "shouldn't": 'should not',
    "wouldn't": 'would not', "haven't": 'have not', "hasn't": 'has not', "hadn't": 'had not', "let's": 'let us',
    "that's": 'that is', "there's": 'there is', "what's": 'what is', "who's": 'who is' };
  const palabras = t => t.toLowerCase().replace(/[’`]/g, "'").replace(/[^a-z0-9' ]+/g, ' ').split(/\s+/).filter(Boolean)
    .flatMap(w => (CONTR[w] || w).split(' ')).map(w => w === "can't" ? 'cannot' : w);
  // Alineación por subsecuencia común más larga: marca palabras correctas, faltantes y sobrantes.
  function comparar(oido, escrito) {
    const a = palabras(oido), b = palabras(escrito);
    const L = Array.from({ length: a.length + 1 }, () => Array(b.length + 1).fill(0));
    for (let x = a.length - 1; x >= 0; x--) for (let y = b.length - 1; y >= 0; y--)
      L[x][y] = a[x] === b[y] ? L[x + 1][y + 1] + 1 : Math.max(L[x + 1][y], L[x][y + 1]);
    const out = []; let x = 0, y = 0;
    while (x < a.length && y < b.length) {
      if (a[x] === b[y]) { out.push(['ok', a[x]]); x++; y++; }
      else if (L[x + 1][y] >= L[x][y + 1]) { out.push(['falta', a[x]]); x++; }
      else { out.push(['sobra', b[y]]); y++; }
    }
    while (x < a.length) out.push(['falta', a[x++]]);
    while (y < b.length) out.push(['sobra', b[y++]]);
    return { out, ratio: a.length ? L[0][0] / a.length : 0, total: a.length };
  }
  function calificarDictado(txt, agotado) {
    const q = preguntas[i];
    if (!agotado && !txt.trim()) return;
    respondida = true; clearInterval(tTimer);
    const r = comparar(q.frase, txt);
    const ok = r.ratio >= 0.9, casi = !ok && r.ratio >= 0.7;
    $('qInput').disabled = true;
    $('qInput').classList.add(ok ? 'is-valid' : casi ? 'is-casi' : 'is-invalid');
    if (ok || casi) aciertos++; else fallar(q);
    anotar(q, ok || casi);
    sumar(ok || casi, Math.round(base(q) * r.ratio * VOZ[nivelVoz].mult), ok ? bonusTiempo() : 0);
    const d = $('qDiff'); d.replaceChildren(); d.hidden = false;
    r.out.forEach(([tipo, w]) => { const sp = document.createElement('span'); sp.className = 'w-' + tipo; sp.textContent = w; d.append(sp, ' '); });
    const msg = ok ? `¡Muy bien! ${Math.round(r.ratio * 100)} % de la frase.` :
      `${Math.round(r.ratio * 100)} % de la frase. La frase era: «${q.frase}»`;
    feedback(ok, msg, { ...q, explicacion: `«${q.es}» · Verde: correcto · tachado: lo que faltó · amarillo: lo que sobró` }, casi);
  }

  // ---------- Emparejar ----------
  let matchState = null;
  function prepararEmparejar(q) {
    $('qMatch').hidden = false;
    matchState = { sel: null, hechos: 0, errores: 0, falladas: new Set() };
    const izq = $('qMatchIzq'), der = $('qMatchDer');
    izq.replaceChildren(); der.replaceChildren();
    q.pares.forEach((p, k) => izq.append(fichaMatch(p.w, k, 'i')));
    q.orden_der.forEach(k => der.append(fichaMatch(q.pares[k].tr, k, 'd')));
  }
  function fichaMatch(texto, k, lado) {
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'opcion ficha'; b.textContent = texto; b.dataset.k = k; b.dataset.lado = lado;
    b.addEventListener('click', () => tocarFicha(b));
    return b;
  }
  function tocarFicha(b) {
    if (respondida || b.classList.contains('ok')) return;
    const s = matchState;
    if (!s.sel || s.sel.dataset.lado === b.dataset.lado) {
      if (s.sel) s.sel.classList.remove('sel');
      s.sel = b; b.classList.add('sel'); return;
    }
    const a = s.sel; s.sel = null; a.classList.remove('sel');
    if (a.dataset.k === b.dataset.k) {
      a.classList.add('ok'); b.classList.add('ok'); a.disabled = b.disabled = true;
      s.hechos++; puntos += 5; $('gPuntos').textContent = puntos + ' pts';
      if (s.hechos === preguntas[i].pares.length) terminarEmparejar(false);
    } else {
      s.errores++; s.falladas.add(+a.dataset.k); s.falladas.add(+b.dataset.k);
      [a, b].forEach(x => { x.classList.add('bad'); setTimeout(() => x.classList.remove('bad'), 450); });
    }
  }
  function terminarEmparejar(agotado) {
    if (respondida) return;
    respondida = true; clearInterval(tTimer);
    const q = preguntas[i], s = matchState;
    const ok = !agotado && s.errores <= 1;
    if (ok) aciertos++;
    q.pares.forEach((p, k) => {
      const mal = s.falladas.has(k) || agotado;
      if (mal) fallos.set(p.id, { w: p.w, tr: p.tr });
      anotar({ id: p.id, fiable: false }, !mal, 'emparejar');
    });
    sumar(ok, 5, ok ? bonusTiempo() : 0);
    const lista = q.pares.map(p => `${p.w} = ${p.tr}`).join(' · ');
    feedback(ok, agotado ? `Se acabó el tiempo. ${lista}` : s.errores ? `${s.errores} error(es). ${lista}` : '¡Perfecto, sin errores!', {});
  }

  // ---------- Retroalimentación ----------
  function feedback(ok, msg, q, casi) {
    $('qFeedback').hidden = false;
    const al = $('qFbAlert');
    al.className = 'alert mb-2 ' + (ok ? 'alert-success' : casi ? 'alert-warning' : 'alert-danger');
    al.textContent = '';
    const ic = document.createElement('i'); ic.className = 'bi me-2 ' + (ok ? 'bi-check-circle-fill' : casi ? 'bi-dash-circle-fill' : 'bi-x-circle-fill');
    al.append(ic, document.createTextNode(msg));
    if (q.explicacion) { const d = document.createElement('div'); d.className = 'small mt-1 opacity-75'; d.textContent = q.explicacion; al.append(d); }
    else if (q.tr && q.tipo !== 'en_es') { const d = document.createElement('div'); d.className = 'small mt-1 opacity-75'; d.textContent = `${q.w} = ${q.tr}`; al.append(d); }
    $('qFalso').hidden = !q.falso_amigo;
    if (q.falso_amigo) { $('qFalso').textContent = '⚠ Falso amigo: ' + q.falso_amigo; }
    $('qReglaBox').hidden = !(q.regla && (!ok || casi));
    if (q.regla) {
      $('qRegla').href = root.dataset.reglas + '#' + q.regla.id;
      $('qRegla').querySelector('span').textContent = 'Regla: ' + q.regla.titulo;
      $('qReglaTxt').textContent = q.regla.texto;
    }
    $('bSiguiente').hidden = false;
    $('bSiguiente').textContent = '';
    $('bSiguiente').append(document.createTextNode(i + 1 < preguntas.length ? 'Siguiente ' : 'Ver resultado '));
    const kb = document.createElement('kbd'); kb.textContent = 'Enter'; $('bSiguiente').append(kb);
    setTimeout(() => $('bSiguiente').focus(), 30);
  }
  $('bSiguiente').addEventListener('click', siguiente);
  function siguiente() {
    if (!respondida) return;
    i++;
    if (i >= preguntas.length) terminar(); else mostrar();
  }

  // ---------- Fin ----------
  $('bSalir').addEventListener('click', () => { if (i > 0 || respondida) terminar(); else { location.reload(); } });
  async function terminar() {
    clearInterval(tTimer); clearInterval(contador);
    const total = Math.min(preguntas.length, i + (respondida && i < preguntas.length ? 1 : 0));
    $('juego').hidden = true; $('fin').hidden = false;
    const pct = total ? Math.round(aciertos / total * 100) : 0;
    $('fPuntos').textContent = puntos; $('fAciertos').textContent = pct + '%'; $('fRacha').textContent = mejorRacha;
    $('fEmoji').textContent = pct >= 90 ? '🏆' : pct >= 70 ? '💪' : pct >= 50 ? '👍' : '📚';
    $('fTitulo').textContent = pct >= 90 ? '¡Excelente!' : pct >= 70 ? '¡Muy bien!' : pct >= 50 ? 'Vas bien' : 'A repasar un poco más';
    const lista = $('fFallos'); lista.replaceChildren();
    fallos.forEach(f => {
      const li = document.createElement('li'); li.className = 'list-group-item d-flex justify-content-between gap-3 px-0';
      const a = document.createElement('b'); a.textContent = f.w;
      const b = document.createElement('span'); b.className = 'text-body-secondary text-end'; b.textContent = f.tr;
      li.append(a, b); lista.append(li);
    });
    $('fFallosBox').hidden = !fallos.size; $('bRepetir').hidden = !fallos.size;
    let msg = '';
    try {
      const r = await fetch(root.dataset.apiFin, { method: 'POST', credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-CSRF': csrf },
        body: JSON.stringify({ modo, aciertos, total, puntos, segundos, mejor_racha: mejorRacha, resultados }) });
      const d = await r.json();
      if (!r.ok) throw new Error(d.error || 'Error ' + r.status);
      $('fRecord').hidden = !(puntos > 0 && d.record === puntos);
      if (d.minutos) msg += `Se sumaron ${d.minutos} min a Vocabulario. `;
      if (d.rescatadas) msg += `💪 Rescataste ${d.rescatadas} palabra(s) que antes fallabas. `;
      if (d.acreditadas) msg += `${d.acreditadas} repaso(s) de hoy quedaron hechos al escribirlas bien. `;
      if (d.penalizadas) msg += `${d.penalizadas} palabra(s) vuelven a aprenderse hoy. `;
      if (d.a_repaso > d.penalizadas) msg += `${d.a_repaso - d.penalizadas} se adelantaron a hoy sin perder su progreso.`;
    } catch (e) { msg = 'No se pudo guardar el resultado: ' + e.message; }
    $('fMsg').textContent = msg.trim();
  }

  // ---------- Teclado ----------
  document.addEventListener('keydown', e => {
    ultimaAccion = Date.now();
    if ($('juego').hidden) return;
    if (e.key === 'Enter' && respondida && e.target.id !== 'bSiguiente') { e.preventDefault(); siguiente(); return; }
    const qd = preguntas[i];
    if (qd && qd.tipo === 'dictado' && !respondida && e.key.toLowerCase() === 'r' && (e.ctrlKey || !e.target.matches('input'))) {
      e.preventDefault(); escuchar(qd.frase, 1); return;
    }
    if (e.target.matches('input')) return;
    const q = preguntas[i];
    if (q && !respondida && ['en_es', 'es_en', 'forma', 'frase'].includes(q.tipo) && /^[1-4]$/.test(e.key)) {
      const k = +e.key - 1; if (k < q.opciones.length) elegir(k);
    }
  });
  ['click', 'mousemove'].forEach(ev => document.addEventListener(ev, () => { ultimaAccion = Date.now(); }, { passive: true }));
})();

// Lección de gramática: ejemplos con audio y ejercicios autocorregibles (elegir, escribir, ordenar).
(() => {
  const root = document.getElementById('leccion');
  if (!root) return;
  const $ = id => document.getElementById(id);
  const csrf = document.querySelector('meta[name="csrf"]').content;
  const decir = t => window.TaapVoz && TaapVoz.hablar(t);

  document.querySelectorAll('[data-decir]').forEach(b => b.addEventListener('click', () => decir(b.dataset.decir)));

  // ---------- Normalización de respuestas escritas ----------
  // Se aceptan contracciones y formas largas: don't = do not, I'm = I am, she's = she is / she has…
  const CONTR = { "n't": [' not'], "'m": [' am'], "'re": [' are'], "'ve": [' have'], "'ll": [' will'], "'d": [' would', ' had'], "'s": [' is', ' has'] };
  const ESPECIALES = { "won't": 'will not', "can't": 'cannot', "shan't": 'shall not', "ain't": 'am not' };
  function limpiar(t) {
    return t.toLowerCase().replace(/[’‘`´]/g, "'").replace(/[.!?¿¡,;:"«»]/g, ' ').replace(/\s+/g, ' ').trim()
      .replace(/\bcan not\b/g, 'cannot');
  }
  function variantes(t) {
    let vs = [limpiar(t)];
    vs = vs.map(v => v.replace(/\b(won't|can't|shan't|ain't)\b/g, m => ESPECIALES[m]));
    for (const [c, largos] of Object.entries(CONTR)) {
      const re = c === "n't" ? /(\w)n't\b/ : new RegExp(`(\\w)${c}\\b`);
      let salida = [];
      for (const v of vs) {
        if (!re.test(v)) { salida.push(v); continue; }
        largos.forEach(l => salida.push(v.replace(new RegExp(re.source, 'g'), `$1${l}`)));
        salida.push(v);  // también la forma contraída tal cual
      }
      vs = salida;
    }
    return new Set(vs.map(v => v.replace(/\bcannot\b/g, 'can not').replace(/\s+/g, ' ').trim()));
  }
  function coincide(resp, aceptadas) {
    const r = variantes(resp);
    return aceptadas.some(a => [...variantes(a)].some(v => r.has(v)));
  }

  // ---------- Estado ----------
  const TODOS = JSON.parse($('ejercicios').textContent);
  let lista = [], i = 0, aciertos = 0, respondido = false, fallos = [], segundos = 0, ultima = Date.now(), reloj = null;
  const mezclar = a => { a = [...a]; for (let k = a.length - 1; k > 0; k--) { const j = Math.floor(Math.random() * (k + 1)); [a[k], a[j]] = [a[j], a[k]]; } return a; };
  ['keydown', 'mousedown', 'touchstart'].forEach(e => addEventListener(e, () => { ultima = Date.now(); }, { passive: true }));

  function empezar() {
    lista = mezclar(TODOS).map(e => {
      if (e.t !== 'opcion') return e;
      const orden = mezclar(e.o.map((t, k) => ({ t, k })));
      return { ...e, o: orden.map(x => x.t), r: orden.findIndex(x => x.k === e.r) };
    });
    i = aciertos = segundos = 0; fallos = [];
    $('pInicio').hidden = true; $('pFin').hidden = true; $('pJuego').hidden = false;
    clearInterval(reloj);
    reloj = setInterval(() => { if (!document.hidden && Date.now() - ultima < 90000) segundos++; }, 1000);
    mostrar();
  }

  const TIPO = { opcion: 'Elige la correcta', escribir: 'Escribe lo que falta', ordenar: 'Ordena la frase en inglés' };
  function mostrar() {
    const e = lista[i];
    respondido = false;
    $('pCount').textContent = `${i + 1} / ${lista.length}`;
    $('pProg').style.width = (i / lista.length * 100) + '%';
    $('pTipo').textContent = TIPO[e.t];
    $('pPrompt').textContent = e.p;
    $('pPrompt').lang = e.t === 'ordenar' ? 'es' : 'en';
    $('pFeedback').hidden = true;
    $('pOpciones').replaceChildren(); $('pOpciones').hidden = e.t !== 'opcion';
    $('pEscribir').hidden = e.t !== 'escribir';
    $('pOrdenar').hidden = e.t !== 'ordenar';
    if (e.t === 'opcion') {
      e.o.forEach((t, k) => {
        const b = document.createElement('button'); b.type = 'button'; b.className = 'opcion';
        const n = document.createElement('kbd'); n.textContent = k + 1;
        const s = document.createElement('span'); s.className = 'txt'; s.textContent = t; s.lang = 'en';
        b.append(n, s); b.addEventListener('click', () => elegir(k)); $('pOpciones').append(b);
      });
    } else if (e.t === 'escribir') {
      $('pInput').value = ''; $('pInput').disabled = false; $('pInput').className = 'form-control';
      setTimeout(() => $('pInput').focus(), 30);
    } else {
      prepararOrdenar(e);
    }
  }

  // Frase completa para escuchar: el hueco con la respuesta correcta y sin las pistas entre paréntesis.
  function fraseCompleta(e) {
    if (e.t === 'ordenar') return e.r;
    const resp = e.t === 'opcion' ? e.o[e.r] : e.r[0];
    if (!e.p.includes('___') || /choose|which sentence|ordena/i.test(e.p)) return null;
    return e.p.replace(/\([^)]*\)/g, '').replace(/→.*$/, '').replace('___', resp).replace(/___/g, '').replace(/\s+/g, ' ').trim();
  }

  function feedback(ok, e, detalle) {
    respondido = true;
    if (ok) aciertos++;
    else fallos.push(e);
    const al = $('pFbAlert');
    al.className = 'alert mb-2 ' + (ok ? 'alert-success' : 'alert-danger');
    al.replaceChildren();
    const t = document.createElement('div'); t.className = 'fw-semibold';
    t.textContent = (ok ? '¡Correcto! ' : 'No. ') + (detalle || '');
    al.append(t);
    if (e.x) { const x = document.createElement('div'); x.className = 'small mt-1'; x.textContent = e.x; al.append(x); }
    const frase = fraseCompleta(e);
    if (frase) {
      const f = document.createElement('div'); f.className = 'small mt-1 d-flex align-items-center gap-2';
      const b = document.createElement('button'); b.type = 'button'; b.className = 'ej-play'; b.title = 'Escuchar';
      b.innerHTML = '<i class="bi bi-volume-up"></i>'; b.addEventListener('click', () => decir(frase));
      const s = document.createElement('span'); s.lang = 'en'; s.textContent = frase;
      f.append(b, s); al.append(f);
    }
    $('pFeedback').hidden = false;
    setTimeout(() => $('pSiguiente').focus(), 30);
  }

  function elegir(k) {
    if (respondido) return;
    const e = lista[i], ok = k === e.r;
    [...$('pOpciones').children].forEach((b, j) => { b.disabled = true; b.classList.toggle('ok', j === e.r); b.classList.toggle('bad', j === k && !ok); });
    feedback(ok, e, ok ? '' : `La respuesta es «${e.o[e.r]}».`);
  }

  $('pEscribir').addEventListener('submit', ev => {
    ev.preventDefault();
    if (respondido) return;
    const e = lista[i], v = $('pInput').value;
    if (!v.trim()) return;
    const ok = coincide(v, e.r);
    $('pInput').disabled = true; $('pInput').classList.add(ok ? 'is-valid' : 'is-invalid');
    feedback(ok, e, ok ? (e.r.length > 1 ? `También vale: ${e.r.filter(x => limpiar(x) !== limpiar(v)).join(' / ')}` : '')
                       : `Escribiste «${v.trim()}»; la respuesta es «${e.r[0]}».`);
  });

  // ---------- Ordenar ----------
  let elegidas = [];
  function prepararOrdenar(e) {
    elegidas = [];
    const palabras = e.r.split(/\s+/);
    let orden = mezclar(palabras.map((w, k) => ({ w, k })));
    if (orden.every((x, k) => x.k === k) && palabras.length > 1) orden = orden.reverse();
    $('pFichas').replaceChildren(); $('pFrase').replaceChildren();
    orden.forEach(x => {
      const b = document.createElement('button'); b.type = 'button'; b.className = 'ficha-orden'; b.textContent = x.w; b.lang = 'en';
      b.addEventListener('click', () => { if (respondido || b.disabled) return; b.disabled = true; elegidas.push(b); pintarFrase(); });
      $('pFichas').append(b);
    });
    pintarFrase();
  }
  function pintarFrase() {
    const f = $('pFrase'); f.replaceChildren();
    if (!elegidas.length) { const s = document.createElement('span'); s.className = 'text-body-secondary small'; s.textContent = 'Toca las palabras en orden…'; f.append(s); return; }
    elegidas.forEach(b => { const s = document.createElement('span'); s.className = 'ficha-puesta'; s.textContent = b.textContent; f.append(s); });
  }
  $('pBorrar').addEventListener('click', () => { if (respondido) return; const b = elegidas.pop(); if (b) b.disabled = false; pintarFrase(); });
  $('pComprobar').addEventListener('click', () => {
    if (respondido) return;
    const e = lista[i];
    if (!elegidas.length) return;
    const frase = elegidas.map(b => b.textContent).join(' ');
    const ok = limpiar(frase) === limpiar(e.r);
    $('pFrase').classList.toggle('ok', ok); $('pFrase').classList.toggle('bad', !ok);
    $('pFichas').querySelectorAll('button').forEach(b => { b.disabled = true; });
    feedback(ok, e, ok ? '' : `El orden correcto es: «${e.r}».`);
  });

  // ---------- Avance y final ----------
  function siguiente() {
    if (!respondido) return;
    $('pFrase').classList.remove('ok', 'bad');
    i++;
    if (i >= lista.length) terminar(); else mostrar();
  }
  $('pSiguiente').addEventListener('click', siguiente);
  $('pEmpezar').addEventListener('click', empezar);
  $('pRepetir').addEventListener('click', empezar);

  async function terminar() {
    clearInterval(reloj);
    $('pJuego').hidden = true; $('pFin').hidden = false;
    $('pProg').style.width = '100%';
    const pct = Math.round(aciertos / lista.length * 100), meta = +root.dataset.aprobada;
    $('pPct').textContent = pct + ' %';
    $('pFinTitulo').textContent = pct === 100 ? '¡Perfecto! 🏆' : pct >= meta ? '¡Lección dominada! 💪' : 'Vas bien: repásala y vuelve a intentarlo 📚';
    const ul = $('pFallosLista'); ul.replaceChildren();
    fallos.forEach(e => {
      const li = document.createElement('li');
      const a = document.createElement('span'); a.className = 'text-body-secondary'; a.textContent = e.p;
      const b = document.createElement('b'); b.lang = 'en';
      b.textContent = e.t === 'opcion' ? e.o[e.r] : e.t === 'escribir' ? e.r[0] : e.r;
      li.append(a, b); ul.append(li);
    });
    $('pFallos').hidden = !fallos.length;
    let msg = '';
    try {
      const r = await fetch(root.dataset.api, { method: 'POST', credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-CSRF': csrf },
        body: JSON.stringify({ id: root.dataset.id, aciertos, total: lista.length, segundos }) });
      const d = await r.json();
      if (!r.ok) throw new Error(d.error || 'Error ' + r.status);
      if (d.minutos) msg = `Se sumaron ${d.minutos} min a «Gramática» en tu registro de hoy.`;
      if (d.mejor > pct) msg += ` Tu mejor resultado sigue siendo ${d.mejor} %.`;
    } catch (err) { msg = 'No se pudo guardar el resultado: ' + err.message; }
    $('pFinMsg').textContent = msg.trim();
  }

  document.addEventListener('keydown', ev => {
    if ($('pJuego').hidden) return;
    if (ev.key === 'Enter' && respondido) { ev.preventDefault(); siguiente(); return; }
    if (ev.target.matches('input')) return;
    const e = lista[i];
    if (e && e.t === 'opcion' && !respondido && /^[1-4]$/.test(ev.key) && +ev.key <= e.o.length) elegir(+ev.key - 1);
  });
})();

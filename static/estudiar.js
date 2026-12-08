(() => {
  const root = document.getElementById('study');
  const API = {
    sesion: root.dataset.apiSesion, responder: root.dataset.apiResponder,
    terminar: root.dataset.apiTerminar, traduccion: root.dataset.apiTraduccion,
    reportar: root.dataset.apiReportar, frase: root.dataset.apiFrase,
  };
  const csrf = document.querySelector('meta[name="csrf"]').content;
  const audioAuto = root.dataset.audio === '1';
  const $ = id => document.getElementById(id);

  let queue = [], newPool = [], newLeft = 0, current = null, revealed = false, busy = false;
  let doneCount = 0, reviewed = 0, learned = 0, correct = 0, graded = 0, sinceNew = 0;
  let seconds = 0, lastAction = Date.now(), finished = false, timer = null;
  const seen = new Set();

  async function post(url, body) {
    const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF': csrf },
      body: JSON.stringify(body), credentials: 'same-origin' });
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(data.error || 'Error ' + r.status);
    return data;
  }
  function showError(msg) { const e = $('sErr'); e.textContent = msg; e.hidden = false; }

  // ---------- Audio ----------
  let voice = null;
  function pickVoice() {
    const vs = speechSynthesis.getVoices();
    voice = vs.find(v => v.lang === 'en-US') || vs.find(v => v.lang && v.lang.startsWith('en')) || null;
  }
  if ('speechSynthesis' in window) { pickVoice(); speechSynthesis.onvoiceschanged = pickVoice; }
  function speak(text) {
    if (!('speechSynthesis' in window) || !text) return;
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = 'en-US'; u.rate = 0.9; if (voice) u.voice = voice;
    speechSynthesis.speak(u);
  }

  // ---------- Cola ----------
  function remaining() { return queue.length + Math.min(newLeft, newPool.length); }
  function nextCard() {
    const wantNew = newLeft > 0 && newPool.length && (sinceNew >= 3 || queue.length === 0);
    if (wantNew) { sinceNew = 0; return newPool.shift(); }
    if (queue.length) { sinceNew++; return queue.shift(); }
    return null;
  }

  function render() {
    current = nextCard();
    revealed = false;
    updateProgress();
    if (!current) return finish();
    const c = current;
    $('cWord').textContent = c.w;
    $('cIpa').textContent = c.ipa || '';
    $('cAlt').textContent = c.alt ? 'También: ' + c.alt : '';
    // Producción: si la palabra ya va bien (7+ días), a veces se pregunta al revés o en una frase con hueco.
    current.modo = elegirModo(c);
    pintarFrente(c);
    $('cAtascada').hidden = !c.atascada;
    $('cLeech').hidden = !c.atascada;
    $('cFraseTxt').textContent = c.frase ? '«' + c.frase + '»' : '';
    $('cFraseTxt').hidden = !c.frase;
    $('cFraseIn').value = '';
    $('cFraseIn').placeholder = c.frase ? 'Cambiar mi frase…' : 'Escribe una frase tuya con esta palabra (opcional)';
    $('cReportBtn').innerHTML = c.reportada ? '<i class="bi bi-flag-fill"></i> Reportada' : '<i class="bi bi-flag"></i> Traducción incorrecta';
    // Si la traducción es automática, primero el ejemplo real (el contexto manda) y después la traducción.
    $('cBack').insertBefore($('cEjBox'), c.auto && c.tr.length ? $('cTr') : $('cLeech'));
    $('cLvl').textContent = c.lvl;
    $('cPos').textContent = c.pos || '—';
    $('cPos').hidden = !c.pos;
    $('cNew').hidden = !c.nueva;
    $('cTr').textContent = c.tr.length ? c.tr.join(' · ') : 'Sin traducción todavía: búscala en WordReference y agrégala con ✏';
    $('cTr').classList.toggle('muted', !c.tr.length);
    $('cAuto').hidden = !c.auto || !c.tr.length;
    renderModos(c.modos);
    renderEjemplos(c);
    $('cFalso').hidden = !c.falso_amigo;
    $('cFalsoTxt').textContent = c.falso_amigo || '';
    $('cReglaBox').hidden = !c.regla;
    if (c.regla) {
      $('cRegla').href = root.dataset.reglas + '#' + c.regla.id;
      $('cRegla').querySelector('span').textContent = `Regla: ${c.regla.titulo}`;
      $('cRegla').title = c.regla.texto;
    }
    const q = encodeURIComponent(c.w);
    $('lWR').href = 'https://www.wordreference.com/es/translation.asp?tranword=' + q;
    $('lCam').href = 'https://dictionary.cambridge.org/dictionary/english-spanish/' + q;
    $('lYG').href = 'https://youglish.com/pronounce/' + q + '/english';
    for (const g of ['1', '2', '3', '4']) $('p' + g).textContent = c.prev[g];
    $('cBack').hidden = true; $('cEdit').hidden = true;
    $('card').hidden = false; $('front').hidden = false;
    $('bKnow').hidden = !c.nueva; $('bKnow2').hidden = !c.nueva;
    $('grades').hidden = true; $('gradeHelp').hidden = true;
    $('card').classList.remove('flip'); void $('card').offsetWidth; $('card').classList.add('flip');
    if (audioAuto && current.modo === 'normal') speak(c.w);
  }

  // Resalta en la frase la palabra o cualquiera de sus formas (went, gone, children…)
  function resaltar(el, frase, formas) {
    const esc = formas.filter(Boolean).sort((a, b) => b.length - a.length).map(f => f.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
    if (!esc.length) { el.textContent = frase; return; }
    const re = new RegExp(`\\b(${esc.join('|')})\\b`, 'gi');
    let last = 0, m;
    while ((m = re.exec(frase))) {
      el.append(document.createTextNode(frase.slice(last, m.index)));
      const b = document.createElement('mark'); b.textContent = m[0]; el.append(b);
      last = m.index + m[0].length;
    }
    el.append(document.createTextNode(frase.slice(last)));
  }
  function formasDe(c) {
    const out = [c.w];
    if (c.modos) c.modos.formas.forEach(([, v]) => v.split(/\s*[\/·]\s*|, /).forEach(x => {
      if (x && !/^(to |the |more |most |incontable|no se conjuga)/.test(x) && x.length < 30) out.push(x.replace(/^to /, ''));
    }));
    return out;
  }
  function renderEjemplos(c) {
    const ul = $('cEjemplos'); ul.replaceChildren();
    const ej = c.ejemplos || [];
    $('cEjBox').hidden = !ej.length;
    const formas = formasDe(c);
    ej.forEach(e => {
      const li = document.createElement('li');
      const top = document.createElement('div'); top.className = 'ej-en';
      const txt = document.createElement('span'); resaltar(txt, e.en, formas);
      const play = document.createElement('button'); play.type = 'button'; play.className = 'ej-play'; play.title = 'Escuchar la frase';
      play.innerHTML = '<i class="bi bi-volume-up"></i>'; play.addEventListener('click', () => speak(e.en));
      top.append(play, txt);
      if (e.forma) { const f = document.createElement('span'); f.className = 'badge text-bg-light ms-1 fw-normal'; f.textContent = e.forma; top.append(f); }
      const es = document.createElement('div'); es.className = 'ej-es'; es.textContent = e.es;
      const flag = document.createElement('button'); flag.type = 'button'; flag.className = 'ej-flag';
      flag.title = 'Ejemplo o traducción incorrecta: ocultarlo'; flag.innerHTML = '<i class="bi bi-flag"></i>';
      flag.addEventListener('click', async () => {
        try { await post(API.reportar, { id: c.id, tipo: 'ejemplo', orden: e.n }); li.remove(); c.ejemplos = c.ejemplos.filter(x => x !== e); }
        catch (err) { showError(err.message); }
      });
      es.append(flag);
      li.append(top, es); ul.append(li);
    });
  }

  function renderModos(m) {
    const box = $('cModos');
    box.hidden = !m;
    if (!m) return;
    const dl = $('cFormas'); dl.replaceChildren();
    for (const [k, v] of m.formas) {
      const d = document.createElement('div');
      const dt = document.createElement('dt'); dt.textContent = k;
      const dd = document.createElement('dd'); dd.textContent = v;
      d.append(dt, dd); dl.append(d);
    }
    $('cIrr').hidden = !m.irregular;
    const notas = $('cNotas'); notas.replaceChildren();
    (m.notas || []).forEach(n => { const li = document.createElement('li'); li.textContent = n; notas.append(li); });
    notas.hidden = !(m.notas && m.notas.length);
    const tb = $('cTiempos'); tb.replaceChildren();
    for (const [k, v] of m.tiempos) {
      const tr = document.createElement('tr');
      const a = document.createElement('th'); a.textContent = k;
      const b = document.createElement('td'); b.textContent = v;
      tr.append(a, b); tb.append(tr);
    }
    $('cTiemposBox').hidden = !m.tiempos.length;
    $('cTiemposBox').open = false;
  }

  function elegirModo(c) {
    if (c.nueva || (c.iv || 0) < 7 || !c.tr.length) return 'normal';
    const r = Math.random();
    const conHueco = (c.ejemplos || []).some(e => huecoEn(e.en, formasDe(c)));
    if (r < 0.35) return 'inversa';
    if (r < 0.7 && conHueco) return 'frase';
    return 'normal';
  }
  function huecoEn(frase, formas) {
    const esc = formas.filter(Boolean).sort((a, b) => b.length - a.length).map(f => f.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
    const m = esc.length && new RegExp(`\\b(${esc.join('|')})\\b`, 'i').exec(frase);
    return m ? frase.slice(0, m.index) + '_____' + frase.slice(m.index + m[0].length) : null;
  }
  function pintarFrente(c) {
    const modo = c.modo;
    $('cFrente').hidden = modo === 'normal';
    $('cWordRow').hidden = modo !== 'normal';
    $('cAlt').hidden = modo !== 'normal';
    $('cModo').hidden = modo === 'normal';
    if (modo === 'inversa') {
      $('cModo').textContent = 'Español → inglés';
      $('cFrenteTxt').textContent = c.tr.join(' · ');
      $('cFrenteSub').textContent = '¿Cómo se dice en inglés? Dilo en voz alta antes de voltear.';
    } else if (modo === 'frase') {
      const ej = c.ejemplos.find(e => huecoEn(e.en, formasDe(c)));
      $('cModo').textContent = 'Completa la frase';
      $('cFrenteTxt').textContent = huecoEn(ej.en, formasDe(c));
      $('cFrenteSub').textContent = '«' + ej.es + '»';
    }
  }

  function reveal() {
    if (!current || revealed) return;
    revealed = true;
    $('cWordRow').hidden = false;
    if (current.modo !== 'normal') speak(current.w);
    $('cBack').hidden = false; $('front').hidden = true;
    $('grades').hidden = false; $('gradeHelp').hidden = graded > 6;
  }

  async function grade(g) {
    if (!current || busy) return;
    if (g !== 0 && !revealed) return;
    if (g === 0 && !current.nueva) return;
    busy = true;
    const c = current;
    try {
      const res = await post(API.responder, { id: c.id, g });
      newLeft = res.nuevas_restantes;
      if (g !== 0) {
        graded++;
        if (g >= 2) correct++;
        if (c.nueva) learned++; else if (!seen.has(c.id)) reviewed++;
        seen.add(c.id);
      }
      if (g === 1) {  // vuelve a aparecer en unas tarjetas
        queue.splice(Math.min(3, queue.length), 0, res.card);
      } else {
        doneCount++;
      }
      render();
    } catch (e) { showError(e.message); }
    busy = false;
  }

  function updateProgress() {
    const total = doneCount + remaining() + (current ? 1 : 0);
    $('sProg').style.width = (total ? doneCount / total * 100 : 100) + '%';
    $('sCount').textContent = `${doneCount} / ${total}`;
  }

  async function finish() {
    if (finished) return;
    finished = true;
    clearInterval(timer);
    $('card').hidden = true; $('front').hidden = true; $('grades').hidden = true; $('gradeHelp').hidden = true;
    $('done').hidden = false;
    $('dRev').textContent = reviewed; $('dNew').textContent = learned;
    $('dOk').textContent = graded ? Math.round(correct / graded * 100) + '%' : '—';
    if (!graded) $('dTitle').textContent = doneCount ? '¡Listo! 🎉' : 'Nada pendiente por ahora ✨';
    let msg = '';
    try {
      const r = await post(API.terminar, { segundos: seconds, nuevas: learned });
      if (r.minutos) msg = `Se sumaron ${r.minutos} min a “Vocabulario” en tu registro de hoy.`;
      if (r.aviso) msg = r.aviso;
    } catch (e) { msg = 'No se pudo sumar el tiempo al registro: ' + e.message; }
    if (newLeft > 0 && newPool.length) { $('dMore').hidden = false; msg += ' Aún te quedan palabras nuevas para hoy.'; }
    else if (graded) msg += ' Meta de palabras nuevas de hoy cumplida.';
    $('dMsg').textContent = msg.trim();
  }

  // ---------- Edición de traducción ----------
  $('cEditBtn').addEventListener('click', () => {
    $('cEdit').hidden = !$('cEdit').hidden;
    $('cEditIn').value = current ? current.tr.join('; ') : '';
    if (!$('cEdit').hidden) $('cEditIn').focus();
  });
  $('cEdit').addEventListener('submit', async e => {
    e.preventDefault();
    const tr = $('cEditIn').value.trim();
    try {
      await post(API.traduccion, { id: current.id, tr });
      current.tr = tr.split(';').map(s => s.trim()).filter(Boolean);
      current.auto = false;
      $('cTr').textContent = current.tr.join(' · ') || '—';
      $('cTr').classList.remove('muted');
      $('cAuto').hidden = true; $('cEdit').hidden = true;
    } catch (err) { showError(err.message); }
  });

  // ---------- Reportar traducción y mi frase ----------
  $('cReportBtn').addEventListener('click', async () => {
    if (!current) return;
    try {
      await post(API.reportar, { id: current.id, tipo: 'traduccion' });
      current.reportada = true;
      $('cReportBtn').innerHTML = '<i class="bi bi-flag-fill"></i> Reportada';
      $('cEdit').hidden = false; $('cEditIn').value = current.tr.join('; '); $('cEditIn').focus();
    } catch (e) { showError(e.message); }
  });
  $('cFraseForm').addEventListener('submit', async e => {
    e.preventDefault();
    const f = $('cFraseIn').value.trim();
    if (!f || !current) return;
    try {
      await post(API.frase, { id: current.id, frase: f });
      current.frase = f;
      $('cFraseTxt').textContent = '«' + f + '»'; $('cFraseTxt').hidden = false; $('cFraseIn').value = '';
    } catch (err) { showError(err.message); }
  });

  // ---------- Eventos ----------
  $('bShow').addEventListener('click', reveal);
  $('bKnow').addEventListener('click', () => grade(0));
  $('cSpeak').addEventListener('click', () => current && speak(current.w));
  document.querySelectorAll('.grade').forEach(b => b.addEventListener('click', () => grade(+b.dataset.g)));
  $('bExit').addEventListener('click', async () => { await finish(); });
  document.addEventListener('keydown', e => {
    lastAction = Date.now();
    if (e.target.matches('input, textarea')) return;
    if (finished) return;
    if (e.code === 'Space' || e.key === 'Enter') { e.preventDefault(); if (!revealed) reveal(); }
    else if (['1', '2', '3', '4'].includes(e.key)) grade(+e.key);
    else if (e.key === '0') grade(0);
    else if (e.key.toLowerCase() === 'r' && current) speak(current.w);
    else if (e.key.toLowerCase() === 't' && revealed && !$('cTiemposBox').hidden) $('cTiemposBox').open = !$('cTiemposBox').open;
  });
  ['click', 'mousemove', 'touchstart'].forEach(ev => document.addEventListener(ev, () => { lastAction = Date.now(); }, { passive: true }));

  function tick() {
    if (!document.hidden && Date.now() - lastAction < 90000) seconds++;
    const m = Math.floor(seconds / 60), s = seconds % 60;
    $('sTime').textContent = `${m}:${String(s).padStart(2, '0')}`;
  }

  // ---------- Inicio ----------
  fetch(API.sesion, { credentials: 'same-origin' })
    .then(r => r.ok ? r.json() : Promise.reject(new Error('No se pudo cargar la sesión (¿sesión expirada?)')))
    .then(d => {
      $('sLoading').hidden = true;
      queue = d.repasos; newPool = d.nuevas; newLeft = d.limite_nuevas;
      timer = setInterval(tick, 1000);
      render();
    })
    .catch(e => { $('sLoading').hidden = true; showError(e.message); });
})();

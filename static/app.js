// Confirmación antes de borrar
document.querySelectorAll('form[data-confirm]').forEach(f =>
  f.addEventListener('submit', e => { if (!confirm(f.dataset.confirm)) e.preventDefault(); }));

// Cambiar la fecha recarga el formulario de ese día
document.querySelectorAll('[data-autosubmit]').forEach(el =>
  el.addEventListener('change', () => el.form.submit()));

// Tema claro / oscuro / automático
(() => {
  const btns = document.querySelectorAll('[data-theme-set]');
  const apply = pref => {
    try { localStorage.setItem('theme', pref); } catch (e) { /* */ }
    const dark = pref === 'dark' || (pref === 'auto' && matchMedia('(prefers-color-scheme: dark)').matches);
    document.documentElement.setAttribute('data-bs-theme', dark ? 'dark' : 'light');
    btns.forEach(b => b.classList.toggle('active', b.dataset.themeSet === pref));
  };
  btns.forEach(b => b.addEventListener('click', () => { apply(b.dataset.themeSet); if (window.Chart) location.reload(); }));
  btns.forEach(b => b.classList.toggle('active', b.dataset.themeSet === (document.documentElement.dataset.themePref || 'auto')));
})();

// Registrar día: total en vivo
(() => {
  const mins = document.querySelectorAll('input.mins');
  const totalEl = document.getElementById('totalLive');
  const fill = document.getElementById('totalFill');
  const badge = document.getElementById('totalBadge');
  if (!mins.length || !totalEl) return;
  function update() {
    let t = 0;
    mins.forEach(i => {
      const v = Math.max(0, parseInt(i.value || 0, 10) || 0);
      t += v;
      i.classList.toggle('has', v > 0);
    });
    totalEl.textContent = t;
    const min = +badge.dataset.min, meta = +badge.dataset.meta;
    fill.style.width = Math.min(100, t / meta * 100) + '%';
    if (t >= meta) { badge.className = 'badge rounded-pill text-bg-success'; badge.textContent = 'Meta cumplida'; }
    else if (t >= min) { badge.className = 'badge rounded-pill text-bg-success bg-opacity-75'; badge.textContent = '✔ Día cumplido'; }
    else { badge.className = 'badge rounded-pill text-bg-light'; badge.textContent = `Faltan ${min - t} min para el mínimo`; }
  }
  mins.forEach(i => {
    i.addEventListener('input', update);
    i.addEventListener('focus', () => i.select());
  });
  update();
})();

// Tablas sin scroll horizontal: si una tabla no cabe en su contenedor, cada fila se muestra como tarjeta
// (.apilada) con la etiqueta de su columna encima de cada valor.
(() => {
  const tablas = document.querySelectorAll('.table-responsive > table.table');
  if (!tablas.length) return;
  const etiquetar = t => {
    const ths = t.tHead ? [...t.tHead.rows[t.tHead.rows.length - 1].cells] : [];
    for (const tb of t.tBodies) for (const tr of tb.rows) {
      if (tr.dataset.etiquetada) continue;
      tr.dataset.etiquetada = '1';
      let col = 0;
      for (const td of tr.cells) {
        const th = ths[col]; col += td.colSpan || 1;
        if (td.colSpan > 1 || !th || td.querySelector(':scope > .td-label')) continue;
        const lab = document.createElement('span'); lab.className = 'td-label';
        th.childNodes.forEach(n => lab.appendChild(n.cloneNode(true)));
        td.prepend(lab);
      }
    }
  };
  const revisar = t => {
    const caja = t.parentElement;
    t.classList.remove('apilada');
    // No cabe: la tabla es más ancha que su caja, o (con anchos fijos) algún título ya no entra en su columna.
    const apretada = t.tHead && [...t.tHead.querySelectorAll('th')].some(th => th.scrollWidth > th.clientWidth + 1);
    if (t.offsetWidth > caja.clientWidth + 1 || apretada) { etiquetar(t); t.classList.add('apilada'); }
  };
  let pendiente = 0;
  const todo = () => { cancelAnimationFrame(pendiente); pendiente = requestAnimationFrame(() => tablas.forEach(revisar)); };
  tablas.forEach(t => t.tBodies.length && new MutationObserver(todo).observe(t.tBodies[0], { childList: true }));
  if (window.ResizeObserver) new ResizeObserver(todo).observe(document.querySelector('.main') || document.body);
  addEventListener('resize', todo);
  todo();
})();

// Sincronizar con Google Drive (botón del panel lateral y de Ajustes)
(() => {
  const btns = document.querySelectorAll('[data-sync]');
  if (!btns.length) return;
  const csrf = (document.querySelector('meta[name="csrf"]') || {}).content || '';
  const textos = document.querySelectorAll('[data-sync-texto]');
  const aviso = (msg, ok) => {
    let t = document.getElementById('syncAviso');
    if (!t) { t = document.createElement('div'); t.id = 'syncAviso'; t.setAttribute('role', 'status'); document.body.appendChild(t); }
    t.className = 'sync-aviso ' + (ok ? 'ok' : 'error'); t.textContent = msg; t.hidden = false;
    clearTimeout(t._h); t._h = setTimeout(() => { t.hidden = true; }, 6000);
  };
  btns.forEach(b => b.addEventListener('click', async () => {
    btns.forEach(x => { x.disabled = true; x.classList.add('girando'); });
    try {
      const r = await fetch('/api/sync', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF': csrf }, body: '{}' });
      const d = await r.json();
      if (!r.ok) throw new Error(d.error || 'No se pudo sincronizar.');
      textos.forEach(t => { t.textContent = d.texto; });
      btns.forEach(x => { if (x.title) x.title = 'Sincronizar ahora · ' + d.texto; });
      if (d.recibidos) { aviso(`Sincronizado: ${d.recibidos} cambios recibidos. Actualizando…`, true); setTimeout(() => location.reload(), 1200); }
      else aviso(d.subidos ? `Sincronizado: ${d.subidos} cambios subidos a tu Drive.` : 'Todo está al día.', true);
    } catch (e) { aviso(e.message, false); }
    finally { btns.forEach(x => { x.disabled = false; x.classList.remove('girando'); }); }
  }));
})();

// ---------- Voz en inglés (compartida por Estudiar, Retos y Práctica) ----------
// Tres niveles: fácil = una voz clara de EE. UU., más lenta; normal = voz natural de EE. UU. a ritmo moderado;
// difícil = ritmo nativo y acentos variados (EE. UU., Reino Unido, Australia, Irlanda, Canadá…).
window.TaapVoz = (() => {
  const NIVELES = {
    facil: { nombre: 'Fácil', vel: 0.72, desc: 'Voz clara y lenta, siempre la misma (inglés de EE. UU.).' },
    normal: { nombre: 'Normal', vel: 0.9, desc: 'Voz natural de EE. UU. a ritmo moderado.' },
    dificil: { nombre: 'Difícil', vel: 1.05, desc: 'Ritmo nativo y acentos variados: EE. UU., Reino Unido, Australia, Irlanda…' },
  };
  // Voces de Edge que se entienden mejor (dicción neutra y pausada), en orden de preferencia.
  const CLARAS = /\b(Jenny|Aria|Guy|Michelle|Christopher|Eric|Roger|Steffan|Zira|David|Mark)\b/;
  const ACENTOS = ['en-GB', 'en-AU', 'en-IE', 'en-CA', 'en-US', 'en-NZ'];
  const hay = 'speechSynthesis' in window;
  let voces = [];
  const cargar = () => { voces = hay ? speechSynthesis.getVoices().filter(v => (v.lang || '').startsWith('en')) : []; };
  if (hay) { cargar(); speechSynthesis.addEventListener('voiceschanged', cargar); }

  function nivel() {
    try { const n = localStorage.getItem('taapVoz'); return NIVELES[n] ? n : 'normal'; } catch (e) { return 'normal'; }
  }
  function setNivel(n) {
    if (!NIVELES[n]) return;
    try { localStorage.setItem('taapVoz', n); } catch (e) { /* sin almacenamiento: se usa solo en esta página */ }
    document.querySelectorAll('[data-voz-nivel]').forEach(s => { s.value = n; });
  }
  const natural = v => /natural|online/i.test(v.name);
  const hash = t => [...t].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7);

  function vozPara(n, texto) {
    const us = voces.filter(v => v.lang === 'en-US');
    if (n === 'facil') {
      return us.filter(natural).find(v => CLARAS.test(v.name)) || us.find(v => CLARAS.test(v.name)) || us[0] || voces[0] || null;
    }
    if (n === 'dificil') {  // el acento depende del texto: al repetir la misma frase suena con la misma voz
      const acentos = ACENTOS.filter(l => voces.some(v => v.lang === l));
      if (acentos.length) {
        const h = hash(texto), lang = acentos[h % acentos.length];
        const del = voces.filter(v => v.lang === lang && natural(v));
        const lista = del.length ? del : voces.filter(v => v.lang === lang);
        return lista[(h >>> 4) % lista.length];
      }
    }
    return us.find(natural) || us[0] || voces[0] || null;
  }

  // mult: 1 = velocidad normal del nivel; < 1 más lento (botón «Más lento»). n: nivel a usar (por defecto el elegido).
  function hablar(texto, mult = 1, alTerminar = null, n = nivel()) {
    if (!hay || !texto) { if (alTerminar) alTerminar(); return; }
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(texto);
    const v = vozPara(n, texto);
    u.lang = v ? v.lang : 'en-US'; if (v) u.voice = v;
    u.rate = Math.max(0.4, Math.min(1.6, NIVELES[n].vel * mult));
    if (alTerminar) u.onend = alTerminar;
    speechSynthesis.speak(u);
  }

  // Diálogos: cada personaje con su propia voz (h = 0, 1, 2…; sem = id del diálogo, para que en «difícil»
  // cada diálogo tenga sus propios acentos pero el mismo personaje suene siempre igual).
  const PAREJAS = { facil: ['Jenny', 'Guy', 'Aria', 'Christopher', 'Michelle', 'Eric'],
                    normal: ['Ava', 'Andrew', 'Emma', 'Brian', 'Aria', 'Guy'] };
  function vozHablante(n, h, sem) {
    const us = voces.filter(v => v.lang === 'en-US' && natural(v));
    if (n !== 'dificil') {
      for (let k = 0; k < PAREJAS[n].length; k++) {
        const nombre = PAREJAS[n][(h + k) % PAREJAS[n].length];
        const v = us.find(x => x.name.includes(`Microsoft ${nombre} `));
        if (v) return v;
      }
      const todas = us.length ? us : voces;
      return todas.length ? todas[h % todas.length] : null;
    }
    const acentos = ACENTOS.filter(l => voces.some(v => v.lang === l && natural(v)));
    if (!acentos.length) return vozPara('normal', '');
    const base = hash(sem || '');
    const lang = acentos[(base + h * 3) % acentos.length];
    const lista = voces.filter(v => v.lang === lang && natural(v));
    return lista[(base + h) % lista.length];
  }
  function hablarComo(texto, h, mult = 1, alTerminar = null, sem = '', n = nivel()) {
    if (!hay || !texto) { if (alTerminar) alTerminar(); return; }
    const u = new SpeechSynthesisUtterance(texto);
    const v = vozHablante(n, h, sem);
    u.lang = v ? v.lang : 'en-US'; if (v) u.voice = v;
    u.rate = Math.max(0.4, Math.min(1.6, NIVELES[n].vel * mult));
    if (alTerminar) { u.onend = alTerminar; u.onerror = alTerminar; }
    speechSynthesis.speak(u);
  }
  const callar = () => { if (hay) speechSynthesis.cancel(); };

  // Cualquier <select data-voz-nivel> de la página cambia el nivel guardado.
  document.querySelectorAll('[data-voz-nivel]').forEach(s => {
    s.value = nivel();
    s.addEventListener('change', () => { setNivel(s.value); hablar('This is how I sound.', 1); });
  });
  return { NIVELES, nivel, setNivel, hablar, hablarComo, callar, disponible: hay };
})();

// Pomodoro: cliente del motor que vive en el servidor (pomodoro.py).
// Todas las páginas y la ventana flotante comparten el mismo estado; el servidor registra los minutos
// al terminar cada bloque, aunque no haya ninguna ventana abierta.
(() => {
  const CFG = JSON.parse(document.getElementById('pomo-config').textContent);
  const SKILLS = Object.fromEntries(CFG.skills.map(([k, n]) => [k, n.split(' (')[0]]));
  const FASES = { trabajo: 'Enfoque', corto: 'Descanso corto', largo: 'Descanso largo' };
  const csrf = (document.querySelector('meta[name="csrf"]') || {}).content || '';
  let S = null, desfase = 0, avisoVisto = null, flotanteAbierta = false;

  async function post(url, body) {
    const r = await fetch(url, { method: 'POST', credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json', 'X-CSRF': csrf }, body: JSON.stringify(body || {}) });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.error || 'Error ' + r.status);
    return d;
  }

  // ---------- Sincronización ----------
  const subs = new Set();
  function emit() { if (S) subs.forEach(fn => { try { fn(S); } catch (e) { console.error(e); } }); }
  function aplicar(d) {
    if (!d || !d.cfg) return;
    desfase = d.ahora - Date.now();
    const antes = S ? S.rev : null;
    S = d;
    flotanteAbierta = !!d.flotante_abierta;
    if (d.aviso) {
      if (avisoVisto !== null && d.aviso.n !== avisoVisto) avisar(d.aviso.texto);
      avisoVisto = d.aviso.n;
    } else if (avisoVisto === null) avisoVisto = 0;
    if (antes !== null && antes !== d.rev) refrescarHoy();
    emit();
  }
  async function sync() {
    try { const r = await fetch(CFG.estado, { credentials: 'same-origin' }); if (r.ok) aplicar(await r.json()); } catch (e) { /* sin conexión */ }
  }
  async function accion(nombre, extra) {
    const d = await post(CFG.accion, { accion: nombre, ...(extra || {}) });
    aplicar(d.estado);
    if (d.hoy) setHoy(d.hoy);
    return d;
  }
  const restante = () => !S ? 0 : S.estado === 'run' ? Math.max(0, S.fin - (Date.now() + desfase)) : S.restante;

  // ---------- Resumen de hoy ----------
  let hoyCache = null;
  const hoySubs = new Set();
  function setHoy(d) { hoyCache = d; hoySubs.forEach(fn => fn(d)); }
  async function refrescarHoy() {
    try { const r = await fetch(CFG.hoy, { credentials: 'same-origin' }); if (r.ok) setHoy(await r.json()); } catch (e) { /* */ }
  }

  // ---------- Avisos (si la ventana flotante está abierta, ella avisa con el sonido de Windows) ----------
  let audio = null;
  function beep() {
    try {
      audio = audio || new (window.AudioContext || window.webkitAudioContext)();
      [0, 0.35, 0.7].forEach(t => {
        const o = audio.createOscillator(), g = audio.createGain();
        o.frequency.value = 880; o.connect(g); g.connect(audio.destination);
        g.gain.setValueAtTime(0.0001, audio.currentTime + t);
        g.gain.exponentialRampToValueAtTime(0.25, audio.currentTime + t + 0.02);
        g.gain.exponentialRampToValueAtTime(0.0001, audio.currentTime + t + 0.3);
        o.start(audio.currentTime + t); o.stop(audio.currentTime + t + 0.32);
      });
    } catch (e) { /* */ }
  }
  function avisar(texto) {
    if (flotanteAbierta || document.hidden || !S || !S.cfg.sonido) return;
    beep();
    try { if ('Notification' in window && Notification.permission === 'granted') new Notification('Taap · Pomodoro', { body: texto, silent: true }); } catch (e) { /* */ }
  }

  // ---------- Ventana flotante ----------
  async function flotante(acc, valor) {
    try {
      const d = await post(CFG.flotante, { accion: acc, valor });
      flotanteAbierta = d.abierta;
      if (acc === 'abrir' && !d.disponible) abrirPopupNavegador();
      return d;
    } catch (e) { if (acc === 'abrir') abrirPopupNavegador(); return null; }
  }
  function abrirPopupNavegador() {  // respaldo si Taap no se abrió desde el acceso directo
    const w = window.open(CFG.mini, 'pomodoro_flotante', 'popup,width=260,height=92');
    if (w) w.focus();
  }

  const mmss = ms => { const t = Math.ceil(ms / 1000); return `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}`; };

  window.Pomo = {
    get: () => S, restante, mmss, SKILLS, FASES, post, encimaUrl: CFG.encima,
    start: () => accion('start'), pause: () => accion('pause'),
    toggle: () => {
      try { if ('Notification' in window && Notification.permission === 'default') Notification.requestPermission(); } catch (e) { /* */ }
      try { audio = audio || new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { /* */ }
      return accion('toggle');
    },
    reset: () => accion('reset'), skip: () => accion('skip'),
    terminarYGuardar: async () => (await accion('guardar')).mensaje,
    setSkill: k => accion('skill', { habilidad: k }), setCfg: c => accion('cfg', c),
    openPopout: () => flotante('abrir'), flotante,
    subscribe(fn) { subs.add(fn); if (S) fn(S); return () => subs.delete(fn); },
    onHoy(fn) { hoySubs.add(fn); if (hoyCache) fn(hoyCache); else refrescarHoy(); },
    refrescarHoy,
  };

  // ---------- Bucles ----------
  sync();
  setInterval(sync, 1500);
  setInterval(() => { if (S && S.estado === 'run') emit(); }, 250);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) sync(); });
  // Señal de vida para la app de escritorio: mientras alguna ventana esté abierta, el servidor sigue encendido.
  setInterval(() => fetch(CFG.ping, { credentials: 'same-origin' }).catch(() => {}), 30000);

  // ---------- Widgets globales: barra lateral, chip móvil y título ----------
  const side = document.querySelector('[data-pomo-side]');
  const chip = document.querySelector('[data-pomo-chip]');
  const titulo = document.title;
  const esMini = document.body.classList.contains('mini');
  window.Pomo.subscribe(s => {
    const activo = s.estado !== 'idle';
    const t = mmss(restante());
    if (side) {
      side.hidden = !activo;
      side.querySelector('[data-pomo-time]').textContent = t;
      side.querySelector('[data-pomo-fase]').textContent = (s.estado === 'pause' ? '⏸ ' : '') + FASES[s.fase];
      side.querySelector('[data-pomo-skill]').textContent = s.fase === 'trabajo' ? SKILLS[s.habilidad] : '';
    }
    if (chip) { chip.hidden = !activo; chip.textContent = (s.estado === 'pause' ? '⏸ ' : '⏱ ') + t; }
    if (esMini) document.title = `⏱ ${t} · ${s.fase === 'trabajo' ? SKILLS[s.habilidad] : FASES[s.fase]}`;
    else document.title = activo ? `${s.estado === 'pause' ? '⏸' : '▶'} ${t} · ${titulo}` : titulo;
  });
  document.querySelectorAll('[data-pomo-popout]').forEach(b => b.addEventListener('click', e => { e.preventDefault(); window.Pomo.openPopout(); }));
})();

// Interfaz del Pomodoro: la usan la página /pomodoro y la ventana flotante /pomodoro/mini.
(() => {
  const P = window.Pomo;
  const root = document.querySelector('[data-pomo-ui]');
  if (!P || !root) return;
  const q = sel => root.querySelector(sel);
  const qa = sel => root.querySelectorAll(sel);

  // ---------- Anillo y textos ----------
  const ring = q('[data-pomo-ring]');
  const prog = ring && ring.querySelector('.prog');
  const LARGO = prog ? 2 * Math.PI * prog.r.baseVal.value : 0;
  if (prog) prog.style.strokeDasharray = LARGO;

  function pintar(s) {
    if (!s) return;
    const rest = P.restante();
    q('[data-pomo-big]').textContent = P.mmss(rest);
    q('[data-pomo-label]').textContent = (s.estado === 'pause' ? 'En pausa · ' : '') + P.FASES[s.fase];
    if (prog) prog.style.strokeDashoffset = LARGO * (1 - rest / s.duracion);
    if (ring) ring.classList.toggle('descanso', s.fase !== 'trabajo');
    const t = q('[data-pomo-btn="toggle"]');
    t.innerHTML = s.estado === 'run' ? '<i class="bi bi-pause-fill"></i> Pausar'
      : `<i class="bi bi-play-fill"></i> ${s.estado === 'pause' ? 'Continuar' : 'Iniciar'}`;
    t.classList.toggle('btn-primary', s.estado !== 'run');
    t.classList.toggle('btn-outline-primary', s.estado === 'run');
    const g = q('[data-pomo-btn="save"]');
    if (g) g.disabled = !(s.fase === 'trabajo' && s.estado !== 'idle');
    qa('[data-skill]').forEach(b => {
      const on = b.dataset.skill === s.habilidad;
      b.classList.toggle('btn-primary', on); b.classList.toggle('btn-outline-secondary', !on);
      b.setAttribute('aria-pressed', on);
    });
    const sel = q('select[data-pomo-skill-select]');
    if (sel && sel.value !== s.habilidad) sel.value = s.habilidad;
    const dots = q('[data-pomo-dots]');
    if (dots) {
      const n = s.cfg.ciclos, hechos = s.hechos % n || (s.hechos && s.fase === 'largo' ? n : 0);
      if (dots.children.length !== n) dots.innerHTML = '<span></span>'.repeat(n);
      [...dots.children].forEach((d, i) => d.classList.toggle('on', i < hechos));
    }
    const cfgForm = q('[data-pomo-cfg]');
    if (cfgForm && !cfgForm.contains(document.activeElement)) {
      for (const el of cfgForm.elements) {
        if (!el.name) continue;
        if (el.type === 'checkbox') el.checked = !!s.cfg[el.name]; else el.value = s.cfg[el.name];
      }
    }
  }
  P.subscribe(pintar);

  // ---------- Botones ----------
  qa('[data-pomo-btn]').forEach(b => b.addEventListener('click', () => {
    const a = b.dataset.pomoBtn;
    if (a === 'toggle') P.toggle();
    else if (a === 'reset') P.reset();
    else if (a === 'skip') P.skip();
    else if (a === 'save') P.terminarYGuardar().then(m => aviso(m || 'Listo.'));
  }));
  qa('[data-skill]').forEach(b => b.addEventListener('click', () => P.setSkill(b.dataset.skill)));
  const sel = q('select[data-pomo-skill-select]');
  if (sel) sel.addEventListener('change', () => P.setSkill(sel.value));
  const cfgForm = q('[data-pomo-cfg]');
  if (cfgForm) cfgForm.addEventListener('submit', e => e.preventDefault());
  if (cfgForm) cfgForm.addEventListener('change', () => {
    const d = {};
    for (const el of cfgForm.elements) if (el.name) d[el.name] = el.type === 'checkbox' ? el.checked : el.value;
    P.setCfg(d);
  });

  // Atajos: Espacio iniciar/pausar
  document.addEventListener('keydown', e => {
    if (e.target.matches('input, select, textarea, button')) return;
    if (e.code === 'Space') { e.preventDefault(); P.toggle(); }
  });

  function aviso(txt) {
    const el = q('[data-pomo-aviso]');
    if (!el) return;
    el.textContent = txt; el.hidden = false;
    clearTimeout(aviso.t); aviso.t = setTimeout(() => { el.hidden = true; }, 5000);
  }

  // ---------- Ventana flotante ----------
  const panel = q('[data-flot-panel]');
  if (panel || root.querySelector('[data-flot]') || document.querySelector('[data-flot]')) {
    const todos = document.querySelectorAll('[data-flot]');
    const enc = document.querySelector('[data-flot-encima]');
    function pintarFlot(d) {
      if (!d) return;
      const est = document.querySelector('[data-flot-estado]');
      if (est) { est.textContent = d.abierta ? 'Abierta' : 'Cerrada'; est.className = 'badge ' + (d.abierta ? 'text-bg-success' : 'text-bg-light'); }
      const nd = document.querySelector('[data-flot-nodisp]'); if (nd) nd.hidden = d.disponible;
      const lb = document.querySelector('[data-flot-label]'); if (lb) lb.textContent = d.abierta ? 'Cerrar ventana flotante' : 'Abrir ventana flotante';
      todos.forEach(b => {
        if (b.dataset.flot === 'tamano') b.classList.toggle('active', d.prefs.tamano === b.dataset.valor);
        if (b.dataset.flot === 'tema') b.classList.toggle('active', d.prefs.tema === b.dataset.valor);
      });
      if (enc) enc.checked = !!d.prefs.encima;
    }
    async function estadoFlot() {
      try { const r = await fetch(JSON.parse(document.getElementById('pomo-config').textContent).flotante, { credentials: 'same-origin' }); if (r.ok) pintarFlot(await r.json()); } catch (e) { /* */ }
    }
    todos.forEach(b => b.addEventListener('click', async () => {
      const d = await P.flotante(b.dataset.flot, b.dataset.valor);
      pintarFlot(d); setTimeout(estadoFlot, 700);
    }));
    if (enc) enc.addEventListener('change', async () => pintarFlot(await P.flotante('encima', enc.checked)));
    estadoFlot(); setInterval(estadoFlot, 3000);
  }

  // ---------- Tiempos de hoy ----------
  const hoyBox = q('[data-pomo-hoy]');
  if (hoyBox) {
    P.onHoy(d => {
      const max = Math.max(1, ...d.skills.map(s => s.min));
      q('[data-hoy-total]').textContent = d.total;
      q('[data-hoy-pomos]').textContent = d.pomodoros;
      const fill = q('[data-hoy-fill]');
      if (fill) fill.style.width = Math.min(100, d.total / d.meta * 100) + '%';
      const meta = q('[data-hoy-meta]');
      if (meta) meta.textContent = d.total >= d.meta ? 'Meta cumplida 🏆' : d.total >= d.minimo ? '✔ Mínimo cumplido' : `Faltan ${d.minimo - d.total} min para el mínimo`;
      hoyBox.replaceChildren(...d.skills.filter(s => s.min > 0 || !hoyBox.dataset.soloActivas).map(s => {
        const row = document.createElement('div'); row.className = 'skill-row';
        const n = document.createElement('span'); n.textContent = s.name; if (!s.min) n.className = 'text-body-secondary';
        const v = document.createElement('b'); v.className = 'nums'; v.textContent = s.min + ' min';
        const bar = document.createElement('div'); bar.className = 'bar';
        const f = document.createElement('div'); f.className = 'fill'; f.style.width = (s.min / max * 100) + '%';
        bar.append(f); row.append(n, v, bar); return row;
      }));
      if (!hoyBox.children.length) hoyBox.innerHTML = '<p class="small text-body-secondary mb-0">Aún no hay minutos hoy.</p>';
      const lista = q('[data-hoy-bloques]');
      if (lista) {
        lista.replaceChildren(...d.bloques.map(b => {
          const li = document.createElement('li'); li.className = 'list-group-item d-flex justify-content-between px-0';
          const a = document.createElement('span'); a.textContent = `${b.fin} · ${b.hab}`;
          const c = document.createElement('span'); c.className = 'text-body-secondary nums';
          c.textContent = `${b.min} min${b.completo ? '' : ' (parcial)'}`;
          li.append(a, c); return li;
        }));
        if (!d.bloques.length) lista.innerHTML = '<li class="list-group-item px-0 text-body-secondary small">Sin bloques todavía.</li>';
      }
    });
    setInterval(P.refrescarHoy, 60000);
  }
})();

// Ventana flotante del Pomodoro: una tira mínima (≈ 250×90 px) que no estorba.
// Clic en el círculo = iniciar/pausar · clic en la habilidad = cambiarla · rueda del mouse sobre el tiempo = ±1 min (en pausa).
(() => {
  const P = window.Pomo;
  if (!P) return;
  const $ = id => document.getElementById(id);
  const pm = $('pm');
  const keys = Object.keys(P.SKILLS);
  const LARGO = 2 * Math.PI * 15;
  $('pmProg').style.strokeDasharray = LARGO;

  function pintar(s) {
    if (!s) return;
    const rest = P.restante();
    pm.dataset.fase = s.fase === 'trabajo' ? 'trabajo' : 'descanso';
    pm.dataset.estado = s.estado;
    $('pmTime').textContent = P.mmss(rest);
    $('pmProg').style.strokeDashoffset = LARGO * (1 - rest / s.duracion);
    $('pmBar').style.width = (100 - rest / s.duracion * 100) + '%';
    $('pmIcon').className = 'bi ' + (s.estado === 'run' ? 'bi-pause-fill' : 'bi-play-fill');
    $('pmSkill').textContent = s.fase === 'trabajo' ? P.SKILLS[s.habilidad] : P.FASES[s.fase];
    $('pmSkill').title = s.fase === 'trabajo' ? 'Clic para cambiar de habilidad' : '';
    $('pmSave').disabled = !(s.fase === 'trabajo' && s.estado !== 'idle');
    if ($('pmSelect').value !== s.habilidad) $('pmSelect').value = s.habilidad;
  }
  P.subscribe(pintar);

  P.onHoy(d => {
    $('pmHoy').textContent = `${d.total}/${d.meta} min`;
    $('pmHoy').title = `Hoy: ${d.total} min · ${d.pomodoros} pomodoros`;
    const max = Math.max(1, ...d.skills.map(s => s.min));
    $('pmLista').replaceChildren(...d.skills.filter(s => s.min > 0).map(s => {
      const r = document.createElement('div'); r.className = 'pm-row';
      const n = document.createElement('span'); n.textContent = s.name;
      const b = document.createElement('i'); b.style.width = (s.min / max * 100) + '%';
      const m = document.createElement('b'); m.className = 'nums'; m.textContent = s.min;
      r.append(n, b, m); return r;
    }));
  });
  setInterval(P.refrescarHoy, 60000);

  function toast(t) {
    const el = $('pmToast'); el.textContent = t; el.hidden = false;
    clearTimeout(toast.t); toast.t = setTimeout(() => { el.hidden = true; }, 2600);
  }

  $('pmToggle').addEventListener('click', () => P.toggle());
  $('pmTime').addEventListener('click', () => P.toggle());
  $('pmSkip').addEventListener('click', () => P.skip());
  $('pmSave').addEventListener('click', () => P.terminarYGuardar().then(m => toast(m || 'Listo')));
  $('pmSkill').addEventListener('click', () => {
    const s = P.get();
    if (!s) return;
    if (s.fase !== 'trabajo') return;
    P.setSkill(keys[(keys.indexOf(s.habilidad) + 1) % keys.length]);
  });
  $('pmSelect').addEventListener('change', () => P.setSkill($('pmSelect').value));
  // Rueda del mouse sobre el tiempo: ajusta la duración del enfoque cuando no está corriendo
  $('pmTime').addEventListener('wheel', e => {
    const s = P.get();
    if (!s) return;
    if (s.estado !== 'idle' || s.fase !== 'trabajo') return;
    e.preventDefault();
    const nuevo = Math.max(5, Math.min(90, s.cfg.trabajo + (e.deltaY < 0 ? 5 : -5)));
    P.setCfg({ trabajo: nuevo });
    toast(`Enfoque: ${nuevo} min`);
  }, { passive: false });
  document.addEventListener('keydown', e => {
    if (e.target.matches('select, input')) return;
    if (e.code === 'Space') { e.preventDefault(); P.toggle(); }
  });

  // ---------- Siempre visible (Windows) ----------
  const pin = $('pmPin');
  let encima = true;
  try { encima = localStorage.getItem('pomo.encima') !== '0'; } catch (e) { /* */ }
  async function aplicar() {
    pin.setAttribute('aria-pressed', encima);
    pin.classList.toggle('on', encima);
    pin.title = encima ? 'Siempre visible: activado' : 'Siempre visible: desactivado';
    try { await P.post(P.encimaUrl, { on: encima }); } catch (e) { /* fuera de Windows no aplica */ }
  }
  pin.addEventListener('click', () => {
    encima = !encima;
    try { localStorage.setItem('pomo.encima', encima ? '1' : '0'); } catch (e) { /* */ }
    aplicar();
  });
  setTimeout(aplicar, 700);
  setTimeout(aplicar, 2500);
})();

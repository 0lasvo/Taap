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

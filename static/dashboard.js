// Dashboard interactivo: registro rápido, anillo de hoy, rangos de actividad, detalle por día y pronóstico.
(() => {
  const root = document.getElementById('dash');
  const data = JSON.parse(document.getElementById('chart-data').textContent);
  const csrf = document.querySelector('meta[name="csrf"]').content;
  const META = +root.dataset.meta, MINIMO = +root.dataset.minimo;
  const css = getComputedStyle(document.documentElement);
  const v = n => css.getPropertyValue(n).trim();
  const $ = s => root.querySelector(s);
  // Paleta editorial: los acentos del sistema + dos neutros de apoyo
  const palette = ['--pink', '--yellow', '--teal', '--coral', '--extra1', '--extra2'].map(v).concat('#B5B5B5');
  const INK = v('--ink');
  Chart.defaults.color = v('--muted');
  Chart.defaults.borderColor = v('--divider');
  Chart.defaults.font.family = '"Inter", "Segoe UI", system-ui, sans-serif';
  Chart.defaults.font.weight = 500;
  Chart.defaults.plugins.tooltip.backgroundColor = INK;
  Chart.defaults.plugins.tooltip.titleColor = v('--surface');
  Chart.defaults.plugins.tooltip.bodyColor = v('--surface');
  Chart.defaults.plugins.tooltip.footerColor = v('--surface');
  Chart.defaults.plugins.tooltip.cornerRadius = 4;
  Chart.defaults.plugins.tooltip.boxPadding = 4;
  Chart.defaults.maintainAspectRatio = false;
  Chart.defaults.plugins.tooltip.padding = 10;

  // ---------- Saludo ----------
  const h = new Date().getHours();
  $('[data-saludo]').textContent = h < 12 ? 'Buenos días' : h < 19 ? 'Buenas tardes' : 'Buenas noches';

  // ---------- Anillo de hoy ----------
  const ring = $('[data-ring]');
  const LARGO = 2 * Math.PI * 52;
  ring.style.strokeDasharray = LARGO;
  const mark = $('[data-min-mark]');
  mark.setAttribute('transform', `rotate(${Math.min(1, MINIMO / META) * 360} 60 60)`);
  function pintarHoy(total) {
    $('[data-hoy-total]').textContent = total;
    ring.style.strokeDashoffset = LARGO * (1 - Math.min(1, total / META));
    ring.classList.toggle('ok', total >= MINIMO);
    const msg = $('[data-hoy-msg]');
    if (total === 0) msg.textContent = `Un Pomodoro de ${MINIMO} min mantiene tu racha.`;
    else if (total < MINIMO) msg.textContent = `Te faltan ${MINIMO - total} min para el mínimo.`;
    else if (total < META) msg.textContent = `✔ Mínimo cumplido · ${META - total} min para la meta.`;
    else msg.textContent = '🏆 ¡Meta del día completa!';
  }

  // ---------- Registro rápido ----------
  const quick = $('[data-quick]');
  function pintarQuick(skills) {
    const max = Math.max(30, ...skills.map(s => s.min));
    quick.replaceChildren(...skills.map((s, i) => {
      const t = document.createElement('div'); t.className = 'quick-tile' + (s.min ? ' has' : ''); t.style.setProperty('--c', palette[i]);
      t.innerHTML = `<div class="q-top"><span class="q-name"></span><b class="q-min nums"></b></div>
        <div class="q-bar"><div style="width:${s.min / max * 100}%"></div></div>
        <div class="q-btns"><button type="button" data-m="-5" aria-label="Restar 5 minutos">−5</button>
        <button type="button" data-m="5">+5</button><button type="button" data-m="15">+15</button><button type="button" data-m="25">+25</button></div>`;
      t.querySelector('.q-name').textContent = s.name;
      t.querySelector('.q-min').textContent = s.min + ' min';
      t.querySelectorAll('button').forEach(b => b.addEventListener('click', () => sumar(s.k, +b.dataset.m, t)));
      return t;
    }));
  }
  let ocupado = false;
  async function sumar(k, m, tile) {
    if (ocupado) return;
    ocupado = true; tile.classList.add('busy');
    try {
      const r = await fetch(root.dataset.apiSumar, { method: 'POST', credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-CSRF': csrf }, body: JSON.stringify({ habilidad: k, minutos: m }) });
      const d = await r.json();
      if (!r.ok) throw new Error(d.error || 'Error');
      pintarQuick(d.skills); pintarHoy(d.total);
      root.querySelectorAll('[data-kpi]').forEach(el => { if (d[el.dataset.kpi] !== undefined) el.textContent = d[el.dataset.kpi]; });
      const nuevo = quick.children[d.skills.findIndex(s => s.k === k)];
      if (nuevo) { nuevo.classList.add('pulse'); setTimeout(() => nuevo.classList.remove('pulse'), 500); }
      cargarSerie(rango);
    } catch (e) { alert('No se pudo registrar: ' + e.message); }
    ocupado = false;
  }
  pintarQuick(data.hoy.skills); pintarHoy(data.hoy.total);

  // ---------- Pomodoro rápido ----------
  const selPomo = $('[data-quick-pomo-skill]');
  if (window.Pomo) {
    let elegida = false;
    selPomo.addEventListener('change', () => { elegida = true; });
    window.Pomo.subscribe(s => { if (!elegida && s) selPomo.value = s.habilidad; });
    $('[data-quick-pomo]').addEventListener('click', async () => {
      await window.Pomo.setSkill(selPomo.value);
      const s = window.Pomo.get();
      if (!s || s.estado !== 'run') await window.Pomo.start();
      window.Pomo.openPopout();
    });
    window.Pomo.onHoy(d => { if (!ocupado) { pintarQuick(d.skills); pintarHoy(d.total); } });
  }

  // ---------- Actividad por rango ----------
  let rango = 30, chAct = null, chHab = null, serieActual = null;
  async function cargarSerie(dias) {
    rango = dias;
    root.querySelectorAll('[data-rango] button').forEach(b => b.classList.toggle('active', +b.dataset.dias === dias));
    const r = await fetch(`${root.dataset.apiSerie}?dias=${dias}`, { credentials: 'same-origin' });
    if (!r.ok) return;
    const d = await r.json();
    serieActual = d;
    $('[data-r="horas"]').textContent = (d.resumen.minutos / 60).toFixed(1).replace('.', ',');
    $('[data-r="activos"]').textContent = `${d.resumen.dias_activos}/${d.resumen.dias}`;
    $('[data-r="promedio"]').textContent = d.resumen.promedio;
    const ocultas = chAct ? chAct.data.datasets.map((ds, i) => !chAct.isDatasetVisible(i)) : [];
    const datasets = [
      ...d.series.map((s, i) => ({ type: 'bar', label: s.name, data: s.data, backgroundColor: palette[i], stack: 'm',
        borderColor: INK, borderWidth: d.labels.length <= 60 ? 1 : 0, borderRadius: 0, hidden: ocultas[i] || false })),
      { type: 'line', label: d.semanal ? 'Mínimo semanal' : 'Mínimo', data: d.labels.map(() => d.minimo),
        borderColor: INK, borderDash: [5, 4], pointRadius: 0, borderWidth: 1.5 },
    ];
    if (chAct) { chAct.data.labels = d.labels; chAct.data.datasets = datasets; chAct.update(); }
    else {
      chAct = new Chart(document.getElementById('chActividad'), {
        data: { labels: d.labels, datasets },
        options: {
          interaction: { mode: 'index', intersect: false },
          scales: { x: { stacked: true, grid: { display: false }, ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: 12 } },
                    y: { stacked: true, beginAtZero: true, title: { display: true, text: 'minutos' } } },
          plugins: {
            legend: { labels: { boxWidth: 10, boxHeight: 10, usePointStyle: true, pointStyle: 'rect' } },
            tooltip: { filter: it => it.raw > 0 || it.dataset.type === 'line',
              callbacks: { footer: items => `Total: ${items.filter(i => i.dataset.type === 'bar').reduce((a, i) => a + i.raw, 0)} min` } },
          },
          onClick: (ev, els) => {
            if (!els.length || serieActual.semanal) return;
            const i = els[0].index;
            const hoy = new Date(); const dia = new Date(hoy.getFullYear(), hoy.getMonth(), hoy.getDate() - (serieActual.labels.length - 1 - i));
            abrirDia(`${dia.getFullYear()}-${String(dia.getMonth() + 1).padStart(2, '0')}-${String(dia.getDate()).padStart(2, '0')}`);
          },
          onHover: (ev, els) => { ev.native.target.style.cursor = els.length && !serieActual.semanal ? 'pointer' : 'default'; },
        },
      });
    }
    const hab = d.habilidades.map((x, i) => ({ ...x, c: palette[i] })).filter(x => x.min > 0);
    const habData = { labels: hab.length ? hab.map(x => x.name) : ['Sin datos'],
      datasets: [{ data: hab.length ? hab.map(x => x.min) : [1], backgroundColor: hab.length ? hab.map(x => x.c) : [v('--h0')],
        borderColor: INK, borderWidth: 1.5, hoverOffset: 6 }] };
    if (chHab) { chHab.data = habData; chHab.update(); }
    else {
      chHab = new Chart(document.getElementById('chHabilidades'), {
        type: 'doughnut', data: habData,
        options: { cutout: '62%', plugins: { legend: { position: 'bottom', labels: { boxWidth: 10, usePointStyle: true, pointStyle: 'rect' } },
          tooltip: { callbacks: { label: c => hab.length ? `${c.label}: ${(c.parsed / 60).toFixed(1)} h (${Math.round(c.parsed / hab.reduce((a, x) => a + x.min, 0) * 100)}%)` : 'Registra tu primer día' } } } },
      });
    }
  }
  root.querySelectorAll('[data-rango] button').forEach(b => b.addEventListener('click', () => cargarSerie(+b.dataset.dias)));
  cargarSerie(30);

  // ---------- Detalle de un día ----------
  const modalEl = document.getElementById('diaModal');
  const modal = bootstrap.Modal.getOrCreateInstance(modalEl);
  async function abrirDia(iso) {
    const r = await fetch(`${root.dataset.apiDia}?fecha=${iso}`, { credentials: 'same-origin' });
    if (!r.ok) return;
    const d = await r.json();
    document.getElementById('diaTitulo').textContent = d.titulo;
    document.getElementById('diaEditar').href = d.editar;
    const c = document.getElementById('diaCuerpo'); c.replaceChildren();
    const total = document.createElement('div'); total.className = 'd-flex align-items-baseline gap-2 mb-3';
    total.innerHTML = `<span class="kpi-value"></span><span class="text-body-secondary">min</span><span class="badge rounded-pill ms-auto"></span>`;
    total.children[0].textContent = d.total;
    const bd = total.children[2];
    bd.className += d.total >= d.minimo ? ' text-bg-success' : d.total ? ' text-bg-warning' : ' text-bg-light';
    bd.textContent = d.total >= d.minimo ? 'Día cumplido' : d.total ? 'Bajo el mínimo' : 'Sin registro';
    c.append(total);
    const max = Math.max(1, ...d.skills.map(s => s.min));
    d.skills.filter(s => s.min > 0).forEach(s => {
      const row = document.createElement('div'); row.className = 'skill-row mb-2';
      const n = document.createElement('span'); n.textContent = s.name;
      const m = document.createElement('b'); m.className = 'nums'; m.textContent = s.min + ' min';
      const bar = document.createElement('div'); bar.className = 'bar'; bar.innerHTML = `<div class="fill" style="width:${s.min / max * 100}%"></div>`;
      row.append(n, m, bar); c.append(row);
    });
    const extra = [];
    if (d.pomodoros.length) extra.push(`🍅 ${d.pomodoros.length} pomodoro(s): ` + d.pomodoros.map(p => `${p.fin} ${p.hab} (${p.min})`).join(', '));
    if (d.vocab) extra.push(`📚 Vocabulario: ${d.vocab.repasos} repasos, ${d.vocab.nuevas} nuevas`);
    if (d.retos.length) extra.push(`🎯 Retos: ` + d.retos.map(x => `${x.aciertos}/${x.total} (${x.puntos} pts)`).join(', '));
    if (d.energia) extra.push(`⚡ Energía: ${d.energia}/5`);
    if (d.notas) extra.push(`📝 ${d.notas}`);
    extra.forEach(t => { const p = document.createElement('p'); p.className = 'small mb-1'; p.textContent = t; c.append(p); });
    if (!d.total && !extra.length) { const p = document.createElement('p'); p.className = 'text-body-secondary mb-0'; p.textContent = 'No registraste nada este día.'; c.append(p); }
    modal.show();
  }
  root.querySelectorAll('[data-dia]').forEach(b => b.addEventListener('click', () => abrirDia(b.dataset.dia)));

  // ---------- Pronóstico de repasos ----------
  fetch(root.dataset.apiPronostico, { credentials: 'same-origin' }).then(r => r.json()).then(p => {
    new Chart(document.getElementById('chPronostico'), {
      type: 'bar',
      data: { labels: p.labels, datasets: [{ label: 'Repasos', data: p.data, borderRadius: 0, borderColor: INK, borderWidth: 1.5,
        backgroundColor: p.data.map((_, i) => i === 0 ? v('--yellow') : v('--surface')) }] },
      options: { plugins: { legend: { display: false } }, scales: { x: { grid: { display: false } }, y: { beginAtZero: true, ticks: { precision: 0 } } } },
    });
  }).catch(() => {});

  // ---------- Tests ----------
  const el = document.getElementById('chTests');
  if (el) {
    new Chart(el, {
      type: 'line',
      data: { labels: data.tests.map(t => t.label),
        datasets: [{ label: 'Puntaje', data: data.tests.map(t => t.score), borderColor: v('--green'),
          backgroundColor: v('--green'), tension: 0, pointRadius: 5, pointBorderColor: INK, pointBorderWidth: 1.5 }] },
      options: { plugins: { legend: { display: false }, tooltip: { callbacks: { afterLabel: c => 'Nivel: ' + data.tests[c.dataIndex].nivel } } },
        scales: { y: { beginAtZero: true, suggestedMax: 100 } } },
    });
  }
})();

// Comprensión auditiva: reproduce el diálogo con una voz por personaje, preguntas y transcripción.
(() => {
  const root = document.getElementById('escucha');
  if (!root) return;
  const $ = id => document.getElementById(id);
  const csrf = document.querySelector('meta[name="csrf"]').content;
  const LINEAS = JSON.parse($('lineas').textContent);
  const AID = root.dataset.id;
  let escuchas = 0, sonando = false, turno = 0, segundos = 0, ultima = Date.now(), vioTexto = false;
  ['keydown', 'mousedown', 'touchstart'].forEach(e => addEventListener(e, () => { ultima = Date.now(); }, { passive: true }));
  setInterval(() => { if (!document.hidden && (sonando || Date.now() - ultima < 90000)) segundos++; }, 1000);

  function marcar(k) {
    document.querySelectorAll('#eTexto li').forEach(li => li.classList.toggle('sonando', +li.dataset.linea === k));
  }
  function parar() {
    turno++; sonando = false; window.TaapVoz && TaapVoz.callar(); marcar(-1);
    $('eParar').disabled = true; $('eReproducir').disabled = false; $('eLento').disabled = false;
  }
  function reproducir(mult) {
    if (!window.TaapVoz || !TaapVoz.disponible) { alert('Tu navegador no tiene voces en inglés disponibles.'); return; }
    parar();
    const mio = ++turno;
    sonando = true; escuchas++;
    $('eVeces').textContent = `${escuchas} ${escuchas === 1 ? 'escucha' : 'escuchas'}`;
    $('eParar').disabled = false; $('eReproducir').disabled = true; $('eLento').disabled = true;
    const decir = k => {
      if (mio !== turno) return;
      if (k >= LINEAS.length) { parar(); return; }
      marcar(k);
      const [h, t] = LINEAS[k];
      // pausa natural entre turnos de distinto personaje
      TaapVoz.hablarComo(t, h, mult, () => setTimeout(() => decir(k + 1), LINEAS[k + 1] && LINEAS[k + 1][0] !== h ? 350 : 150), AID);
    };
    decir(0);
  }
  $('eReproducir').addEventListener('click', () => reproducir(1));
  $('eLento').addEventListener('click', () => reproducir(0.8));
  $('eParar').addEventListener('click', parar);
  document.querySelectorAll('#eTexto .ej-play').forEach(b => b.addEventListener('click', () => {
    parar(); TaapVoz.hablarComo(b.dataset.t, +b.dataset.h, 1, null, AID);
  }));
  $('eVerTexto').addEventListener('click', () => {
    const ver = $('eTexto').hidden;
    $('eTexto').hidden = !ver; $('eTextoAviso').hidden = ver;
    $('eVerTexto').innerHTML = ver ? '<i class="bi bi-eye-slash"></i> Ocultar' : '<i class="bi bi-eye"></i> Mostrar';
    if (ver) vioTexto = true;
  });

  $('ePreguntas').addEventListener('submit', async ev => {
    ev.preventDefault();
    const sets = [...ev.target.querySelectorAll('fieldset')];
    if (sets.some(f => !f.querySelector('input:checked'))) {
      $('eResultado').hidden = false; $('eResultado').className = 'alert alert-warning'; $('eResultado').textContent = 'Responde todas las preguntas.'; return;
    }
    if (!escuchas) {
      $('eResultado').hidden = false; $('eResultado').className = 'alert alert-warning'; $('eResultado').textContent = 'Escucha el audio al menos una vez antes de responder.'; return;
    }
    let ok = 0;
    sets.forEach(f => {
      const r = +f.dataset.r, el = +f.querySelector('input:checked').value;
      if (r === el) ok++;
      f.querySelectorAll('.form-check').forEach((d, k) => {
        d.classList.toggle('resp-ok', k === r); d.classList.toggle('resp-mal', k === el && el !== r);
      });
      f.querySelectorAll('input').forEach(i => { i.disabled = true; });
    });
    $('eComprobar').disabled = true;
    const conAyuda = vioTexto;  // antes de abrir la transcripción automáticamente
    if ($('eTexto').hidden) $('eVerTexto').click();
    const pct = Math.round(ok / sets.length * 100);
    let msg = `${ok} de ${sets.length} (${pct} %). ` + (pct === 100 ? '¡Excelente oído! 🎧' : pct >= 75 ? '¡Muy bien!' : 'Vuelve a escucharlo leyendo la transcripción y repítelo en unos días.');
    if (conAyuda) msg += ' (Abriste la transcripción antes de responder: la próxima vez intenta solo con el oído.)';
    try {
      const r = await fetch(root.dataset.api, { method: 'POST', credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-CSRF': csrf },
        body: JSON.stringify({ id: AID, aciertos: ok, total: sets.length, escuchas, segundos }) });
      const d = await r.json();
      if (!r.ok) throw new Error(d.error || 'Error ' + r.status);
      if (d.minutos) msg += ` Se sumaron ${d.minutos} min a Listening.`;
    } catch (e) { msg += ' No se pudo guardar: ' + e.message; }
    $('eResultado').hidden = false; $('eResultado').className = 'alert ' + (pct >= 75 ? 'alert-success' : 'alert-warning');
    $('eResultado').textContent = msg;
    if ($('eSiguiente')) $('eSiguiente').hidden = false;
  });
})();

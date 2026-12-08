// Práctica: lectura graduada, shadowing, escritura y test de ubicación.
(() => {
  const csrf = document.querySelector('meta[name="csrf"]').content;
  const $ = id => document.getElementById(id);
  async function post(url, body) {
    const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF': csrf },
      body: JSON.stringify(body), credentials: 'same-origin' });
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(data.error || 'Error ' + r.status);
    return data;
  }
  async function get(url) {
    const r = await fetch(url, { credentials: 'same-origin' });
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(data.error || 'Error ' + r.status);
    return data;
  }
  function msg(el, texto, tipo) { el.className = 'alert mt-3 mb-0 alert-' + tipo; el.textContent = texto; el.hidden = false; }
  async function copiar(texto) {
    try { await navigator.clipboard.writeText(texto); return true; } catch (e) {
      const t = document.createElement('textarea'); t.value = texto; document.body.appendChild(t); t.select();
      const ok = document.execCommand('copy'); t.remove(); return ok;
    }
  }

  // ---------- Voz ----------
  let voz = null;
  function elegirVoz() {
    const vs = ('speechSynthesis' in window) ? speechSynthesis.getVoices() : [];
    voz = vs.find(v => v.lang === 'en-US' && /natural|online/i.test(v.name)) || vs.find(v => v.lang === 'en-US') ||
          vs.find(v => v.lang && v.lang.startsWith('en')) || null;
  }
  if ('speechSynthesis' in window) { elegirVoz(); speechSynthesis.onvoiceschanged = elegirVoz; }
  function hablar(texto, vel, alTerminar) {
    if (!('speechSynthesis' in window) || !texto) { if (alTerminar) alTerminar(); return; }
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(texto); u.lang = 'en-US'; u.rate = vel || 0.95; if (voz) u.voice = voz;
    if (alTerminar) u.onend = alTerminar;
    speechSynthesis.speak(u);
  }

  // Cronómetro de tiempo activo: se pausa tras 2 min sin actividad o con la pestaña oculta.
  function cronometro(el) {
    let seg = 0, ultimo = Date.now();
    ['keydown', 'mousedown', 'touchstart', 'scroll'].forEach(e => addEventListener(e, () => { ultimo = Date.now(); }, { passive: true }));
    setInterval(() => {
      if (document.hidden || Date.now() - ultimo > 120000) return;
      seg++;
      if (el) el.textContent = Math.floor(seg / 60) + ':' + String(seg % 60).padStart(2, '0');
    }, 1000);
    return () => seg;
  }

  // ===================== Lectura graduada =====================
  const lec = $('lectura');
  if (lec) {
    const segundos = cronometro(null);
    const texto = $('texto');
    // Cada palabra se vuelve tocable (sin tocar el HTML: se arma con nodos de texto).
    texto.querySelectorAll('p').forEach(p => {
      const partes = p.textContent.split(/([A-Za-z][A-Za-z'’-]*)/);
      p.textContent = '';
      partes.forEach((t, i) => {
        if (i % 2) { const s = document.createElement('span'); s.className = 'w'; s.textContent = t; p.appendChild(s); }
        else p.appendChild(document.createTextNode(t));
      });
    });
    let actual = null;
    texto.addEventListener('click', async e => {
      const s = e.target.closest('.w'); if (!s) return;
      texto.querySelectorAll('.w.sel').forEach(x => x.classList.remove('sel')); s.classList.add('sel');
      const w = s.textContent.replace(/’/g, "'");
      hablar(w, 0.85);
      try {
        const d = await get(lec.dataset.apiPalabra + '?w=' + encodeURIComponent(w));
        actual = d;
        $('diccVacio').hidden = true; $('diccInfo').hidden = false;
        $('dW').textContent = w; $('dIpa').textContent = d.ipa || '';
        $('dBase').textContent = d.encontrada && d.base.toLowerCase() !== w.toLowerCase() ? 'Forma de «' + d.base + '»' + (d.pos ? ' · ' + d.pos : '') :
                                 (d.pos ? d.pos + ' · ' + d.lvl : '');
        $('dTr').textContent = d.encontrada ? d.tr.join(' · ') : 'No está en el mazo.';
        $('dEstudiar').hidden = !(d.encontrada && d.estado === 'nueva');
        $('dEstado').textContent = d.encontrada && d.estado !== 'nueva' ? 'Ya está en tu repaso.' : '';
      } catch (err) { $('dTr').textContent = err.message; }
    });
    $('dSpeak').addEventListener('click', () => actual && hablar(actual.w, 0.85));
    $('dEstudiar').addEventListener('click', async () => {
      if (!actual) return;
      await post(lec.dataset.apiEstudiar, { id: actual.id }).catch(() => null);
      $('dEstudiar').hidden = true; $('dEstado').textContent = 'Agregada: aparecerá en tu próxima sesión de Vocabulario.';
    });
    $('bLeer').addEventListener('click', () => {
      if (speechSynthesis.speaking) { speechSynthesis.cancel(); return; }
      hablar([...texto.querySelectorAll('p')].map(p => p.textContent).join('\n'), 0.9);
    });
    $('preguntas').addEventListener('submit', async e => {
      e.preventDefault();
      const sets = [...e.target.querySelectorAll('fieldset')];
      if (sets.some(f => !f.querySelector('input:checked'))) { msg($('resultado'), 'Responde todas las preguntas.', 'warning'); return; }
      let ok = 0;
      sets.forEach(f => {
        const c = +f.dataset.correcta, elegida = +f.querySelector('input:checked').value;
        if (c === elegida) ok++;
        f.querySelectorAll('.form-check').forEach((fc, i) => {
          fc.classList.toggle('text-success', i === c); fc.classList.toggle('fw-semibold', i === c);
          fc.classList.toggle('text-danger', i === elegida && i !== c);
        });
        f.disabled = true;
      });
      e.target.querySelector('button').disabled = true;
      let extra = '';
      try {
        const r = await post(lec.dataset.apiFin, { id: lec.dataset.id, aciertos: ok, total: sets.length, segundos: segundos() });
        if (r.minutos) extra = ` Se sumaron ${r.minutos} min a Reading.`;
      } catch (err) { extra = ' (No se pudo guardar: ' + err.message + ')'; }
      msg($('resultado'), `${ok} de ${sets.length} correctas.${extra}`, ok === sets.length ? 'success' : 'info');
    });
  }

  // ===================== Shadowing =====================
  const sh = $('shadowing');
  if (sh) {
    const segundos = cronometro($('sTiempo'));
    let frases = [], i = 0, grabacion = null, rec = null, guardado = 0;
    const Reco = window.SpeechRecognition || window.webkitSpeechRecognition;
    function pintar() {
      const f = frases[i];
      if (!f) return;
      $('sCount').textContent = `Frase ${i + 1} de ${frases.length}`;
      const cont = $('sFrase'); cont.textContent = '';
      f.palabras.forEach(p => {
        const d = document.createElement('span'); d.className = 'shadow-w';
        const a = document.createElement('b'); a.textContent = p.t;
        const b = document.createElement('small'); b.textContent = p.ipa || '·';
        d.append(a, b); cont.appendChild(d);
      });
      $('sEs').textContent = f.es;
      if (grabacion) URL.revokeObjectURL(grabacion);
      grabacion = null; $('sMia').disabled = $('sAmbas').disabled = true; $('sReco').hidden = true; $('sErr').hidden = true;
    }
    async function cargar() {
      try {
        frases = (await get(sh.dataset.api + '?nivel=' + encodeURIComponent($('sNivel').value))).frases; i = 0;
        if (!frases.length) { $('sFrase').textContent = 'No hay frases para este nivel.'; return; }
        pintar();
      } catch (e) { $('sErr').textContent = e.message; $('sErr').hidden = false; }
    }
    $('sNivel').addEventListener('change', cargar);
    $('sOir').addEventListener('click', () => frases[i] && hablar(frases[i].en, 0.95));
    $('sLento').addEventListener('click', () => frases[i] && hablar(frases[i].en, 0.65));
    $('sPrev').addEventListener('click', () => { if (i > 0) { i--; pintar(); } });
    $('sNext').addEventListener('click', () => { if (i < frases.length - 1) { i++; pintar(); } else cargar(); });
    function reproducir(alTerminar) {
      if (!grabacion) return;
      const a = new Audio(grabacion); a.onended = alTerminar || null; a.play();
    }
    $('sMia').addEventListener('click', () => reproducir());
    $('sAmbas').addEventListener('click', () => frases[i] && hablar(frases[i].en, 0.95, () => setTimeout(() => reproducir(), 300)));

    function normal(s) { return s.toLowerCase().replace(/[’]/g, "'").replace(/[^a-z0-9' ]/g, ' ').split(/\s+/).filter(Boolean); }
    function comparar(dicho) {
      const modelo = normal(frases[i].en), oido = new Set(normal(dicho));
      const box = $('sReco'); box.textContent = '';
      const t = document.createElement('div'); t.className = 'mb-1'; t.textContent = 'Se entendió: «' + dicho + '»'; box.appendChild(t);
      let ok = 0;
      modelo.forEach(w => {
        const s = document.createElement('span'); s.textContent = w + ' ';
        if (oido.has(w)) { s.className = 'text-success fw-semibold'; ok++; } else s.className = 'text-danger text-decoration-line-through';
        box.appendChild(s);
      });
      const p = document.createElement('div'); p.className = 'mt-1';
      p.textContent = `${ok} de ${modelo.length} palabras reconocidas. Las tachadas no se entendieron: repítelas mirando su IPA.`;
      box.appendChild(p); box.hidden = false;
    }

    $('sGrabar').addEventListener('click', async () => {
      if (rec && rec.state === 'recording') { rec.stop(); return; }
      let stream;
      try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
      catch (e) { $('sErr').textContent = 'No se pudo usar el micrófono. Revisa que esté conectado y que diste permiso.'; $('sErr').hidden = false; return; }
      const trozos = [];
      rec = new MediaRecorder(stream);
      rec.ondataavailable = e => trozos.push(e.data);
      let reco = null;
      if (Reco) {
        try {
          reco = new Reco(); reco.lang = 'en-US'; reco.interimResults = false; reco.maxAlternatives = 1;
          reco.onresult = e => comparar(e.results[0][0].transcript);
          reco.onerror = () => {};
          reco.start();
        } catch (e) { reco = null; }
      }
      rec.onstop = () => {
        stream.getTracks().forEach(t => t.stop());
        if (reco) try { reco.stop(); } catch (e) { /* */ }
        if (grabacion) URL.revokeObjectURL(grabacion);
        grabacion = URL.createObjectURL(new Blob(trozos, { type: rec.mimeType || 'audio/webm' }));
        $('sMia').disabled = $('sAmbas').disabled = false;
        $('sGrabar').innerHTML = '<i class="bi bi-record-circle"></i> Grabarme';
        $('sGrabar').classList.replace('btn-outline-danger', 'btn-danger');
      };
      rec.start();
      $('sGrabar').innerHTML = '<i class="bi bi-stop-fill"></i> Detener';
      $('sGrabar').classList.replace('btn-danger', 'btn-outline-danger');
      setTimeout(() => { if (rec.state === 'recording') rec.stop(); }, 20000);
    });

    async function guardar() {
      const s = segundos() - guardado;
      if (s < 30) return null;
      guardado += s;
      return post(sh.dataset.apiMin, { habilidad: 'speaking', segundos: s }).catch(() => null);
    }
    $('sFin').addEventListener('click', async () => {
      const r = await guardar();
      $('sErr').className = 'alert alert-success small';
      $('sErr').textContent = r && r.minutos ? `Se sumaron ${r.minutos} min a Speaking.` :
        (r ? 'Tu Pomodoro ya está contando este tiempo.' : 'Todavía no hay tiempo suficiente para guardar (mínimo 30 s).');
      $('sErr').hidden = false;
    });
    addEventListener('pagehide', () => {
      const s = segundos() - guardado;
      if (s >= 30) fetch(sh.dataset.apiMin, { method: 'POST', keepalive: true, credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-CSRF': csrf }, body: JSON.stringify({ habilidad: 'speaking', segundos: s }) });
    });
    cargar();
  }

  // ===================== Escritura =====================
  const es = $('escritura');
  if (es) {
    const segundos = cronometro($('eTiempo'));
    const cfg = JSON.parse($('temas').textContent);
    const txt = $('eTexto');
    try { txt.value = localStorage.getItem('taap_borrador') || ''; } catch (e) { /* */ }
    function temas() {
      const nv = $('eNivel').value, sel = $('eTema'); sel.textContent = '';
      (cfg.temas[nv] || []).concat(['Free writing: any topic you like.']).forEach(t => {
        const o = document.createElement('option'); o.textContent = t; sel.appendChild(o);
      });
      $('eMeta').textContent = cfg.meta[nv] || 100;
    }
    function contar() {
      $('ePalabras').textContent = (txt.value.match(/[A-Za-z0-9']+/g) || []).length;
      try { localStorage.setItem('taap_borrador', txt.value); } catch (e) { /* */ }
    }
    $('eNivel').addEventListener('change', temas); txt.addEventListener('input', contar);
    temas(); contar();
    const cuerpo = accion => ({ accion, texto: txt.value, tema: $('eTema').value, nivel: $('eNivel').value, segundos: segundos() });
    async function enviar(accion) {
      const botones = es.querySelectorAll('button'); botones.forEach(b => b.disabled = true);
      if (accion === 'corregir') msg($('eMsg'), 'Corrigiendo tu texto… puede tardar hasta un minuto.', 'info');
      try {
        const r = await post(es.dataset.api, cuerpo(accion));
        try { localStorage.removeItem('taap_borrador'); } catch (e) { /* */ }
        if (r.error_ia) { msg($('eMsg'), 'Tu texto se guardó, pero no se pudo corregir: ' + r.error_ia, 'warning');
          setTimeout(() => { location.href = r.url; }, 4000); return; }
        location.href = r.url;
      } catch (e) {
        msg($('eMsg'), e.message, 'danger');
        botones.forEach(b => b.disabled = false);
      }
    }
    if ($('eCorregir')) $('eCorregir').addEventListener('click', () => enviar('corregir'));
    $('eGuardar').addEventListener('click', () => enviar('guardar'));
    $('eCopiar').addEventListener('click', async () => {
      const r = await post(es.dataset.api, cuerpo('copiar')).catch(e => ({ error: e.message }));
      if (r.prompt && await copiar(r.prompt)) msg($('eMsg'), 'Copiado. Pégalo en cualquier asistente de IA. Luego pulsa «Solo guardar» para conservar tu texto.', 'success');
      else msg($('eMsg'), r.error || 'No se pudo copiar.', 'danger');
    });
  }

  const ed = $('escrito');
  if (ed && $('eMsg')) {
    const b = $('eRecorregir');
    if (b) b.addEventListener('click', async () => {
      b.disabled = true; msg($('eMsg'), 'Corrigiendo tu texto… puede tardar hasta un minuto.', 'info');
      try {
        const r = await post(ed.dataset.api, { accion: 'corregir', id: +ed.dataset.id });
        if (r.error_ia) { msg($('eMsg'), r.error_ia, 'warning'); b.disabled = false; } else location.reload();
      } catch (e) { msg($('eMsg'), e.message, 'danger'); b.disabled = false; }
    });
    $('eCopiarGuardado').addEventListener('click', async () => {
      msg($('eMsg'), await copiar($('eCopiarTxt').value) ? 'Copiado. Pégalo en cualquier asistente de IA.' : 'No se pudo copiar.', 'success');
    });
  }

  // ===================== Test de ubicación =====================
  const tn = $('testNivel');
  if (tn) {
    let datos = null;
    const NIVELES = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2'];
    get(tn.dataset.api).then(d => {
      datos = d;
      d.vocab.forEach((v, k) => {
        const fila = document.createElement('div'); fila.className = 'test-palabra';
        const w = document.createElement('span'); w.textContent = v.w;
        const g = document.createElement('div'); g.className = 'btn-group btn-group-sm';
        ['Sí', 'No'].forEach((t, j) => {
          const id = `v${k}_${j}`;
          const inp = document.createElement('input'); inp.type = 'radio'; inp.className = 'btn-check'; inp.name = 'v' + k; inp.id = id; inp.value = j ? '0' : '1';
          const lab = document.createElement('label'); lab.className = 'btn btn-outline-secondary'; lab.htmlFor = id; lab.textContent = t;
          g.append(inp, lab);
        });
        fila.append(w, g); $('tPalabras').appendChild(fila);
      });
      d.gramatica.forEach((q, k) => {
        const f = document.createElement('fieldset'); f.className = 'mb-3';
        const l = document.createElement('legend'); l.className = 'fs-6 fw-semibold'; l.lang = 'en'; l.textContent = (k + 1) + '. ' + q.q;
        f.appendChild(l);
        q.opciones.forEach((o, j) => {
          const c = document.createElement('div'); c.className = 'form-check form-check-inline';
          const inp = document.createElement('input'); inp.className = 'form-check-input'; inp.type = 'radio'; inp.name = 'g' + k; inp.id = `g${k}_${j}`; inp.value = o;
          const lab = document.createElement('label'); lab.className = 'form-check-label'; lab.htmlFor = inp.id; lab.lang = 'en'; lab.textContent = o;
          c.append(inp, lab); f.appendChild(c);
        });
        $('tGram').appendChild(f);
      });
    }).catch(e => { $('tPalabras').textContent = e.message; });

    $('tSiguiente').addEventListener('click', () => {
      const faltan = datos.vocab.filter((_, k) => !document.querySelector(`input[name="v${k}"]:checked`)).length;
      if (faltan && !confirm(`Te faltan ${faltan} palabras. Las que dejes sin marcar cuentan como «No». ¿Continuar?`)) return;
      $('tParte1').hidden = true; $('tParte2').hidden = false; scrollTo(0, 0);
    });
    $('tTerminar').addEventListener('click', async () => {
      const vocab = datos.vocab.map((v, k) => ({ nivel: v.nivel, si: (document.querySelector(`input[name="v${k}"]:checked`) || {}).value === '1' }));
      const gramatica = datos.gramatica.map((q, k) => ({ i: q.i, respuesta: (document.querySelector(`input[name="g${k}"]:checked`) || {}).value || '' }));
      $('tTerminar').disabled = true;
      try {
        const r = await post(tn.dataset.apiEval, { vocab, gramatica });
        $('tNivel').textContent = r.nivel; $('tNivelInput').value = r.nivel;
        $('tMazoNivel').textContent = NIVELES[Math.max(0, NIVELES.indexOf(r.nivel) - 1)];
        if (r.aviso) { $('tAviso').textContent = r.aviso; $('tAviso').hidden = false; }
        r.detalle.forEach(d => {
          const tr = document.createElement('tr');
          [d.nivel, d.vocab + ' %', d.gramatica + ' %', d.total + ' %'].forEach(x => { const td = document.createElement('td'); td.textContent = x; tr.appendChild(td); });
          if (d.nivel === r.nivel) tr.className = 'table-primary';
          $('tDetalle').appendChild(tr);
        });
        $('tParte2').hidden = true; $('tResultado').hidden = false; scrollTo(0, 0);
      } catch (e) { alert(e.message); $('tTerminar').disabled = false; }
    });
  }
})();

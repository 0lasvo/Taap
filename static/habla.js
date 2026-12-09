// Pronunciación (pares mínimos) y Conversación (preguntas, grabación y tiempo de Speaking).
(() => {
  const $ = id => document.getElementById(id);
  const csrf = (document.querySelector('meta[name="csrf"]') || {}).content;
  const decir = (t, mult) => window.TaapVoz && TaapVoz.hablar(t, mult || 1);
  const mezclar = a => { a = [...a]; for (let k = a.length - 1; k > 0; k--) { const j = Math.floor(Math.random() * (k + 1)); [a[k], a[j]] = [a[j], a[k]]; } return a; };
  document.querySelectorAll('[data-decir]').forEach(b => b.addEventListener('click', () => decir(b.dataset.decir)));

  // Tiempo activo (se pausa con la pestaña oculta o tras 90 s sin tocar nada) y guardado al salir.
  function cronometro(el, apiMin, habilidad) {
    let seg = 0, guardado = 0, ultima = Date.now();
    ['keydown', 'mousedown', 'touchstart'].forEach(e => addEventListener(e, () => { ultima = Date.now(); }, { passive: true }));
    setInterval(() => {
      if (!document.hidden && Date.now() - ultima < 90000) seg++;
      if (el) el.textContent = `${Math.floor(seg / 60)}:${String(seg % 60).padStart(2, '0')}`;
    }, 1000);
    const enviar = (keepalive) => {
      const s = seg - guardado;
      if (s < 30) return Promise.resolve(null);
      guardado += s;
      return fetch(apiMin, { method: 'POST', keepalive, credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'X-CSRF': csrf },
        body: JSON.stringify({ habilidad, segundos: s }) }).then(r => r.json()).catch(() => null);
    };
    addEventListener('pagehide', () => enviar(true));
    return { guardar: () => enviar(false) };
  }

  // ===================== Pronunciación =====================
  const pr = $('pronun');
  if (pr) {
    cronometro(null, pr.dataset.apiMin, 'listening');
    const PARES = JSON.parse($('pares').textContent);
    document.querySelectorAll('[data-par]').forEach(b => b.addEventListener('click', () => {
      const [a, c] = b.dataset.par.split('|');
      decir(`${a}. ${c}. ${a}. ${c}.`, 0.85);
    }));
    let rondas = [], i = 0, ok = 0, respondida = false;
    function empezar() {
      rondas = Array.from({ length: 10 }, () => { const p = PARES[Math.floor(Math.random() * PARES.length)]; return { par: p, k: Math.random() < 0.5 ? 0 : 1 }; });
      i = ok = 0;
      $('pjInicio').hidden = true; $('pjFin').hidden = true; $('pjJuego').hidden = false;
      mostrar();
    }
    function mostrar() {
      const r = rondas[i]; respondida = false;
      $('pjCount').textContent = `Ronda ${i + 1} de ${rondas.length}`;
      $('pjFb').hidden = true;
      const ops = $('pjOpciones'); ops.replaceChildren();
      r.par.forEach((w, k) => {
        const b = document.createElement('button'); b.type = 'button'; b.className = 'opcion justify-content-center'; b.lang = 'en';
        const s = document.createElement('span'); s.className = 'txt text-center'; s.textContent = w; b.append(s);
        b.addEventListener('click', () => elegir(k)); ops.append(b);
      });
      setTimeout(() => decir(r.par[r.k]), 250);
    }
    function elegir(k) {
      if (respondida) return;
      respondida = true;
      const r = rondas[i], bien = k === r.k;
      if (bien) ok++;
      [...$('pjOpciones').children].forEach((b, j) => { b.disabled = true; b.classList.toggle('ok', j === r.k); b.classList.toggle('bad', j === k && !bien); });
      const fb = $('pjFb'); fb.hidden = false; fb.className = 'alert mt-3 mb-0 ' + (bien ? 'alert-success' : 'alert-danger');
      fb.textContent = bien ? '¡Correcto!' : `Era «${r.par[r.k]}». Escucha las dos otra vez y fíjate en la diferencia.`;
      if (!bien) setTimeout(() => decir(`${r.par[0]}. ${r.par[1]}.`, 0.85), 400);
      setTimeout(() => { i++; if (i >= rondas.length) fin(); else mostrar(); }, bien ? 900 : 2600);
    }
    function fin() {
      $('pjJuego').hidden = true; $('pjFin').hidden = false;
      const pct = Math.round(ok / rondas.length * 100);
      $('pjPct').textContent = pct + ' %';
      $('pjMsg').textContent = pct >= 90 ? '¡Tu oído ya distingue este sonido! Prueba con otro contraste o con la voz difícil.'
        : pct >= 70 ? 'Vas bien. Repite el ejercicio mañana: el oído mejora con práctica corta y frecuente.'
        : 'Normal al principio: escucha la tabla de pares varias veces, repítelos en voz alta y vuelve a intentarlo.';
    }
    $('pjEmpezar').addEventListener('click', empezar);
    $('pjRepetir').addEventListener('click', empezar);
    $('pjOtraVez').addEventListener('click', () => rondas[i] && decir(rondas[i].par[rondas[i].k]));
  }

  // ===================== Conversación =====================
  const cv = $('conversa');
  if (cv) {
    const crono = cronometro($('cvTiempo'), cv.dataset.apiMin, 'speaking');
    const PREG = JSON.parse($('preguntas').textContent);
    const Reco = window.SpeechRecognition || window.webkitSpeechRecognition;
    let i = 0, rec = null, grabacion = null, audio = null;
    function mostrar() {
      $('cvCount').textContent = `Pregunta ${i + 1} de ${PREG.length}`;
      $('cvPregunta').textContent = PREG[i];
      $('cvAnt').disabled = i === 0; $('cvSig').disabled = i === PREG.length - 1;
      $('cvTexto').hidden = true; $('cvMia').disabled = true;
      if (grabacion) { URL.revokeObjectURL(grabacion); grabacion = null; }
      setTimeout(() => decir(PREG[i]), 200);
    }
    $('cvOir').addEventListener('click', () => decir(PREG[i]));
    $('cvAnt').addEventListener('click', () => { if (i > 0) { i--; mostrar(); } });
    $('cvSig').addEventListener('click', () => { if (i < PREG.length - 1) { i++; mostrar(); } });
    $('cvMia').addEventListener('click', () => { if (grabacion) { if (audio) audio.pause(); audio = new Audio(grabacion); audio.play(); } });
    $('cvGrabar').addEventListener('click', async () => {
      if (rec && rec.state === 'recording') { rec.stop(); return; }
      let stream;
      try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
      catch (e) { $('cvErr').textContent = 'No se pudo usar el micrófono. Revisa que esté conectado y que diste permiso.'; $('cvErr').hidden = false; return; }
      $('cvErr').hidden = true;
      const trozos = [];
      rec = new MediaRecorder(stream);
      rec.ondataavailable = e => trozos.push(e.data);
      let reco = null, dicho = [];
      if (Reco) {
        try {
          reco = new Reco(); reco.lang = 'en-US'; reco.continuous = true; reco.interimResults = false;
          reco.onresult = e => { for (let k = e.resultIndex; k < e.results.length; k++) if (e.results[k].isFinal) dicho.push(e.results[k][0].transcript); };
          reco.onerror = () => {};
          reco.start();
        } catch (e) { reco = null; }
      }
      rec.onstop = () => {
        stream.getTracks().forEach(t => t.stop());
        if (reco) try { reco.stop(); } catch (e) { /* */ }
        grabacion = URL.createObjectURL(new Blob(trozos, { type: rec.mimeType || 'audio/webm' }));
        $('cvMia').disabled = false;
        $('cvGrabar').innerHTML = '<i class="bi bi-record-circle"></i> Grabar mi respuesta';
        $('cvGrabar').classList.replace('btn-outline-danger', 'btn-danger');
        setTimeout(() => {
          if (dicho.length) {
            const txt = dicho.join(' ').trim(), n = txt.split(/\s+/).length;
            $('cvTexto').textContent = `Se entendió (${n} palabras): «${txt}». Si algo salió distinto de lo que quisiste decir, revisa esa pronunciación.`;
            $('cvTexto').hidden = false;
          }
        }, 600);
      };
      rec.start();
      $('cvGrabar').innerHTML = '<i class="bi bi-stop-fill"></i> Detener';
      $('cvGrabar').classList.replace('btn-danger', 'btn-outline-danger');
      setTimeout(() => { if (rec && rec.state === 'recording') rec.stop(); }, 120000);
    });
    $('cvFin').addEventListener('click', async () => {
      const r = await crono.guardar();
      $('cvErr').className = 'alert alert-success small';
      $('cvErr').textContent = r && r.minutos ? `Se sumaron ${r.minutos} min a Speaking.` :
        (r ? 'Tu Pomodoro ya está contando este tiempo.' : 'Todavía no hay tiempo suficiente para guardar (mínimo 30 s).');
      $('cvErr').hidden = false;
    });
    mostrar();
  }
})();

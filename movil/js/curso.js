// Gramática (lecciones + ejercicios) y Comprensión auditiva (diálogos con una voz por personaje) en el iPhone.
// Misma lógica que static/gramatica.js y static/escucha.js de la versión de escritorio.
import * as D from './datos.js';
import * as V from './voz.js';

// Reemplaza el contenido omitiendo null/undefined/false (replaceChildren los mostraría como texto)
const poner = (el, ...xs) => el.replaceChildren(...xs.flat().filter(x => x != null && x !== false));


const NIVELES = D.NIVELES;
const APROBADA = 80;
let ctx = { toast: () => {}, autoSync: () => {} };
export function iniciar(c) { ctx = { ...ctx, ...c }; }

// Crea elementos: h('div', {class: 'x', onclick: fn}, 'texto', hijo…)
function h(tag, attrs, ...hijos) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'class') e.className = v;
    else e.setAttribute(k, v === true ? '' : v);
  }
  for (const x of hijos.flat()) if (x != null && x !== false) e.append(x instanceof Node ? x : document.createTextNode(String(x)));
  return e;
}
const mezclar = a => { a = [...a]; for (let k = a.length - 1; k > 0; k--) { const j = Math.floor(Math.random() * (k + 1)); [a[k], a[j]] = [a[j], a[k]]; } return a; };
function tabsNivel(actual, alElegir) {
  return h('div', { class: 'segmentado niveles-tab' }, NIVELES.map(n => h('button', { type: 'button', class: n === actual ? 'activa' : '', onclick: () => alElegir(n) }, n)));
}
// Tiempo activo: cuenta mientras la app está visible y has tocado algo en los últimos 90 s
function cronometro() {
  const c = { seg: 0, ultima: Date.now() };
  const toque = () => { c.ultima = Date.now(); };
  ['touchstart', 'click', 'keydown'].forEach(ev => addEventListener(ev, toque, { passive: true }));
  c.t = setInterval(() => { if (!document.hidden && (c.activo || Date.now() - c.ultima < 90000)) c.seg++; }, 1000);
  c.parar = () => { clearInterval(c.t); ['touchstart', 'click', 'keydown'].forEach(ev => removeEventListener(ev, toque)); return c.seg; };
  return c;
}

// ================================================================= Gramática
let nivelG = null;
export async function mostrarGramatica(raiz) {
  poner(raiz, h('p', { class: 'cargando' }, 'Cargando el curso…'));
  let datos;
  try { datos = await D.cargarContenido(); } catch (e) { poner(raiz, h('p', { class: 'aviso coral' }, 'No se pudo cargar el curso: ' + e.message)); return; }
  const av = D.avanceGramatica(), ls = datos.gramatica;
  nivelG = nivelG || (NIVELES.includes(D.config().nivel_inicio) ? D.config().nivel_inicio : 'A1');
  const sugerida = ls.find(l => NIVELES.indexOf(l.nivel) >= NIVELES.indexOf(nivelG) && !(av[l.id] && av[l.id].mejor >= APROBADA));
  const delNivel = ls.filter(l => l.nivel === nivelG);
  const dominadas = delNivel.filter(l => av[l.id] && av[l.id].mejor >= APROBADA).length;
  poner(raiz, 
    h('h1', null, 'Gramática'),
    h('p', { class: 'sub' }, 'Curso de A1 a C2: la regla en español, ejemplos con audio, errores típicos y ejercicios que se corrigen solos.'),
    sugerida && h('button', { class: 'btn btn-rosa btn-grande', type: 'button', onclick: () => abrirLeccion(raiz, sugerida, ls) }, `▶ Seguir: ${sugerida.nivel} · ${sugerida.titulo}`),
    h('h2', null, 'Lecciones'),
    tabsNivel(nivelG, n => { nivelG = n; mostrarGramatica(raiz); }),
    h('p', { class: 'nota' }, `${dominadas} de ${delNivel.length} dominadas en ${nivelG} (con ${APROBADA} % o más).`),
    h('div', { class: 'lista-items' }, delNivel.map((l, i) => {
      const a = av[l.id];
      return h('button', { class: 'item', type: 'button', onclick: () => abrirLeccion(raiz, l, ls) },
        h('span', { class: 'item-num' }, i + 1),
        h('span', { class: 'item-txt' }, h('b', null, l.titulo), h('small', null, l.resumen)),
        a ? h('span', { class: 'badge ' + (a.mejor >= APROBADA ? 'verde' : 'amarillo') }, `${a.mejor}%`) : null);
    })));
}

function abrirLeccion(raiz, l, todas) {
  scrollTo(0, 0);
  const a = D.avanceGramatica()[l.id];
  const practica = h('div', { class: 'tarjeta', id: 'gPractica' });
  poner(raiz, 
    h('button', { class: 'btn btn-chico', type: 'button', onclick: () => { V.callar(); mostrarGramatica(raiz); } }, '← Curso'),
    h('h1', null, l.titulo),
    h('p', { class: 'sub' }, h('span', { class: 'badge' }, l.nivel), ' ', l.resumen, a ? ` · tu mejor: ${a.mejor} %` : ''),
    h('div', { class: 'tarjeta' }, h('h2', null, 'La regla'), h('ul', { class: 'explica' }, l.explicacion.map(p => h('li', null, p))),
      l.tabla && h('div', { class: 'tabla-scroll' }, h('table', { class: 'tabla' },
        h('thead', null, h('tr', null, l.tabla.cab.map(c => h('th', null, c)))),
        h('tbody', null, l.tabla.filas.map(f => h('tr', null, f.map(c => h('td', { lang: 'en' }, c)))))))),
    h('div', { class: 'tarjeta' }, h('h2', null, 'Ejemplos'), h('ul', { class: 'ejemplos' }, l.ejemplos.map(([en, es]) =>
      h('li', null, h('div', { class: 'en' }, h('button', { class: 'ej-play', type: 'button', onclick: () => V.hablar(en) }, '🔊'), h('span', { lang: 'en' }, en)), h('div', { class: 'es' }, es))))),
    h('div', { class: 'tarjeta' }, h('h2', null, 'Errores típicos'),
      h('ul', { class: 'errores' }, l.errores.map(([mal, bien]) => h('li', null, h('s', null, mal), h('b', null, '✓ ' + bien)))),
      h('div', { class: 'aviso amarillo' }, '💡 ' + l.truco)),
    practica);
  inicioPractica(practica, l, todas);
}

// ---- Normalización de respuestas escritas (contracciones y formas largas valen igual)
const CONTR = { "n't": [' not'], "'m": [' am'], "'re": [' are'], "'ve": [' have'], "'ll": [' will'], "'d": [' would', ' had'], "'s": [' is', ' has'] };
const ESPECIALES = { "won't": 'will not', "can't": 'cannot', "shan't": 'shall not', "ain't": 'am not' };
const limpiar = t => t.toLowerCase().replace(/[’‘`´]/g, "'").replace(/[.!?¿¡,;:"«»]/g, ' ').replace(/\s+/g, ' ').trim().replace(/\bcan not\b/g, 'cannot');
function variantes(t) {
  let vs = [limpiar(t).replace(/\b(won't|can't|shan't|ain't)\b/g, m => ESPECIALES[m])];
  for (const [c, largos] of Object.entries(CONTR)) {
    const re = c === "n't" ? /(\w)n't\b/ : new RegExp(`(\\w)${c}\\b`);
    const out = [];
    for (const v of vs) { if (!re.test(v)) { out.push(v); continue; } largos.forEach(l => out.push(v.replace(new RegExp(re.source, 'g'), `$1${l}`))); out.push(v); }
    vs = out;
  }
  return new Set(vs.map(v => v.replace(/\bcannot\b/g, 'can not').replace(/\s+/g, ' ').trim()));
}
const coincide = (resp, acept) => { const r = variantes(resp); return acept.some(a => [...variantes(a)].some(v => r.has(v))); };

function inicioPractica(box, l) {
  poner(box, h('h2', null, 'Practica'), h('p', { class: 'sub' }, `${l.ejercicios.length} ejercicios: elegir, escribir lo que falta y ordenar frases.`),
    h('button', { class: 'btn btn-rosa btn-grande', type: 'button', onclick: () => ejercicios(box, l) }, '▶ Empezar ejercicios'));
}

function ejercicios(box, l) {
  const lista = mezclar(l.ejercicios).map(e => {
    if (e.t !== 'opcion') return e;
    const orden = mezclar(e.o.map((t, k) => ({ t, k })));
    return { ...e, o: orden.map(x => x.t), r: orden.findIndex(x => x.k === e.r) };
  });
  const crono = cronometro();
  let i = 0, aciertos = 0; const fallos = [];
  const TIPO = { opcion: 'Elige la correcta', escribir: 'Escribe lo que falta', ordenar: 'Ordena la frase en inglés' };
  const fraseCompleta = e => {
    if (e.t === 'ordenar') return e.r;
    const r = e.t === 'opcion' ? e.o[e.r] : e.r[0];
    if (!e.p.includes('___') || /choose|which sentence|ordena/i.test(e.p)) return null;
    return e.p.replace(/\([^)]*\)/g, '').replace(/→.*$/, '').replace('___', r).replace(/___/g, '').replace(/\s+/g, ' ').trim();
  };
  function mostrar() {
    const e = lista[i];
    const prog = h('div', { class: 'barra-prog' }, h('div', { class: 'relleno', style: `width:${i / lista.length * 100}%` }));
    const fb = h('div', { hidden: true });
    let respondido = false;
    const responder = (ok, detalle) => {
      respondido = true; if (ok) aciertos++; else fallos.push(e);
      const frase = fraseCompleta(e);
      poner(fb, h('div', { class: 'aviso ' + (ok ? 'verde' : 'coral') }, h('b', null, (ok ? '¡Correcto! ' : 'No. ') + (detalle || '')),
        e.x && h('div', { class: 'nota-fb' }, e.x),
        frase && h('div', { class: 'nota-fb' }, h('button', { class: 'ej-play', type: 'button', onclick: () => V.hablar(frase) }, '🔊'), ' ', h('span', { lang: 'en' }, frase))),
        h('button', { class: 'btn btn-rosa btn-grande', type: 'button', onclick: () => { i++; if (i >= lista.length) fin(); else mostrar(); } }, i + 1 < lista.length ? 'Siguiente' : 'Ver resultado'));
      fb.hidden = false;
    };
    let cuerpo;
    if (e.t === 'opcion') {
      cuerpo = h('div', { class: 'lista-op' }, e.o.map((t, k) => h('button', { class: 'op', type: 'button', lang: 'en', onclick: ev => {
        if (respondido) return;
        [...ev.currentTarget.parentNode.children].forEach((b, j) => { b.disabled = true; b.classList.toggle('ok', j === e.r); b.classList.toggle('bad', j === k && k !== e.r); });
        responder(k === e.r, k === e.r ? '' : `La respuesta es «${e.o[e.r]}».`);
      } }, t)));
    } else if (e.t === 'escribir') {
      const inp = h('input', { lang: 'en', autocapitalize: 'off', autocorrect: 'off', spellcheck: 'false', placeholder: 'Escribe la respuesta…' });
      cuerpo = h('form', { class: 'fila', onsubmit: ev => {
        ev.preventDefault(); if (respondido || !inp.value.trim()) return;
        const ok = coincide(inp.value, e.r); inp.disabled = true;
        responder(ok, ok ? '' : `Escribiste «${inp.value.trim()}»; la respuesta es «${e.r[0]}».`);
      } }, inp, h('button', { class: 'btn btn-rosa', type: 'submit' }, 'OK'));
      setTimeout(() => inp.focus(), 80);
    } else {
      const palabras = e.r.split(/\s+/); let orden = mezclar(palabras.map((w, k) => ({ w, k })));
      if (orden.every((x, k) => x.k === k) && palabras.length > 1) orden = orden.reverse();
      const elegidas = [], frase = h('div', { class: 'ordenar-frase' }), fichas = h('div', { class: 'ordenar-fichas' });
      const pintar = () => poner(frase, ...(elegidas.length ? elegidas.map(b => h('span', { class: 'ficha-puesta' }, b.textContent)) : [h('span', { class: 'nota' }, 'Toca las palabras en orden…')]));
      orden.forEach(x => fichas.append(h('button', { class: 'ficha', type: 'button', lang: 'en', onclick: ev => { const b = ev.currentTarget; if (respondido || b.disabled) return; b.disabled = true; elegidas.push(b); pintar(); } }, x.w)));
      pintar();
      cuerpo = h('div', null, frase, fichas, h('div', { class: 'fila' },
        h('button', { class: 'btn btn-chico', type: 'button', onclick: () => { if (respondido) return; const b = elegidas.pop(); if (b) b.disabled = false; pintar(); } }, '↶ Quitar'),
        h('button', { class: 'btn btn-chico btn-rosa', type: 'button', onclick: () => {
          if (respondido || !elegidas.length) return;
          const ok = limpiar(elegidas.map(b => b.textContent).join(' ')) === limpiar(e.r);
          frase.classList.add(ok ? 'ok' : 'bad'); fichas.querySelectorAll('button').forEach(b => { b.disabled = true; });
          responder(ok, ok ? '' : `El orden correcto es: «${e.r}».`);
        } }, 'Comprobar')));
    }
    poner(box, h('div', { class: 'estudio-top' }, prog, h('span', { class: 'num' }, `${i + 1}/${lista.length}`)),
      h('span', { class: 'badge' }, TIPO[e.t]), h('div', { class: 'prompt-g', lang: e.t === 'ordenar' ? 'es' : 'en' }, e.p), cuerpo, fb);
  }
  function fin() {
    const seg = crono.parar(), pct = Math.round(aciertos / lista.length * 100);
    const min = D.guardarGramatica(l.id, aciertos, lista.length, seg);
    poner(box, h('div', { class: 'centro' }, h('div', { class: 'grande' }, pct + ' %'),
      h('p', null, pct === 100 ? '¡Perfecto! 🏆' : pct >= APROBADA ? '¡Lección dominada! 💪' : 'Repásala y vuelve a intentarlo 📚'),
      min ? h('p', { class: 'nota' }, `Se sumaron ${min} min a Gramática.`) : null),
      fallos.length ? h('div', null, h('div', { class: 'et' }, 'Para repasar'), h('ul', { class: 'repaso' }, fallos.map(e =>
        h('li', null, h('span', { class: 'nota' }, e.p), h('b', { lang: 'en' }, '→ ' + (e.t === 'opcion' ? e.o[e.r] : e.t === 'escribir' ? e.r[0] : e.r)))))) : null,
      h('button', { class: 'btn btn-grande', type: 'button', onclick: () => ejercicios(box, l) }, '↻ Repetir'));
    ctx.autoSync();
  }
  mostrar();
}

// ================================================================= Comprensión auditiva
let nivelE = null;
export async function mostrarEscucha(raiz) {
  V.callar();
  poner(raiz, h('p', { class: 'cargando' }, 'Cargando los audios…'));
  let datos;
  try { datos = await D.cargarContenido(); } catch (e) { poner(raiz, h('p', { class: 'aviso coral' }, 'No se pudieron cargar: ' + e.message)); return; }
  const av = D.avanceEscucha();
  nivelE = nivelE || (NIVELES.includes(D.config().nivel_inicio) ? D.config().nivel_inicio : 'A1');
  const xs = datos.escucha.filter(a => a.nivel === nivelE);
  poner(raiz, 
    h('h1', null, 'Comprensión auditiva'),
    h('p', { class: 'sub' }, 'Diálogos y noticias de la vida real, con una voz por personaje. Escucha sin leer, responde y después revisa la transcripción.'),
    tabsNivel(nivelE, n => { nivelE = n; mostrarEscucha(raiz); }),
    h('div', { class: 'lista-items' }, xs.map(a => {
      const r = av[a.id];
      return h('button', { class: 'item', type: 'button', onclick: () => abrirAudio(raiz, a) },
        h('span', { class: 'item-num' }, '🎧'), h('span', { class: 'item-txt' }, h('b', null, a.titulo), h('small', null, a.contexto)),
        r ? h('span', { class: 'badge ' + (r.mejor >= 75 ? 'verde' : 'amarillo') }, `${r.mejor}%`) : null);
    })));
}

function abrirAudio(raiz, a) {
  scrollTo(0, 0);
  const crono = cronometro();
  let escuchas = 0, turno = 0, vioTexto = false, terminado = false;
  const veces = h('span', { class: 'num' }, '0 escuchas');
  const lineas = a.lineas.map(([hb, t], k) => h('li', { 'data-k': k }, h('button', { class: 'ej-play', type: 'button', onclick: () => { parar(); V.hablar(t, 1, null, V.nivel(), hb, a.id); } }, '🔊'),
    a.hablantes.length > 1 ? h('b', { class: 'quien q' + hb }, a.hablantes[hb] + ': ') : null, h('span', { lang: 'en' }, t)));
  const texto = h('ol', { class: 'transcripcion', hidden: true }, lineas);
  const bPlay = h('button', { class: 'btn btn-rosa', type: 'button', onclick: () => reproducir(1) }, '▶ Escuchar');
  const bLento = h('button', { class: 'btn', type: 'button', onclick: () => reproducir(0.8) }, '🐢 Lento');
  const bParar = h('button', { class: 'btn', type: 'button', disabled: true, onclick: () => parar() }, '■');
  const marcar = k => lineas.forEach((li, j) => li.classList.toggle('sonando', j === k));
  function parar() { turno++; crono.activo = false; V.callar(); marcar(-1); bParar.disabled = true; bPlay.disabled = bLento.disabled = false; }
  function reproducir(mult) {
    parar(); const mio = ++turno; escuchas++; crono.activo = true;
    veces.textContent = `${escuchas} ${escuchas === 1 ? 'escucha' : 'escuchas'}`;
    bParar.disabled = false; bPlay.disabled = bLento.disabled = true;
    const decir = k => {
      if (mio !== turno) return;
      if (k >= a.lineas.length) { parar(); return; }
      marcar(k); const [hb, t] = a.lineas[k];
      V.hablar(t, mult, () => setTimeout(() => decir(k + 1), a.lineas[k + 1] && a.lineas[k + 1][0] !== hb ? 350 : 150), V.nivel(), hb, a.id);
    };
    decir(0);
  }
  const verTexto = h('button', { class: 'btn btn-chico', type: 'button', onclick: () => { texto.hidden = !texto.hidden; if (!texto.hidden) vioTexto = true; verTexto.textContent = texto.hidden ? 'Mostrar' : 'Ocultar'; } }, 'Mostrar');
  const res = h('div', { hidden: true });
  const preguntas = a.preguntas.map((p, qi) => {
    const grupo = h('div', { class: 'lista-op' }, p.o.map((o, k) => h('button', { class: 'op', type: 'button', onclick: ev => {
      if (terminado) return; [...ev.currentTarget.parentNode.children].forEach(b => b.classList.remove('sel')); ev.currentTarget.classList.add('sel'); grupo.dataset.el = k;
    } }, o)));
    grupo.dataset.r = p.r;
    return h('div', { class: 'pregunta' }, h('b', null, `${qi + 1}. ${p.q}`), grupo);
  });
  const comprobar = h('button', { class: 'btn btn-rosa btn-grande', type: 'button', onclick: () => {
    if (terminado) return;
    const grupos = preguntas.map(p => p.querySelector('.lista-op'));
    if (grupos.some(g => g.dataset.el == null)) { res.hidden = false; res.className = 'aviso amarillo'; res.textContent = 'Responde todas las preguntas.'; return; }
    if (!escuchas) { res.hidden = false; res.className = 'aviso amarillo'; res.textContent = 'Escucha el audio al menos una vez antes de responder.'; return; }
    terminado = true; parar();
    const conAyuda = vioTexto;
    let ok = 0;
    grupos.forEach(g => { const r = +g.dataset.r, el = +g.dataset.el; if (r === el) ok++;
      [...g.children].forEach((b, k) => { b.disabled = true; b.classList.remove('sel'); b.classList.toggle('ok', k === r); b.classList.toggle('bad', k === el && el !== r); }); });
    texto.hidden = false; verTexto.textContent = 'Ocultar';
    const seg = crono.parar(), pct = Math.round(ok / grupos.length * 100);
    const min = D.guardarEscucha(a.id, ok, grupos.length, escuchas, seg);
    let msg = `${ok} de ${grupos.length} (${pct} %). ` + (pct === 100 ? '¡Excelente oído! 🎧' : pct >= 75 ? '¡Muy bien!' : 'Escúchalo otra vez leyendo la transcripción y repítelo en unos días.');
    if (conAyuda) msg += ' (Abriste la transcripción antes de responder.)';
    if (min) msg += ` +${min} min a Listening.`;
    res.hidden = false; res.className = 'aviso ' + (pct >= 75 ? 'verde' : 'amarillo'); res.textContent = msg;
    ctx.autoSync();
  } }, 'Comprobar respuestas');
  poner(raiz, 
    h('button', { class: 'btn btn-chico', type: 'button', onclick: () => { parar(); crono.parar(); mostrarEscucha(raiz); } }, '← Audios'),
    h('h1', null, a.titulo), h('p', { class: 'sub' }, h('span', { class: 'badge' }, a.nivel), ' ', a.contexto),
    h('div', { class: 'tarjeta' }, h('h2', null, '1. Escucha'),
      a.hablantes.length > 1 ? h('p', { class: 'nota' }, 'Personajes: ' + a.hablantes.join(', ')) : null,
      h('div', { class: 'fila' }, bPlay, bLento, bParar), h('p', { class: 'nota' }, veces)),
    h('div', { class: 'tarjeta' }, h('h2', null, '2. Responde'), preguntas, comprobar, res),
    h('div', { class: 'tarjeta' }, h('div', { class: 'fila entre' }, h('h2', null, 'Transcripción'), verTexto), texto));
}

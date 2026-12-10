// Pomodoro en el iPhone: bloques de enfoque que se suman a tu registro del día y se sincronizan con la PC.
// iOS pausa las apps web con la pantalla bloqueada, así que el tiempo se calcula con la hora de inicio y de fin
// (no con un contador): al volver, el bloque se registra con los minutos reales. Mientras corre, la pantalla
// se mantiene encendida (Wake Lock) y al terminar suena una campanita.
import * as D from './datos.js';

// Reemplaza el contenido omitiendo null/undefined/false (replaceChildren los mostraría como texto)
const poner = (el, ...xs) => el.replaceChildren(...xs.flat().filter(x => x != null && x !== false));


const CLAVE = 'taapPomodoro';
const DEF = { trabajo: 25, corto: 5, largo: 15, ciclos: 4 };
const FASES = { trabajo: 'Enfoque', corto: 'Descanso corto', largo: 'Descanso largo' };
let ctx = { toast: () => {}, autoSync: () => {} };
let raiz = null, tic = null, wake = null, audio = null;

const leerEstado = () => { try { return JSON.parse(localStorage.getItem(CLAVE)) || null; } catch (e) { return null; } };
const guardarEstado = s => { try { localStorage.setItem(CLAVE, JSON.stringify(s)); } catch (e) { /* */ } };
const nuevoId = () => [...crypto.getRandomValues(new Uint8Array(16))].map(b => b.toString(16).padStart(2, '0')).join('');
function estado() {
  const s = leerEstado() || {};
  return { cfg: { ...DEF, ...(s.cfg || {}) }, habilidad: s.habilidad || 'listening', fase: s.fase || 'trabajo', corriendo: !!s.corriendo,
           fin: s.fin || 0, restante: s.restante ?? null, inicio: s.inicio || null, id: s.id || nuevoId(), hechos: s.hechos || 0,
           dia: s.dia || D.isoLocal(new Date()).slice(0, 10), pendiente: s.pendiente || null };
}
const duracion = s => s.cfg[s.fase] * 60000;
const restante = s => (s.corriendo ? Math.max(0, s.fin - Date.now()) : s.restante ?? duracion(s));
const mmss = ms => { const t = Math.ceil(ms / 1000); return `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}`; };

export function iniciar(c) {
  ctx = { ...ctx, ...c };
  document.addEventListener('visibilitychange', () => { if (!document.hidden) { revisar(); if (raiz && !raiz.hidden) pintar(); pedirPantalla(); } });
  revisar();
}

// ---- Sonido (WebAudio: se «desbloquea» al tocar Iniciar, como exige iOS)
function campana() {
  try {
    audio = audio || new (window.AudioContext || window.webkitAudioContext)();
    const t0 = audio.currentTime;
    [0, 0.35, 0.7].forEach((d, k) => {
      const o = audio.createOscillator(), g = audio.createGain();
      o.frequency.value = [880, 1175, 1568][k]; o.type = 'sine';
      g.gain.setValueAtTime(0.0001, t0 + d); g.gain.exponentialRampToValueAtTime(0.35, t0 + d + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t0 + d + 0.6);
      o.connect(g).connect(audio.destination); o.start(t0 + d); o.stop(t0 + d + 0.65);
    });
  } catch (e) { /* sin sonido */ }
}
function desbloquearAudio() {
  try { audio = audio || new (window.AudioContext || window.webkitAudioContext)(); if (audio.state === 'suspended') audio.resume(); } catch (e) { /* */ }
}
async function pedirPantalla() {
  const s = estado();
  if (!s.corriendo || !('wakeLock' in navigator) || document.hidden) return;
  try { if (!wake || wake.released) wake = await navigator.wakeLock.request('screen'); } catch (e) { /* el sistema puede negarlo (batería baja) */ }
}
function soltarPantalla() { try { if (wake) wake.release(); } catch (e) { /* */ } wake = null; }

// ---- Lógica (como pomodoro.py: solo los bloques de enfoque se registran)
function registrar(s, minutos, completo, finDate) {
  if (minutos < 1) return false;
  return D.guardarPomodoro({ id: s.id, inicio: s.inicio || D.isoLocal(new Date(finDate.getTime() - minutos * 60000)), fin: D.isoLocal(finDate),
    habilidad: s.habilidad, minutos, completo });
}
function siguienteFase(s, correr) {
  if (s.fase === 'trabajo') { s.hechos++; s.fase = s.hechos % s.cfg.ciclos === 0 ? 'largo' : 'corto'; }
  else s.fase = 'trabajo';
  s.id = nuevoId(); s.inicio = null; s.restante = null;
  s.corriendo = !!correr;
  if (correr) { s.fin = Date.now() + duracion(s); s.inicio = D.isoLocal(new Date()); }
}
// Al volver a la app o en cada segundo: ¿terminó el bloque?
function revisar() {
  const s = estado();
  const hoy = D.isoLocal(new Date()).slice(0, 10);
  if (s.dia !== hoy && !s.corriendo) { s.dia = hoy; s.hechos = 0; }
  if (s.corriendo && Date.now() >= s.fin) {
    const fin = new Date(s.fin), tarde = Date.now() - s.fin;
    if (s.fase === 'trabajo') {
      const mins = Math.round(duracion(s) / 60000);
      if (tarde > 10 * 60000) {
        // La app estuvo cerrada mucho después del final: se pregunta en vez de inventar minutos.
        s.pendiente = { id: s.id, inicio: s.inicio, fin: s.fin, habilidad: s.habilidad, minutos: mins };
      } else if (registrar(s, mins, true, fin)) {
        ctx.toast(`¡Bloque terminado! +${mins} min de ${nombre(s.habilidad)}. Toca descanso.`, 5000); ctx.autoSync();
      }
      siguienteFase(s, false);
    } else {
      ctx.toast('Descanso terminado. ¿Listo para el siguiente bloque?', 5000);
      siguienteFase(s, false);
    }
    if (!document.hidden && tarde < 60000) campana();
    soltarPantalla();
  }
  guardarEstado(s);
  return s;
}
const nombre = k => (D.HABILIDADES.find(x => x[0] === k) || [k, k])[1];

// ---- Acciones
function iniciarPausar() {
  desbloquearAudio();
  const s = estado();
  if (s.corriendo) { s.restante = Math.max(0, s.fin - Date.now()); s.corriendo = false; soltarPantalla(); }
  else { s.corriendo = true; s.fin = Date.now() + (s.restante ?? duracion(s)); if (!s.inicio) s.inicio = D.isoLocal(new Date()); s.restante = null; }
  guardarEstado(s); pedirPantalla(); pintar();
}
function reiniciar() {
  const s = estado();
  s.corriendo = false; s.restante = null; s.inicio = null; s.id = nuevoId(); soltarPantalla();
  guardarEstado(s); pintar();
}
function saltar() { const s = estado(); siguienteFase(s, false); soltarPantalla(); guardarEstado(s); pintar(); }
function terminarAhora() {
  const s = estado();
  if (s.fase !== 'trabajo' || !s.inicio) return;
  const hecho = duracion(s) - restante(s), mins = Math.floor(hecho / 60000);
  if (mins < 1) { ctx.toast('Todavía no llevas ni un minuto.'); return; }
  if (registrar(s, mins, false, new Date())) { ctx.toast(`Guardado: +${mins} min de ${nombre(s.habilidad)}.`); ctx.autoSync(); }
  siguienteFase(s, false); soltarPantalla(); guardarEstado(s); pintar();
}

// ---- Pantalla
function h(tag, attrs, ...hijos) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) { if (v == null || v === false) continue; if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k === 'class') e.className = v; else e.setAttribute(k, v === true ? '' : v); }
  for (const x of hijos.flat()) if (x != null && x !== false) e.append(x instanceof Node ? x : document.createTextNode(String(x)));
  return e;
}
export function mostrar(el) { raiz = el; revisar(); pintar(); clearInterval(tic); tic = setInterval(() => { if (raiz.hidden) return; revisar(); actualizarReloj(); }, 500); pedirPantalla(); }

function actualizarReloj() {
  const s = estado(), r = restante(s), tot = duracion(s);
  const t = raiz.querySelector('#pomTiempo'); if (!t) return;
  t.textContent = mmss(r);
  raiz.querySelector('#pomAnillo').style.setProperty('--p', `${(1 - r / tot) * 100}%`);
  raiz.querySelector('#pomPlay').textContent = s.corriendo ? '❚❚ Pausar' : (s.inicio ? '▶ Seguir' : '▶ Iniciar');
  document.title = s.corriendo ? `${mmss(r)} · Taap` : 'Taap';
}
function pintar() {
  if (!raiz) return;
  const s = estado(), reg = D.minutosPorHabilidad(), bloques = D.pomodorosDe();
  const total = D.HABILIDADES.reduce((a, [k]) => a + (reg[k] || 0), 0);
  const pend = s.pendiente;
  poner(raiz, 
    h('h1', null, 'Pomodoro'),
    h('p', { class: 'sub' }, 'Elige qué vas a practicar e inicia el bloque. Al terminar, los minutos se suman solos a tu día (y a la PC al sincronizar).'),
    pend ? h('div', { class: 'aviso amarillo' }, `Un bloque de ${pend.minutos} min de ${nombre(pend.habilidad)} terminó mientras la app estaba cerrada. ¿Estuviste estudiando?`,
      h('div', { class: 'fila' },
        h('button', { class: 'btn btn-chico btn-rosa', type: 'button', onclick: () => {
          D.guardarPomodoro({ id: pend.id, inicio: pend.inicio, fin: D.isoLocal(new Date(pend.fin)), habilidad: pend.habilidad, minutos: pend.minutos, completo: true });
          const x = estado(); x.pendiente = null; guardarEstado(x); ctx.toast(`+${pend.minutos} min registrados.`); ctx.autoSync(); pintar();
        } }, 'Sí, registrarlo'),
        h('button', { class: 'btn btn-chico', type: 'button', onclick: () => { const x = estado(); x.pendiente = null; guardarEstado(x); pintar(); } }, 'No'))) : null,
    h('div', { class: 'segmentado chips' }, D.HABILIDADES.map(([k, n]) => h('button', { type: 'button', class: k === s.habilidad ? 'activa' : '', disabled: s.corriendo && s.fase === 'trabajo',
      onclick: () => { const x = estado(); x.habilidad = k; guardarEstado(x); pintar(); } }, n.split(' (')[0]))),
    h('div', { class: 'pom-anillo', id: 'pomAnillo' }, h('div', { class: 'pom-centro' },
      h('div', { class: 'pom-tiempo', id: 'pomTiempo' }, mmss(restante(s))),
      h('div', { class: 'et' }, FASES[s.fase]),
      h('div', { class: 'pom-puntos' }, Array.from({ length: s.cfg.ciclos }, (_, k) => h('span', { class: k < s.hechos % s.cfg.ciclos ? 'lleno' : '' }))))),
    h('div', { class: 'fila centro-fila' },
      h('button', { class: 'btn btn-rosa pom-play', id: 'pomPlay', type: 'button', onclick: iniciarPausar }, '▶ Iniciar'),
      h('button', { class: 'btn', type: 'button', title: 'Reiniciar', onclick: reiniciar }, '↺'),
      h('button', { class: 'btn', type: 'button', title: 'Saltar', onclick: saltar }, '⏭')),
    s.fase === 'trabajo' && s.inicio ? h('button', { class: 'enlace bloque-centro', type: 'button', onclick: terminarAhora }, 'Terminar ahora y guardar los minutos hechos') : null,
    h('p', { class: 'nota centro' }, 'La pantalla se queda encendida mientras corre. Si bloqueas el teléfono no sonará: para eso di «Oye Siri, temporizador de 25 minutos».'),
    h('div', { class: 'tarjeta' }, h('h2', null, `Hoy: ${total} min`),
      h('div', { class: 'hoy-lista' }, D.HABILIDADES.map(([k, n]) => h('div', { class: 'hoy-fila' }, h('span', null, n.split(' (')[0]), h('b', null, `${reg[k] || 0} min`)))),
      bloques.length ? h('p', { class: 'nota' }, `${bloques.length} bloque${bloques.length === 1 ? '' : 's'} hoy: ` + bloques.map(b => `${b.fin.slice(11, 16)} ${nombre(b.habilidad).split(' (')[0]} ${b.minutos}′`).join(' · ')) : null),
    h('details', { class: 'tarjeta' }, h('summary', null, 'Duraciones'),
      h('div', { class: 'pom-cfg' }, [['trabajo', 'Enfoque'], ['corto', 'Descanso'], ['largo', 'Desc. largo'], ['ciclos', 'Bloques hasta el largo']].map(([k, n]) =>
        h('label', { class: 'campo' }, n, h('input', { type: 'number', inputmode: 'numeric', min: 1, max: k === 'ciclos' ? 8 : 120, value: s.cfg[k], onchange: ev => {
          const x = estado(); x.cfg[k] = Math.max(1, Math.min(k === 'ciclos' ? 8 : 120, parseInt(ev.target.value, 10) || DEF[k])); if (!x.corriendo) x.restante = null; guardarEstado(x); pintar();
        } }))))));
  actualizarReloj();
}

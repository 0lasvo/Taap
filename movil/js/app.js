// Taap móvil: navegación, Hoy, Estudiar, Retos, Ajustes y sincronización con Google Drive.
import * as D from './datos.js';
import * as R from './retos.js';
import * as V from './voz.js';
import { hoyISO } from './repaso.js';
import { Drive, sincronizar, SyncError } from './sincro.js';
import { GOOGLE_CLIENT_ID } from '../config.js';
import * as Curso from './curso.js';
import * as Pomo from './pomodoro.js';

const $ = id => document.getElementById(id);
const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
let vista = 'inicio';

function toast(msg, ms = 3200) {
  const t = $('toast'); t.textContent = msg; t.hidden = false;
  clearTimeout(toast.t); toast.t = setTimeout(() => { t.hidden = true; }, ms);
}

// ================================================================= Navegación
const SECCIONES = { inicio: 'Hoy', estudiar: 'Estudiar', retos: 'Retos', gramatica: 'Gramática', escucha: 'Escucha', pomodoro: 'Pomodoro', ajustes: 'Ajustes' };
function menu(abrir) {
  $('menu').hidden = !abrir; $('velo').hidden = !abrir;
  $('bMenu').setAttribute('aria-expanded', String(abrir)); $('bMenu').classList.toggle('abierto', abrir);
}
$('bMenu').addEventListener('click', () => menu($('menu').hidden));
$('velo').addEventListener('click', () => menu(false));
addEventListener('keydown', e => { if (e.key === 'Escape') menu(false); });
function ir(v) {
  menu(false);
  if (vista === 'estudiar' && v !== 'estudiar' && E.activa && !E.terminada) terminarEstudio(true);
  if (vista === 'escucha' && v !== 'escucha') V.callar();
  vista = v;
  $('seccion').textContent = SECCIONES[v] || '';
  document.querySelectorAll('.vista').forEach(s => { s.hidden = s.id !== `v-${v}`; });
  document.querySelectorAll('#menu button').forEach(b => b.classList.toggle('activa', b.dataset.ir === v));
  scrollTo(0, 0);
  if (v === 'inicio') pintarInicio();
  if (v === 'estudiar') empezarEstudio();
  if (v === 'retos') mostrarSetupRetos();
  if (v === 'ajustes') pintarAjustes();
  if (v === 'gramatica') Curso.mostrarGramatica($('v-gramatica'));
  if (v === 'escucha') Curso.mostrarEscucha($('v-escucha'));
  if (v === 'pomodoro') Pomo.mostrar($('v-pomodoro'));
  history.replaceState(null, '', `#${v}`);
}
document.addEventListener('click', e => { const b = e.target.closest('[data-ir]'); if (b) ir(b.dataset.ir); });

// ================================================================= Hoy
function pintarInicio() {
  const r = D.resumen(), cfg = D.config(), h = new Date().getHours();
  $('saludo').textContent = `${h < 12 ? 'Buenos días' : h < 19 ? 'Buenas tardes' : 'Buenas noches'}${cfg.nombre ? ', ' + cfg.nombre : ''}`;
  $('subSaludo').textContent = r.pendientes ? `Tienes ${r.pendientes} repaso${r.pendientes === 1 ? '' : 's'} pendiente${r.pendientes === 1 ? '' : 's'}: hazlos primero.`
    : r.nuevas ? 'Repasos al día. Puedes aprender palabras nuevas.' : '¡Todo al día por hoy! Prueba un reto.';
  $('kPend').textContent = r.pendientes; $('kNuevas').textContent = r.nuevas; $('kMin').textContent = r.minutosHoy;
  const box = $('niveles'); box.replaceChildren();
  for (const [n, x] of Object.entries(r.niveles)) {
    const fila = el('div', 'nivel');
    const barra = el('div', 'barra-prog');
    const a = el('div', 'relleno verde'); a.style.width = `${x.total ? x.dominadas / x.total * 100 : 0}%`;
    const b = el('div', 'relleno'); b.style.width = `${x.total ? x.aprendiendo / x.total * 100 : 0}%`;
    barra.append(a, b);
    fila.append(el('span', 'badge', n), barra, el('span', 'num', `${x.dominadas}/${x.total}`));
    box.append(fila);
  }
  $('notaVoces').hidden = V.hayBuenas() || !V.disponible();
}

// ================================================================= Estudiar (port de static/estudiar.js)
const E = { activa: false };
function empezarEstudio() {
  if (E.activa && !E.terminada) return;
  const s = D.sesion();
  Object.assign(E, { activa: true, terminada: false, queue: s.repasos, pool: s.nuevas, newLeft: s.limite_nuevas, cur: null, revealed: false,
    done: 0, reviewed: 0, learned: 0, correct: 0, graded: 0, sinceNew: 0, seconds: 0, last: Date.now(), seen: new Set() });
  $('done').hidden = true;
  clearInterval(E.timer);
  E.timer = setInterval(() => { if (!document.hidden && Date.now() - E.last < 90000) E.seconds++; }, 1000);
  render();
}
['touchstart', 'click', 'keydown'].forEach(ev => addEventListener(ev, () => { E.last = Date.now(); }, { passive: true }));
const restantes = () => E.queue.length + Math.min(E.newLeft, E.pool.length);
function siguienteTarjeta() {
  const quiereNueva = E.newLeft > 0 && E.pool.length && (E.sinceNew >= 3 || E.queue.length === 0);
  if (quiereNueva) { E.sinceNew = 0; return E.pool.shift(); }
  if (E.queue.length) { E.sinceNew++; return E.queue.shift(); }
  return null;
}
const escRe = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
function formasDe(c) {
  const out = [c.w];
  if (c.modos) c.modos.formas.forEach(([, v]) => v.split(/\s*[/·]\s*|, /).forEach(x => {
    if (x && !/^(to |the |more |most |incontable|no se conjuga)/.test(x) && x.length < 30) out.push(x.replace(/^to /, ''));
  }));
  return out;
}
function huecoEn(frase, formas) {
  const esc = formas.filter(Boolean).sort((a, b) => b.length - a.length).map(escRe);
  const m = esc.length && new RegExp(`\\b(${esc.join('|')})\\b`, 'i').exec(frase);
  return m ? frase.slice(0, m.index) + '_____' + frase.slice(m.index + m[0].length) : null;
}
function elegirModo(c) {
  if (c.nueva || (c.iv || 0) < 7 || !c.tr.length) return 'normal';
  const r = Math.random(), conHueco = c.ejemplos.some(e => huecoEn(e.en, formasDe(c)));
  if (r < 0.35) return 'inversa';
  if (r < 0.7 && conHueco) return 'frase';
  return 'normal';
}
function render() {
  E.cur = siguienteTarjeta(); E.revealed = false;
  const total = E.done + restantes() + (E.cur ? 1 : 0);
  $('sProg').style.width = `${total ? E.done / total * 100 : 100}%`;
  $('sCount').textContent = `${E.done} / ${total}`;
  if (!E.cur) return terminarEstudio();
  const c = E.cur; c.modo = elegirModo(c);
  $('cWord').textContent = c.w; $('cIpa').textContent = c.ipa; $('cAlt').textContent = c.alt ? 'También: ' + c.alt : '';
  $('cLvl').textContent = c.lvl; $('cPos').textContent = c.pos; $('cNew').hidden = !c.nueva; $('cAtascada').hidden = !c.atascada;
  const normal = c.modo === 'normal';
  $('cFrente').hidden = normal; $('cWordRow').hidden = !normal; $('cIpa').hidden = !normal; $('cAlt').hidden = !normal; $('cModo').hidden = normal;
  if (c.modo === 'inversa') { $('cModo').textContent = 'Español → inglés'; $('cFrenteTxt').textContent = c.tr.join(' · '); $('cFrenteSub').textContent = '¿Cómo se dice en inglés? Dilo en voz alta.'; }
  if (c.modo === 'frase') {
    const ej = c.ejemplos.find(e => huecoEn(e.en, formasDe(c)));
    $('cModo').textContent = 'Completa la frase'; $('cFrenteTxt').textContent = huecoEn(ej.en, formasDe(c)); $('cFrenteSub').textContent = `«${ej.es}»`;
  }
  $('cTr').textContent = c.tr.length ? c.tr.join(' · ') : 'Sin traducción todavía: agrégala abajo';
  $('cAuto').hidden = !c.auto || !c.tr.length;
  $('cFalso').hidden = !c.falso_amigo; $('cFalso').textContent = c.falso_amigo ? '⚠ Falso amigo: ' + c.falso_amigo : '';
  $('cLeech').hidden = !c.atascada;
  $('cFraseTxt').hidden = !c.frase; $('cFraseTxt').textContent = c.frase ? `«${c.frase}»` : ''; $('cFraseIn').value = '';
  $('cRegla').hidden = !c.regla; if (c.regla) { $('cRegla').replaceChildren(el('b', null, '📖 ' + c.regla.titulo + ': '), document.createTextNode(c.regla.texto)); }
  // Modos de empleo
  $('cModos').hidden = !c.modos;
  const dl = $('cFormas'); dl.replaceChildren();
  if (c.modos) for (const [k, v] of c.modos.formas) dl.append(el('dt', null, k), el('dd', null, v));
  // Ejemplos con la palabra resaltada
  const ul = $('cEjemplos'); ul.replaceChildren(); $('cEjBox').hidden = !c.ejemplos.length;
  const formas = formasDe(c).filter(Boolean).sort((a, b) => b.length - a.length).map(escRe);
  for (const e of c.ejemplos) {
    const li = el('li'), en = el('div', 'en'), play = el('button', 'ej-play', '🔊'), txt = el('span');
    txt.lang = 'en'; play.type = 'button'; play.addEventListener('click', () => V.hablar(e.en));
    const re = formas.length ? new RegExp(`\\b(${formas.join('|')})\\b`, 'gi') : null; let last = 0, m;
    while (re && (m = re.exec(e.en))) { txt.append(document.createTextNode(e.en.slice(last, m.index)), el('mark', null, m[0])); last = m.index + m[0].length; }
    txt.append(document.createTextNode(e.en.slice(last)));
    en.append(play, txt); li.append(en, el('div', 'es', e.es)); ul.append(li);
  }
  for (const g of ['1', '2', '3', '4']) $('p' + g).textContent = c.prev[g];
  $('cBack').hidden = true; $('card').hidden = false; $('front').hidden = false; $('grades').hidden = true;
  $('bKnow').hidden = !c.nueva; $('front').style.gridTemplateColumns = c.nueva ? '' : '1fr';
  if (D.config().audio_auto && normal) V.hablar(c.w);
}
function revelar() {
  if (!E.cur || E.revealed) return;
  E.revealed = true;
  $('cWordRow').hidden = false; $('cIpa').hidden = false;
  if (E.cur.modo !== 'normal') V.hablar(E.cur.w);
  $('cBack').hidden = false; $('front').hidden = true; $('grades').hidden = false;
}
function calificar(g) {
  const c = E.cur;
  if (!c || (g !== 0 && !E.revealed) || (g === 0 && !c.nueva)) return;
  const res = D.responder(c.id, g);
  if (!res) return;
  E.newLeft = res.nuevas_restantes;
  if (g !== 0) {
    E.graded++; if (g >= 2) E.correct++;
    if (c.nueva) E.learned++; else if (!E.seen.has(c.id)) E.reviewed++;
    E.seen.add(c.id);
  }
  if (g === 1) E.queue.splice(Math.min(3, E.queue.length), 0, res.card); else E.done++;
  render();
}
function terminarEstudio(silencioso) {
  if (E.terminada) return;
  E.terminada = true; E.activa = false; clearInterval(E.timer);
  const min = D.terminarSesion(E.seconds, E.learned);
  if (silencioso) { if (E.graded) autoSync(); return; }
  $('card').hidden = true; $('front').hidden = true; $('grades').hidden = true; $('done').hidden = false;
  $('dRev').textContent = E.reviewed; $('dNew').textContent = E.learned;
  $('dOk').textContent = E.graded ? Math.round(E.correct / E.graded * 100) + '%' : '—';
  $('dTitle').textContent = E.graded ? '¡Sesión terminada! 🎉' : (E.done ? '¡Listo! 🎉' : 'Nada pendiente por ahora ✨');
  let msg = min ? `Se sumaron ${min} min a Vocabulario en tu registro de hoy.` : '';
  if (E.newLeft > 0 && E.pool.length) msg += ' Aún te quedan palabras nuevas para hoy.';
  $('dMsg').textContent = msg.trim();
  if (E.graded) autoSync();
}
$('bShow').addEventListener('click', revelar);
$('bKnow').addEventListener('click', () => calificar(0));
$('cSpeak').addEventListener('click', () => E.cur && V.hablar(E.cur.w));
document.querySelectorAll('.grado').forEach(b => b.addEventListener('click', () => calificar(+b.dataset.g)));
$('bSalir').addEventListener('click', () => terminarEstudio());
$('cFraseForm').addEventListener('submit', async e => {
  e.preventDefault(); const f = $('cFraseIn').value.trim(); if (!f || !E.cur) return;
  await D.setFrase(E.cur.id, f); E.cur.frase = f; $('cFraseTxt').textContent = `«${f}»`; $('cFraseTxt').hidden = false; $('cFraseIn').value = '';
});
$('cEdit').addEventListener('submit', async e => {
  e.preventDefault(); if (!E.cur) return;
  const t = $('cEditIn').value.trim(); await D.setTraduccion(E.cur.id, t);
  E.cur.tr = t.split(';').map(s => s.trim()).filter(Boolean); E.cur.auto = false;
  $('cTr').textContent = E.cur.tr.join(' · ') || '—'; $('cAuto').hidden = true; toast('Traducción guardada');
});

// ================================================================= Retos (port de static/retos.js)
const TIPO = { en_es: 'Inglés → español', es_en: 'Español → inglés', escribir: 'Escríbela', dictado: 'Dictado', emparejar: 'Emparejar' };
const BASE = { escribir: 15, dictado: 15, en_es: 8, es_en: 8, emparejar: 5 };
const VOZ_RETO = { facil: { mult: 0.7, escuchas: Infinity, lento: true }, normal: { mult: 1, escuchas: Infinity, lento: true }, dificil: { mult: 1.5, escuchas: 3, lento: false } };
const cfgR = { modo: 'mixto', n: 15, voz: V.nivel() };
let RG = null;  // estado del juego

function segmentado(id, opciones, actual, alCambiar) {
  const box = $(id); box.replaceChildren();
  for (const [v, t] of opciones) {
    const b = el('button', v === actual ? 'activa' : '', t); b.type = 'button';
    b.addEventListener('click', () => { box.querySelectorAll('button').forEach(x => x.classList.remove('activa')); b.classList.add('activa'); alCambiar(v); });
    box.append(b);
  }
}
function mostrarSetupRetos() {
  $('rSetup').hidden = false; $('rJuego').hidden = true; $('rFin').hidden = true; $('rErr').hidden = true;
  const recs = D.records(), box = $('rModos'); box.replaceChildren();
  for (const [k, n] of Object.entries(R.MODOS)) {
    const b = el('button', 'modo' + (k === cfgR.modo ? ' activa' : '')); b.type = 'button';
    const t = el('span'); t.append(n, el('small', null, recs[k] ? `Récord: ${recs[k]} pts` : ''));
    b.append(t);
    b.addEventListener('click', () => { cfgR.modo = k; mostrarSetupRetos(); });
    box.append(b);
  }
  $('rNivel').replaceChildren(...D.NIVELES.map(n => { const o = el('option', null, n); o.selected = n === D.config().nivel_inicio; return o; }));
  segmentado('rCantidad', [[10, '10'], [15, '15'], [20, '20'], [30, '30']], cfgR.n, v => { cfgR.n = v; });
  segmentado('rVoz', [['facil', 'Voz fácil'], ['normal', 'Normal'], ['dificil', 'Difícil']], cfgR.voz, v => {
    cfgR.voz = v; V.setNivel(v); $('rVozDesc').textContent = V.NIVELES[v].desc; V.hablar('Listen and write what you hear.', 1, null, v);
  });
  $('rVozDesc').textContent = V.NIVELES[cfgR.voz].desc + ' (Se usa en el dictado.)';
}
$('rFuente').addEventListener('change', () => { $('rNivel').hidden = !['nivel', 'no_estudiadas'].includes($('rFuente').value); });

function empezarReto(ids) {
  const fuente = $('rFuente').value, nivel = ['nivel', 'no_estudiadas'].includes(fuente) ? $('rNivel').value : '';
  const d = R.generar({ modo: cfgR.modo, fuente, nivel, n: cfgR.n, ids });
  if (!d.preguntas.length) { $('rErr').textContent = d.aviso || 'No hay suficientes palabras para este reto.'; $('rErr').hidden = false; return; }
  RG = { preguntas: d.preguntas, i: 0, puntos: 0, racha: 0, mejorRacha: 0, aciertos: 0, fallos: new Map(), resultados: [], respondida: false,
         segundos: 0, last: Date.now(), aviso: d.aviso, voz: cfgR.voz };
  clearInterval(empezarReto.t);
  empezarReto.t = setInterval(() => { if (!document.hidden && Date.now() - E.last < 90000) RG.segundos++; }, 1000);
  $('rSetup').hidden = true; $('rFin').hidden = true; $('rJuego').hidden = false;
  mostrarPregunta();
}
$('rEmpezar').addEventListener('click', () => empezarReto());

const anotar = (q, ok, tipo) => { if (q && q.id) RG.resultados.push({ id: q.id, tipo: tipo || q.tipo, ok: !!ok, fiable: !!q.fiable }); };
const basePts = q => (BASE[q.tipo] || 10) + (q.madura ? 5 : 0);
function sumar(ok, base = 10) {
  if (ok) { RG.racha++; RG.mejorRacha = Math.max(RG.mejorRacha, RG.racha); RG.puntos += base + Math.min(RG.racha - 1, 5) * 2; }
  else RG.racha = 0;
  $('rPuntos').textContent = `${RG.puntos} pts`; $('rRacha').textContent = `🔥 ${RG.racha}`;
}
const fallar = q => { if (q.id && q.w) RG.fallos.set(q.id, { w: q.w, tr: q.tr }); };

function mostrarPregunta() {
  const q = RG.preguntas[RG.i]; RG.respondida = false; RG.pista = false; RG.escuchas = 0;
  $('rProg').style.width = `${RG.i / RG.preguntas.length * 100}%`;
  $('rCount').textContent = `${RG.i + 1}/${RG.preguntas.length}`;
  $('qTipo').textContent = TIPO[q.tipo];
  ['qOpciones', 'qEscribir', 'qPista', 'qMatch', 'qDictado', 'qDiff', 'qFb', 'rSiguiente'].forEach(id => { $(id).hidden = true; });
  $('qOpciones').replaceChildren();
  $('qSub').textContent = RG.i === 0 && RG.aviso ? RG.aviso : '';
  $('qPrompt').className = 'reto-prompt' + (['es_en', 'escribir'].includes(q.tipo) ? ' es' : '');
  if (q.tipo === 'emparejar') { $('qPrompt').textContent = 'Une cada palabra con su traducción'; prepararMatch(q); return; }
  if (q.tipo === 'dictado') {
    $('qPrompt').textContent = 'Escucha y escribe la frase';
    const n = q.frase.split(/\s+/).length;
    $('qSub').textContent = { facil: `Voz clara y lenta · ${n} palabras.`, normal: 'Puedes repetirla las veces que quieras.',
      dificil: 'Ritmo nativo · solo 3 escuchas · puntos ×1,5.' }[RG.voz];
    $('qDictado').hidden = false; $('qLento').hidden = !VOZ_RETO[RG.voz].lento; $('qPlay').disabled = false;
    prepararInput('Lo que oíste…'); setTimeout(() => escuchar(1), 250); return;
  }
  if (q.tipo === 'escribir') { $('qPrompt').textContent = q.prompt; $('qSub').textContent = 'Escribe la palabra en inglés'; prepararInput('Escribe en inglés…'); $('qPista').hidden = false; return; }
  $('qPrompt').textContent = q.prompt;
  $('qSub').textContent = q.tipo === 'en_es' ? '¿Qué significa?' : '¿Cómo se dice en inglés?';
  if (q.tipo === 'en_es') V.hablar(q.prompt);
  $('qOpciones').hidden = false;
  q.opciones.forEach((o, k) => {
    const b = el('button', 'op'); b.type = 'button';
    b.append(el('span', null, o.t)); const x = el('span', 'otra', ''); x.dataset.otra = o.otra || ''; b.append(x);
    b.addEventListener('click', () => elegir(k)); $('qOpciones').append(b);
  });
}
function prepararInput(ph) {
  $('qEscribir').hidden = false; const i = $('qInput'); i.value = ''; i.disabled = false; i.placeholder = ph; i.className = '';
  setTimeout(() => i.focus(), 60);
}
function escuchar(mult) {
  const q = RG.preguntas[RG.i], max = VOZ_RETO[RG.voz].escuchas;
  if (RG.escuchas >= max) return;
  RG.escuchas++; V.hablar(q.frase, mult, null, RG.voz);
  if (max !== Infinity && RG.escuchas >= max) $('qPlay').disabled = true;
}
$('qPlay').addEventListener('click', () => escuchar(1));
$('qLento').addEventListener('click', () => escuchar(0.65));
$('qPista').addEventListener('click', () => {
  const q = RG.preguntas[RG.i]; if (RG.respondida || RG.pista) return;
  RG.pista = true; $('qSub').textContent = `Empieza así: ${q.pista}`;
});
function feedback(ok, msg, casi) {
  const fb = $('qFb'); fb.hidden = false; fb.className = 'aviso ' + (ok ? 'verde' : casi ? 'amarillo' : 'coral'); fb.textContent = msg;
  $('rSiguiente').hidden = false; $('rSiguiente').textContent = RG.i + 1 < RG.preguntas.length ? 'Siguiente' : 'Ver resultado';
}
function elegir(k) {
  if (RG.respondida) return; RG.respondida = true;
  const q = RG.preguntas[RG.i], ok = k === q.correcta;
  if (ok) RG.aciertos++; else fallar(q);
  anotar(q, ok); sumar(ok, basePts(q));
  [...$('qOpciones').children].forEach((b, j) => {
    b.disabled = true; b.classList.toggle('ok', j === q.correcta); b.classList.toggle('bad', j === k && !ok);
    const x = b.querySelector('.otra'); x.textContent = x.dataset.otra ? '= ' + x.dataset.otra : '';
  });
  let msg = ok ? '¡Correcto!' : `No. La correcta era «${q.opciones[q.correcta].t}».`;
  if (q.falso_amigo) msg += ` ⚠ Falso amigo: ${q.falso_amigo}`;
  feedback(ok, msg);
  if (q.tipo === 'es_en') V.hablar(q.opciones[q.correcta].t);
}
// Escribir y dictado
const CONTR = { "i'm": 'i am', "you're": 'you are', "he's": 'he is', "she's": 'she is', "it's": 'it is', "we're": 'we are', "they're": 'they are',
  "i've": 'i have', "you've": 'you have', "we've": 'we have', "they've": 'they have', "i'll": 'i will', "you'll": 'you will', "he'll": 'he will',
  "she'll": 'she will', "we'll": 'we will', "they'll": 'they will', "i'd": 'i would', "don't": 'do not', "doesn't": 'does not', "didn't": 'did not',
  "isn't": 'is not', "aren't": 'are not', "wasn't": 'was not', "weren't": 'were not', "can't": 'cannot', "won't": 'will not', "couldn't": 'could not',
  "shouldn't": 'should not', "wouldn't": 'would not', "haven't": 'have not', "hasn't": 'has not', "hadn't": 'had not', "let's": 'let us',
  "that's": 'that is', "there's": 'there is', "what's": 'what is', "who's": 'who is' };
const palabras = t => t.toLowerCase().replace(/[’`]/g, "'").replace(/[^a-z0-9' ]+/g, ' ').split(/\s+/).filter(Boolean).flatMap(w => (CONTR[w] || w).split(' '));
function comparar(oido, escrito) {
  const a = palabras(oido), b = palabras(escrito);
  const L = Array.from({ length: a.length + 1 }, () => Array(b.length + 1).fill(0));
  for (let x = a.length - 1; x >= 0; x--) for (let y = b.length - 1; y >= 0; y--) L[x][y] = a[x] === b[y] ? L[x + 1][y + 1] + 1 : Math.max(L[x + 1][y], L[x][y + 1]);
  const out = []; let x = 0, y = 0;
  while (x < a.length && y < b.length) {
    if (a[x] === b[y]) { out.push(['ok', a[x]]); x++; y++; } else if (L[x + 1][y] >= L[x][y + 1]) out.push(['falta', a[x++]]); else out.push(['sobra', b[y++]]);
  }
  while (x < a.length) out.push(['falta', a[x++]]); while (y < b.length) out.push(['sobra', b[y++]]);
  return { out, ratio: a.length ? L[0][0] / a.length : 0 };
}
function lev(a, b) {
  const d = Array.from({ length: a.length + 1 }, (_, i) => [i, ...Array(b.length).fill(0)]);
  for (let j = 1; j <= b.length; j++) d[0][j] = j;
  for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++) d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
  return d[a.length][b.length];
}
$('qEscribir').addEventListener('submit', e => {
  e.preventDefault(); if (RG.respondida) return;
  const q = RG.preguntas[RG.i], txt = $('qInput').value;
  if (!txt.trim()) return;
  RG.respondida = true; $('qInput').disabled = true;
  if (q.tipo === 'dictado') {
    const r = comparar(q.frase, txt), ok = r.ratio >= 0.9, casi = !ok && r.ratio >= 0.7;
    if (ok || casi) RG.aciertos++; else fallar(q);
    anotar(q, ok || casi); sumar(ok || casi, Math.round(basePts(q) * r.ratio * VOZ_RETO[RG.voz].mult));
    const d = $('qDiff'); d.replaceChildren(); d.hidden = false;
    r.out.forEach(([t, w]) => { d.append(el('span', 'w-' + t, w), ' '); });
    feedback(ok, `${Math.round(r.ratio * 100)} % de la frase. «${q.frase}» = «${q.es}»`, casi);
    return;
  }
  const norm = s => s.trim().toLowerCase().replace(/[’`]/g, "'").replace(/\s+/g, ' ');
  const t = norm(txt), acept = q.aceptadas.map(norm);
  const exacto = acept.includes(t), sinonimo = !exacto && q.sinonimos.map(norm).includes(t);
  const casi = !exacto && !sinonimo && acept.some(a => a.length > 3 && lev(a, t) === 1);
  const ok = exacto || sinonimo;
  if (ok || casi) RG.aciertos++; else fallar(q);
  anotar(q, ok || casi);
  sumar(ok || casi, ok ? basePts(q) - (RG.pista ? 3 : 0) : casi ? 5 : 0);
  feedback(ok, sinonimo ? `¡Correcto! «${txt.trim()}» también vale. La palabra de la tarjeta era «${q.w}».` : exacto ? `¡Correcto! «${q.w}»`
    : casi ? `Casi: se escribe «${q.w}».` : `No. La respuesta es «${q.w}» (${q.tr}).`, casi);
  V.hablar(q.w);
});
// Emparejar
function prepararMatch(q) {
  $('qMatch').hidden = false; RG.match = { sel: null, hechos: 0, errores: 0, falladas: new Set() };
  const ficha = (t, k, lado) => { const b = el('button', 'op', t); b.type = 'button'; b.dataset.k = k; b.dataset.lado = lado; b.addEventListener('click', () => tocar(b)); return b; };
  $('qMatchIzq').replaceChildren(...q.pares.map((p, k) => ficha(p.w, k, 'i')));
  $('qMatchDer').replaceChildren(...q.orden_der.map(k => ficha(q.pares[k].tr, k, 'd')));
}
function tocar(b) {
  const s = RG.match; if (RG.respondida || b.classList.contains('ok')) return;
  if (b.dataset.lado === 'i') V.hablar(b.textContent);
  if (!s.sel || s.sel.dataset.lado === b.dataset.lado) { if (s.sel) s.sel.classList.remove('sel'); s.sel = b; b.classList.add('sel'); return; }
  const a = s.sel; s.sel = null; a.classList.remove('sel');
  if (a.dataset.k === b.dataset.k) {
    a.classList.add('ok'); b.classList.add('ok'); a.disabled = b.disabled = true; s.hechos++; RG.puntos += 5; $('rPuntos').textContent = `${RG.puntos} pts`;
    if (s.hechos === RG.preguntas[RG.i].pares.length) terminarMatch();
  } else {
    s.errores++; s.falladas.add(+a.dataset.k); s.falladas.add(+b.dataset.k);
    [a, b].forEach(x => { x.classList.add('bad'); setTimeout(() => x.classList.remove('bad'), 450); });
  }
}
function terminarMatch() {
  RG.respondida = true;
  const q = RG.preguntas[RG.i], s = RG.match, ok = s.errores <= 1;
  if (ok) RG.aciertos++;
  q.pares.forEach((p, k) => { const mal = s.falladas.has(k); if (mal) RG.fallos.set(p.id, { w: p.w, tr: p.tr }); anotar({ id: p.id, fiable: false }, !mal, 'emparejar'); });
  sumar(ok, 5);
  feedback(ok, s.errores ? `${s.errores} error(es). ${q.pares.map(p => `${p.w} = ${p.tr}`).join(' · ')}` : '¡Perfecto, sin errores!');
}
$('rSiguiente').addEventListener('click', () => { if (!RG.respondida) return; RG.i++; if (RG.i >= RG.preguntas.length) terminarReto(); else mostrarPregunta(); });
$('rSalir').addEventListener('click', () => { if (RG && (RG.i > 0 || RG.respondida)) terminarReto(); else mostrarSetupRetos(); });
function terminarReto() {
  clearInterval(empezarReto.t);
  const total = Math.min(RG.preguntas.length, RG.i + (RG.respondida && RG.i < RG.preguntas.length ? 1 : 0));
  const pct = total ? Math.round(RG.aciertos / total * 100) : 0;
  const res = R.guardar({ modo: cfgR.modo, aciertos: RG.aciertos, total, puntos: RG.puntos, segundos: RG.segundos, mejor_racha: RG.mejorRacha, resultados: RG.resultados });
  $('rJuego').hidden = true; $('rFin').hidden = false;
  $('fPuntos').textContent = RG.puntos; $('fAciertos').textContent = pct + '%'; $('fRacha').textContent = RG.mejorRacha;
  $('fEmoji').textContent = pct >= 90 ? '🏆' : pct >= 70 ? '💪' : pct >= 50 ? '👍' : '📚';
  $('fTitulo').textContent = pct >= 90 ? '¡Excelente!' : pct >= 70 ? '¡Muy bien!' : pct >= 50 ? 'Vas bien' : 'A repasar un poco más';
  let msg = res.record === RG.puntos && RG.puntos > 0 ? '🏅 ¡Nuevo récord! ' : '';
  if (res.minutos) msg += `Se sumaron ${res.minutos} min a Vocabulario. `;
  if (res.rescatadas) msg += `💪 Rescataste ${res.rescatadas} palabra(s). `;
  if (res.acreditadas) msg += `${res.acreditadas} repaso(s) de hoy quedaron hechos. `;
  if (res.penalizadas) msg += `${res.penalizadas} palabra(s) vuelven a aprenderse hoy.`;
  $('fMsg').textContent = msg.trim();
  $('fFallos').replaceChildren(...[...RG.fallos.values()].map(f => { const li = el('li'); li.append(el('b', null, f.w), el('span', 'nota', f.tr)); return li; }));
  $('rRepetir').hidden = !RG.fallos.size;
  autoSync();
}
$('rOtro').addEventListener('click', mostrarSetupRetos);
$('rRepetir').addEventListener('click', () => empezarReto([...RG.fallos.keys()]));

// ================================================================= Ajustes
function pintarAjustes() {
  const c = D.config();
  $('aNuevas').value = c.nuevas_dia; $('aAudio').checked = c.audio_auto;
  $('aNivel').replaceChildren(...D.NIVELES.map(n => { const o = el('option', null, n); o.selected = n === c.nivel_inicio; return o; }));
  $('aVoz').replaceChildren(...Object.entries(V.NIVELES).map(([k, n]) => { const o = el('option', null, n.nombre); o.value = k; o.selected = k === V.nivel(); return o; }));
  $('aVozDesc').textContent = V.NIVELES[V.nivel()].desc;
  pintarCuenta();
}
$('aNuevas').addEventListener('change', () => D.setConfig({ nuevas_dia: Math.max(0, Math.min(200, parseInt($('aNuevas').value, 10) || 0)) }));
$('aNivel').addEventListener('change', () => D.setConfig({ nivel_inicio: $('aNivel').value }));
$('aAudio').addEventListener('change', () => D.setConfig({ audio_auto: $('aAudio').checked }));
$('aVoz').addEventListener('change', () => { V.setNivel($('aVoz').value); cfgR.voz = $('aVoz').value; $('aVozDesc').textContent = V.NIVELES[$('aVoz').value].desc; V.hablar('This is how I sound.'); });
$('aProbar').addEventListener('click', () => V.hablar('Hello! This is how I sound when I read your English words.'));
$('aReparar').addEventListener('click', () => reparar());
$('aBorrar').addEventListener('click', async () => {
  if (!confirm('¿Borrar todo tu progreso guardado en este iPhone? Lo que ya esté sincronizado con Google Drive no se borra de allí.')) return;
  await D.borrarTodo(); await D.meta('token', null); toast('Datos de este iPhone borrados'); ir('inicio');
});

// ================================================================= Google: inicio de sesión y sincronización
let gisCargado = null, tokenClient = null;
function cargarGIS() {
  if (!gisCargado) gisCargado = new Promise((ok, mal) => {
    const s = document.createElement('script'); s.src = 'https://accounts.google.com/gsi/client'; s.async = true;
    s.onload = ok; s.onerror = () => mal(new SyncError('No se pudo conectar con Google. Revisa tu internet.')); document.head.append(s);
  });
  return gisCargado;
}
async function tokenValido() {
  const t = await D.meta('token');
  return t && t.expira > Date.now() + 60000 ? t.valor : null;
}
// Pide un token a Google (abre la ventana de Google si hace falta). Debe llamarse desde un toque del usuario.
async function pedirToken() {
  if (!GOOGLE_CLIENT_ID) throw new SyncError('Falta configurar el acceso de Google para esta app.');
  await cargarGIS();
  const correo = await D.meta('correo');
  return new Promise((ok, mal) => {
    tokenClient = google.accounts.oauth2.initTokenClient({
      client_id: GOOGLE_CLIENT_ID, scope: 'https://www.googleapis.com/auth/drive.appdata openid email', prompt: correo ? '' : 'consent', hint: correo || undefined,
      callback: async r => {
        if (r.error) { mal(new SyncError('No se completó el inicio de sesión con Google.')); return; }
        await D.meta('token', { valor: r.access_token, expira: Date.now() + (r.expires_in || 3600) * 1000 });
        try {
          const u = await (await fetch('https://www.googleapis.com/oauth2/v3/userinfo', { headers: { Authorization: `Bearer ${r.access_token}` } })).json();
          if (u.email) await D.meta('correo', u.email);
        } catch (e) { /* el correo es solo informativo */ }
        ok(r.access_token);
      },
      error_callback: () => mal(new SyncError('Se cerró la ventana de Google antes de terminar.')),
    });
    tokenClient.requestAccessToken();
  });
}
let sincronizando = false;
async function sincronizarAhora(interactivo) {
  if (sincronizando) return;
  let token = await tokenValido();
  if (!token) {
    if (!interactivo) { chip('pend', 'Toca para sincronizar'); return; }
    token = await pedirToken();
  }
  sincronizando = true; chip('pend', 'Sincronizando…');
  try {
    await D.esperarGuardado();
    const r = await sincronizar(new Drive(token), { local: () => D.tablas(), base: () => D.base(), guardar: (c, b) => D.guardarSync(c, b) });
    await D.meta('ultima', new Date().toISOString());
    chip('ok', 'Sincronizado');
    if (interactivo) toast(r.recibidos || r.subidos ? `Sincronizado: ${r.subidos} cambio(s) subidos, ${r.recibidos} recibidos.` : 'Todo estaba al día.');
    if (vista === 'inicio') pintarInicio();
    if (vista === 'ajustes') pintarCuenta();
  } catch (e) {
    if (e.auth) await D.meta('token', null);
    chip('error', e.auth ? 'Toca para iniciar sesión' : 'Error al sincronizar');
    if (interactivo) toast(e.message || String(e), 5000);
  } finally { sincronizando = false; }
}
async function autoSync() {
  if (!(await D.meta('correo')) || (await D.meta('auto')) === false) return;
  sincronizarAhora(false);
}
function chip(estado, txt) { const c = $('chipSync'); c.hidden = false; c.className = 'chip-sync ' + estado; $('chipSyncTxt').textContent = txt; }
$('chipSync').addEventListener('click', () => sincronizarAhora(true).catch(e => toast(e.message || String(e), 5000)));
async function pintarCuenta() {
  const correo = await D.meta('correo'), ultima = await D.meta('ultima');
  $('gSinCliente').hidden = !!GOOGLE_CLIENT_ID;
  $('gEntrar').hidden = !!correo; $('gSync').hidden = !correo; $('gSalir').hidden = !correo;
  $('gAuto').checked = (await D.meta('auto')) !== false;
  $('gEstado').textContent = correo ? `Conectado como ${correo}.${ultima ? ' Última sincronización: ' + new Date(ultima).toLocaleString('es-MX', { dateStyle: 'medium', timeStyle: 'short' }) + '.' : ''}`
    : 'Inicia sesión con la misma cuenta de Google que usas en Taap de la computadora: tu progreso se combina en los dos sentidos.';
}
$('gEntrar').addEventListener('click', () => sincronizarAhora(true).catch(e => toast(e.message || String(e), 5000)).then(pintarCuenta));
$('gSync').addEventListener('click', () => sincronizarAhora(true).catch(e => toast(e.message || String(e), 5000)));
$('gAuto').addEventListener('change', () => D.meta('auto', $('gAuto').checked));
$('gSalir').addEventListener('click', async () => {
  const t = await tokenValido();
  if (t && window.google) try { google.accounts.oauth2.revoke(t); } catch (e) { /* */ }
  await D.meta('token', null); await D.meta('correo', null); $('chipSync').hidden = true; pintarCuenta(); toast('Sesión cerrada. Tus datos siguen en este iPhone.');
});

// Borra la caché de la app y el service worker (no tus datos de estudio) y recarga desde el servidor.
async function reparar() {
  try {
    if ('serviceWorker' in navigator) for (const r of await navigator.serviceWorker.getRegistrations()) await r.unregister();
    if (window.caches) for (const k of await caches.keys()) await caches.delete(k);
  } catch (e) { /* aunque falle, se recarga */ }
  location.replace(location.pathname + '?r=' + Date.now() + location.hash);
}

// ================================================================= Arranque
(async () => {
  try {
    await D.iniciar();
  } catch (e) {
    const c = $('cargando'); c.replaceChildren();
    c.append(el('b', null, 'No se pudo cargar el mazo.'), el('br'),
      document.createTextNode(navigator.onLine ? 'Puede que el iPhone guardara una versión vieja de la app.' : 'Abre la app una vez con internet para descargarlo.'),
      el('br'), el('small', 'nota', `Detalle: ${e && e.message ? e.message : e}`), el('br'));
    const b = el('button', 'btn btn-rosa', 'Reparar y recargar'); b.type = 'button'; b.style.marginTop = '1rem';
    b.addEventListener('click', reparar); c.append(b);
    // Si hay una versión nueva de la app, instalarla y recargar solo
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.addEventListener('controllerchange', () => location.reload());
      navigator.serviceWorker.register('sw.js').then(r => r.update()).catch(() => {});
    }
    return;
  }
  $('cargando').hidden = true; $('bMenu').hidden = false;
  Curso.iniciar({ toast, autoSync }); Pomo.iniciar({ toast, autoSync });
  const v = location.hash.slice(1);
  ir(SECCIONES[v] ? v : 'inicio');
  $('aVersion').textContent = `Mazo: ${D.todas().length.toLocaleString('es-MX')} palabras.`;
  if (await D.meta('correo')) { chip('pend', 'Sin sincronizar'); autoSync(); }
  document.addEventListener('visibilitychange', () => { if (document.hidden && E.activa && E.graded) D.esperarGuardado(); });
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});
})();

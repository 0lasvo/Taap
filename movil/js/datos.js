// Datos del iPhone: el mazo (movil/mazo.json) y tu progreso, guardado en IndexedDB con EXACTAMENTE el
// formato del archivo de sincronización de Taap ({tabla: {clave: fila}}). Así sincronizar es solo combinar.
import { schedule, previews, hoyISO, ATASCADA, MASTER_DAYS } from './repaso.js';

export const NIVELES = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2'];

// ---------------------------------------------------------------- IndexedDB (clave → valor)
const BD = 'taap-movil', ALMACEN = 'kv';
let bdPromesa = null;
function bd() {
  if (!bdPromesa) bdPromesa = new Promise((ok, mal) => {
    const r = indexedDB.open(BD, 1);
    r.onupgradeneeded = () => r.result.createObjectStore(ALMACEN);
    r.onsuccess = () => ok(r.result);
    r.onerror = () => mal(r.error);
  });
  return bdPromesa;
}
async function leer(clave) {
  const db = await bd();
  return new Promise((ok, mal) => { const r = db.transaction(ALMACEN).objectStore(ALMACEN).get(clave); r.onsuccess = () => ok(r.result); r.onerror = () => mal(r.error); });
}
async function escribir(clave, valor) {
  const db = await bd();
  return new Promise((ok, mal) => { const t = db.transaction(ALMACEN, 'readwrite'); t.objectStore(ALMACEN).put(valor, clave); t.oncomplete = () => ok(); t.onerror = () => mal(t.error); });
}

// ---------------------------------------------------------------- Estado en memoria
let T = null;          // tablas locales
let mazo = null;       // {palabras: [...], reglas: {...}}
let porId = new Map();
const clave = (...v) => JSON.stringify(v);  // igual que json.dumps([...]) de Python para claves simples
export const uid = () => [...crypto.getRandomValues(new Uint8Array(8))].map(b => b.toString(16).padStart(2, '0')).join('');
function ahoraLocal(micro = false) {
  const d = new Date(), p = n => String(n).padStart(2, '0');
  const s = `${hoyISO(d)}T${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
  return micro ? `${s}.${String(d.getMilliseconds()).padStart(3, '0')}000` : s;
}
let guardando = Promise.resolve();
function persistir() { guardando = guardando.then(() => escribir('tablas', T)).catch(() => {}); return guardando; }
const tabla = t => (T[t] = T[t] || {});

export async function iniciar() {
  T = (await leer('tablas')) || {};
  const r = await fetch('mazo.json');
  if (!r.ok) throw new Error(`El servidor respondió ${r.status} al pedir el mazo.`);
  mazo = await r.json();
  porId = new Map(mazo.palabras.map(p => [p.i, p]));
}
export const mazoListo = () => !!mazo;
export const tablas = () => T;
export async function base() { return (await leer('base')) ?? null; }
export async function guardarSync(comb, b) { T = comb; await escribir('tablas', T); await escribir('base', b); }
export async function meta(k, v) { const m = (await leer('meta')) || {}; if (v === undefined) return m[k]; m[k] = v; await escribir('meta', m); }
export async function borrarTodo() { T = {}; await escribir('tablas', T); await escribir('base', null); await escribir('meta', {}); }

// ---------------------------------------------------------------- Config
export function config() {
  const c = k => (tabla('config')[clave(k)] || {}).valor;
  const nivel = c('vocab_nivel_inicio');
  return { nuevas_dia: parseInt(c('vocab_nuevas_dia') ?? '15', 10) || 0, nivel_inicio: NIVELES.includes(nivel) ? nivel : 'A1',
           audio_auto: (c('vocab_audio_auto') ?? '1') === '1', nombre: c('perfil_nombre') || '', meta_diaria: parseInt(c('meta_diaria') || '120', 10),
           minimo_diario: parseInt(c('minimo_diario') || '20', 10) };
}
export function setConfig(vals) {
  const map = { nuevas_dia: 'vocab_nuevas_dia', nivel_inicio: 'vocab_nivel_inicio', audio_auto: 'vocab_audio_auto' };
  for (const [k, v] of Object.entries(vals)) {
    const ck = map[k]; if (!ck) continue;
    const val = k === 'audio_auto' ? (v ? '1' : '0') : String(v);
    tabla('config')[clave(ck)] = { clave: ck, valor: val };
  }
  return persistir();
}

// ---------------------------------------------------------------- Palabras (mazo + tuyas + tus correcciones)
const split = s => (s || '').split(';').map(x => x.trim()).filter(Boolean);
function propias() {
  return Object.values(tabla('palabras_propias')).map(r => ({ i: r.id, w: r.palabra, a: r.alternativas || '', p: r.tipo || '', l: 'Mías',
    o: r.orden || 0, t: split(r.traduccion_usuario || r.traduccion), r: 1, mia: true, frase: r.frase_usuario || '' }));
}
export function palabra(id) {
  let p = porId.get(id);
  if (!p) return propias().find(x => x.i === id) || null;
  const u = tabla('palabras_usuario')[clave(id)];
  if (u) p = { ...p, t: u.traduccion_usuario ? split(u.traduccion_usuario) : p.t, r: u.traduccion_usuario ? 1 : p.r, frase: u.frase_usuario || '' };
  return p;
}
export function todas() { return [...mazo.palabras.map(p => palabra(p.i)), ...propias()]; }
export const regla = id => (mazo.reglas || {})[id] || null;
export function ejemplosDe(p) {
  const ocultos = new Set(Object.values(tabla('ejemplos_ocultos')).filter(r => r.palabra_id === p.i).map(r => r.en));
  return (p.e || []).filter(e => !ocultos.has(e[0])).map(([en, es, forma, n]) => ({ en, es, forma, n }));
}
export function setTraduccion(id, tr) {
  const trs = split(tr).slice(0, 5).join('; ');
  if (tabla('palabras_propias')[clave(id)]) { tabla('palabras_propias')[clave(id)].traduccion = trs; return persistir(); }
  const k = clave(id), r = tabla('palabras_usuario')[k] || { id, traduccion_usuario: null, frase_usuario: '' };
  tabla('palabras_usuario')[k] = { ...r, traduccion_usuario: trs || null };
  return persistir();
}
export function setFrase(id, frase) {
  const k = clave(id);
  if (tabla('palabras_propias')[k]) { tabla('palabras_propias')[k].frase_usuario = frase.trim().slice(0, 300); return persistir(); }
  const r = tabla('palabras_usuario')[k] || { id, traduccion_usuario: null, frase_usuario: '' };
  tabla('palabras_usuario')[k] = { ...r, frase_usuario: frase.trim().slice(0, 300) };
  return persistir();
}

// ---------------------------------------------------------------- Progreso y estadísticas
export const progreso = id => tabla('progreso')[clave(id)] || null;
export function estadoPalabra(pr) {
  if (!pr) return 'nueva';
  return pr.estado === 'conocida' || (pr.estado === 'repaso' && pr.intervalo >= MASTER_DAYS) ? 'dominada' : 'aprendiendo';
}
function respuestasDe(dia) { return Object.values(tabla('respuestas')).filter(r => (r.momento || '').slice(0, 10) === dia); }
export function nuevasRestantes(hoy = hoyISO()) {
  const hechas = respuestasDe(hoy).filter(r => r.era_nueva === 1 && r.calificacion > 0).length;
  return Math.max(0, config().nuevas_dia - hechas);
}
export function resumen(hoy = hoyISO()) {
  const prog = Object.values(tabla('progreso'));
  const pendientes = prog.filter(p => ['aprendiendo', 'repaso', 'conocida'].includes(p.estado) && p.proxima && p.proxima <= hoy).length;
  const niveles = {};
  for (const n of NIVELES) niveles[n] = { total: 0, dominadas: 0, aprendiendo: 0 };
  for (const p of mazo.palabras) {
    const e = estadoPalabra(progreso(p.i)); const n = niveles[p.l]; if (!n) continue;
    n.total++; if (e === 'dominada') n.dominadas++; else if (e === 'aprendiendo') n.aprendiendo++;
  }
  const resp = respuestasDe(hoy);
  const reg = tabla('registro')[clave(hoy)] || {};
  const minutosHoy = ['vocab', 'listening', 'reading', 'speaking', 'writing', 'gramatica', 'pasivo'].reduce((s, k) => s + (reg[k] || 0), 0);
  return { pendientes, nuevas: nuevasRestantes(hoy), niveles, repasosHoy: resp.filter(r => !r.era_nueva).length,
           nuevasHoy: resp.filter(r => r.era_nueva === 1 && r.calificacion > 0).length, minutosHoy, vocabHoy: reg.vocab || 0,
           dominadas: Object.values(niveles).reduce((s, n) => s + n.dominadas, 0) };
}

// Tarjeta lista para mostrar (como _card de vocab.py)
export function tarjeta(id, hoy = hoyISO()) {
  const p = palabra(id); if (!p) return null;
  const pr = progreso(id);
  return { id, w: p.w, ipa: p.ip || '', alt: p.a || '', pos: p.p || '', lvl: p.l, tr: p.t, auto: !p.r, mine: !!p.mia,
           nueva: !pr, prev: previews(pr, hoy, id), iv: pr ? pr.intervalo || 0 : 0, fallos: pr ? pr.fallos || 0 : 0,
           atascada: (pr ? pr.fallos || 0 : 0) >= ATASCADA, frase: p.frase || '', modos: p.m || null,
           regla: p.rg ? regla(p.rg) : null, falso_amigo: p.fa || null, ejemplos: ejemplosDe(p) };
}

// Sesión: repasos pendientes (por fecha) y nuevas (primero las tuyas, luego el mazo desde tu nivel)
export function sesion(hoy = hoyISO(), maxRepasos = 200) {
  const cfg = config(), desde = NIVELES.indexOf(cfg.nivel_inicio);
  const due = Object.values(tabla('progreso'))
    .filter(p => ['aprendiendo', 'repaso', 'conocida'].includes(p.estado) && p.proxima && p.proxima <= hoy && palabra(p.palabra_id))
    .sort((a, b) => (a.proxima < b.proxima ? -1 : a.proxima > b.proxima ? 1 : 0)).slice(0, maxRepasos);
  const nNew = nuevasRestantes(hoy);
  const candidatas = [...propias().sort((a, b) => a.o - b.o), ...mazo.palabras.filter(p => NIVELES.indexOf(p.l) >= desde)];
  const news = [];
  for (const p of candidatas) {
    if (news.length >= nNew + 30) break;
    const w = palabra(p.i);
    if (!progreso(p.i) && w.t.length) news.push(p.i);
  }
  return { repasos: due.map(p => tarjeta(p.palabra_id, hoy)), nuevas: news.map(id => tarjeta(id, hoy)), limite_nuevas: nNew };
}

// Responder una tarjeta (vocab.answer)
export function responder(id, g, hoy = hoyISO()) {
  if (![0, 1, 2, 3, 4].includes(g) || !palabra(id)) return null;
  const k = clave(id), viejo = tabla('progreso')[k] || null;
  const p = schedule(viejo, g, hoy, id);
  tabla('progreso')[k] = { palabra_id: id, estado: p.estado, intervalo: p.intervalo, facilidad: p.facilidad, repeticiones: p.repeticiones,
    fallos: p.fallos, proxima: p.proxima, ultima: p.ultima, lapso: p.lapso, estabilidad: p.estabilidad ?? null, dificultad: p.dificultad ?? null };
  const u = uid();
  tabla('respuestas')[clave(u)] = { momento: ahoraLocal(), palabra_id: id, calificacion: g, era_nueva: viejo ? 0 : 1, intervalo_nuevo: p.intervalo, uid: u };
  persistir();
  return { card: tarjeta(id, hoy), nuevas_restantes: nuevasRestantes(hoy) };
}

export function adelantar(id, hoy = hoyISO()) {
  const k = clave(id), p = tabla('progreso')[k];
  if (p && p.proxima && p.proxima > hoy) { tabla('progreso')[k] = { ...p, proxima: hoy }; persistir(); return true; }
  return false;
}

// ---------------------------------------------------------------- Registro del día (minutos por habilidad)
function ultimaFase() {
  const filas = Object.values(tabla('registro')).filter(r => r.fase).sort((a, b) => (a.fecha < b.fecha ? 1 : -1));
  return filas.length ? filas[0].fase : 'Fase 1';
}
export function registroSumar(habilidad, minutos, nuevas = 0, hoy = hoyISO(), esVocab = false) {
  if (!minutos && !nuevas) return;
  const k = clave(hoy), reg = tabla('registro');
  const r = reg[k] || { fecha: hoy, fase: ultimaFase(), vocab: 0, listening: 0, reading: 0, speaking: 0, writing: 0, gramatica: 0, pasivo: 0,
                        palabras_nuevas: null, energia: null, notas: '', actualizado: '' };
  const n = { ...r, [habilidad]: Math.min(1440, (r[habilidad] || 0) + minutos), actualizado: ahoraLocal(true) };
  if (esVocab) n.palabras_nuevas = (r.palabras_nuevas || 0) + nuevas;  // como registro_sumar_vocab (COALESCE + nuevas)
  reg[k] = n;
  persistir();
}
// Fin de una sesión de vocabulario (api_vocab_terminar)
export function terminarSesion(segundos, nuevas, hoy = hoyISO()) {
  const minutos = segundos >= 30 ? Math.max(1, Math.round(segundos / 60)) : 0;
  if (segundos) { const u = uid(); tabla('sesiones_vocab')[clave(u)] = { fecha: hoy, segundos, minutos, uid: u }; }
  registroSumar('vocab', minutos, nuevas, hoy, true);
  persistir();
  return minutos;
}
export function guardarReto(fila, hoy = hoyISO()) {
  const u = uid();
  tabla('retos')[clave(u)] = { fecha: hoy, ...fila, uid: u };
  persistir();
  return Math.max(0, ...Object.values(tabla('retos')).filter(r => r.modo === fila.modo).map(r => r.puntos));
}
export function records() {
  const out = {};
  for (const r of Object.values(tabla('retos'))) if (!out[r.modo] || r.puntos > out[r.modo]) out[r.modo] = r.puntos;
  return out;
}
export const esperarGuardado = () => guardando;

// ---------------------------------------------------------------- Curso: gramática y comprensión auditiva
let contenido = null;
export async function cargarContenido() {
  if (!contenido) { const r = await fetch('contenido.json'); if (!r.ok) throw new Error(`El servidor respondió ${r.status}.`); contenido = await r.json(); }
  return contenido;
}
function mejores(t, campo) {
  const out = {};
  for (const r of Object.values(tabla(t))) {
    if (!r.total) continue;
    const pct = Math.round(100 * r.aciertos / r.total), k = r[campo];
    if (!out[k] || pct > out[k].mejor) out[k] = { mejor: pct, veces: (out[k] ? out[k].veces : 0) + 1 };
    else out[k].veces++;
  }
  return out;
}
export const avanceGramatica = () => mejores('gramatica_hecha', 'leccion');
export const avanceEscucha = () => mejores('escuchas_hechas', 'audio');
const minutosDe = s => (s >= 30 ? Math.max(1, Math.round(s / 60)) : 0);
export function guardarGramatica(leccion, aciertos, total, segundos, hoy = hoyISO()) {
  const u = uid();
  tabla('gramatica_hecha')[clave(u)] = { leccion, fecha: hoy, aciertos, total, segundos, uid: u };
  const m = minutosDe(segundos); registroSumar('gramatica', Math.min(m, 240), 0, hoy);
  persistir(); return m;
}
export function guardarEscucha(audio, aciertos, total, escuchas, segundos, hoy = hoyISO()) {
  const u = uid();
  tabla('escuchas_hechas')[clave(u)] = { audio, fecha: hoy, aciertos, total, escuchas: Math.max(1, escuchas), segundos, uid: u };
  const m = minutosDe(segundos); registroSumar('listening', Math.min(m, 240), 0, hoy);
  persistir(); return m;
}

// ---------------------------------------------------------------- Pomodoro (misma tabla que la PC)
export const HABILIDADES = [['vocab', 'Vocabulario'], ['listening', 'Listening'], ['reading', 'Reading'], ['speaking', 'Speaking'],
  ['writing', 'Writing'], ['gramatica', 'Gramática'], ['pasivo', 'Pasivo (series/podcast)']];
export function guardarPomodoro({ id, inicio, fin, habilidad, minutos, completo }) {
  const fecha = fin.slice(0, 10), k = clave(id);
  if (tabla('pomodoros')[k] || minutos < 1) return false;  // el mismo bloque no se registra dos veces
  tabla('pomodoros')[k] = { id, fecha, inicio, fin, habilidad, minutos: Math.min(240, minutos), completo: completo ? 1 : 0 };
  registroSumar(habilidad, Math.min(240, minutos), 0, fecha);
  persistir(); return true;
}
export function pomodorosDe(dia = hoyISO()) {
  return Object.values(tabla('pomodoros')).filter(p => p.fecha === dia).sort((a, b) => (a.fin < b.fin ? 1 : -1));
}
export function minutosPorHabilidad(dia = hoyISO()) { return { ...(tabla('registro')[clave(dia)] || {}) }; }
export const isoLocal = d => { const p = n => String(n).padStart(2, '0'); return `${hoyISO(d)}T${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`; };

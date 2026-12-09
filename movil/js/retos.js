// Retos de vocabulario (port de retos.py): traducción, escribir, dictado, emparejar y mixto.
import * as D from './datos.js';
import { hoyISO } from './repaso.js';

export const MODOS = { mixto: 'Mixto', traduccion: 'Traducción (opción múltiple)', escribir: 'Escribir la palabra',
  dictado: 'Dictado (escucha y escribe)', emparejar: 'Emparejar' };

const azar = a => { a = [...a]; for (let k = a.length - 1; k > 0; k--) { const j = Math.floor(Math.random() * (k + 1)); [a[k], a[j]] = [a[j], a[k]]; } return a; };
const tr = (t, n = 2) => t.slice(0, n).join('; ');
const trset = t => new Set(t.map(x => x.toLowerCase()));
function grupo(tipo) {
  const t = (tipo || '').toLowerCase();
  for (const g of ['verbo', 'sustantivo', 'adjetivo', 'adverbio']) if (t.startsWith(g)) return g;
  return 'otro';
}

// Palabra con lo que necesita el reto (como _filas)
function fila(p) {
  const pr = D.progreso(p.i);
  return { id: p.i, palabra: p.w, alternativas: p.a || '', tipo: p.p || '', nivel: p.l, tr: p.t, estado: pr ? pr.estado : null,
           fiable: !!p.r, fallos: pr ? pr.fallos || 0 : 0, intervalo: pr ? pr.intervalo || 0 : 0, proxima: pr ? pr.proxima : null, e: p.e };
}
const conTr = () => D.todas().filter(p => p.t.length).map(fila);

export function elegir(fuente, nivel, n, ids) {
  const todas = conTr();
  if (ids && ids.length) { const s = new Set(ids); return [todas.filter(w => s.has(w.id)), null]; }
  const deNivel = nv => azar(todas.filter(w => w.nivel === nv)).slice(0, n);
  if (fuente === 'estudiadas') {
    const f = azar(todas.filter(w => w.estado !== null)).slice(0, n);
    if (f.length >= 8) return [f, null];
    const nv = nivel || D.config().nivel_inicio;
    return [deNivel(nv), `Aún has estudiado pocas palabras: el reto usa palabras de nivel ${nv}.`];
  }
  if (fuente === 'dificiles') {
    const f = azar(todas.filter(w => w.fallos > 0 || w.estado === 'aprendiendo')).sort((a, b) => b.fallos - a.fallos).slice(0, n);
    if (f.length >= 6) return [f, null];
    return [elegir('estudiadas', nivel, n)[0], 'Todavía no tienes palabras difíciles: el reto usa tus palabras estudiadas.'];
  }
  const nv = [...D.NIVELES, 'Mías'].includes(nivel) ? nivel : 'A1';
  if (fuente === 'no_estudiadas') {
    const f = azar(todas.filter(w => w.nivel === nv && w.estado === null)).slice(0, n);
    if (f.length >= 4) return [f, null];
    return [deNivel(nv), `Ya estudiaste casi todas las palabras de ${nv}: el reto usa todo el nivel.`];
  }
  return [deNivel(nv), null];
}

function pool(niveles) {
  const out = {};
  for (const w of azar(conTr().filter(w => niveles.has(w.nivel))).slice(0, 1500)) (out[grupo(w.tipo)] = out[grupo(w.tipo)] || []).push(w);
  return out;
}

// 3 opciones incorrectas que no comparten ninguna traducción con la correcta (sin ambigüedad)
function opcionesTraduccion(w, pl, campo) {
  const propias = trset(w.tr), usados = new Set([w.palabra.toLowerCase()]);
  const cand = [...(pl[grupo(w.tipo)] || []), ...Object.values(pl).flat()];
  const salida = [];
  for (const x of cand) {
    if (salida.length === 3) break;
    const clave = campo === 'palabra' ? x.palabra.toLowerCase() : tr(x.tr, 1).toLowerCase();
    if (x.id === w.id || [...trset(x.tr)].some(t => propias.has(t)) || usados.has(clave) || usados.has(x.palabra.toLowerCase())) continue;
    usados.add(clave); usados.add(x.palabra.toLowerCase());
    salida.push(x);
  }
  return salida;
}

let indiceSin = null;
function sinonimos(w) {
  if (!indiceSin) {
    indiceSin = new Map();
    for (const x of conTr()) for (const t of trset(x.tr)) { if (!indiceSin.has(t)) indiceSin.set(t, new Set()); indiceSin.get(t).add(x.palabra); }
  }
  const s = new Set();
  for (const t of trset(w.tr.slice(0, 3))) for (const p of indiceSin.get(t) || []) if (p !== w.palabra) s.add(p);
  return [...s].sort().slice(0, 40);
}

function pregunta(w, tipo, pl) {
  const base = { id: w.id, w: w.palabra, tr: tr(w.tr, 3), nivel: w.nivel, fiable: w.fiable, madura: w.intervalo >= 21 };
  const p = D.palabra(w.id) || {};
  if (tipo === 'dictado') {
    const ejs = D.ejemplosDe(p).filter(e => { const n = e.en.split(/\s+/).length; return n >= 4 && n <= 12; });
    if (!ejs.length) return null;
    const e = ejs[Math.floor(Math.random() * ejs.length)];
    return { ...base, tipo: 'dictado', frase: e.en, es: e.es };
  }
  if (tipo === 'escribir') {
    const alts = (w.alternativas || '').split('/').filter(Boolean);
    return { ...base, tipo: 'escribir', prompt: tr(w.tr, 3), aceptadas: [...new Set([w.palabra, ...alts])], sinonimos: sinonimos(w),
             pista: w.palabra[0] + ' _'.repeat(w.palabra.length - 1) };
  }
  const campo = tipo === 'en_es' ? 'tr' : 'palabra';
  const malas = opcionesTraduccion(w, pl, campo);
  if (malas.length < 3) return null;
  const todas = azar([w, ...malas]);
  const ops = tipo === 'en_es' ? todas.map(x => ({ t: tr(x.tr, 2), otra: x.palabra })) : todas.map(x => ({ t: x.palabra, otra: tr(x.tr, 2) }));
  return { ...base, tipo, prompt: tipo === 'en_es' ? w.palabra : tr(w.tr, 2), opciones: ops, correcta: todas.indexOf(w), falso_amigo: p.fa || null };
}

function emparejar(ws) {
  const pares = ws.map(w => ({ id: w.id, w: w.palabra, tr: tr(w.tr, 1) }));
  return { tipo: 'emparejar', id: pares.map(p => p.id).join('+'), pares, orden_der: azar(pares.map((_, k) => k)) };
}
function sinChoque(ws) {
  const vistos = new Set(), out = [];
  for (const w of ws) { const t = trset(w.tr); if (![...t].some(x => vistos.has(x))) { t.forEach(x => vistos.add(x)); out.push(w); } }
  return out;
}

export function generar({ modo = 'mixto', fuente = 'estudiadas', nivel = '', n = 15, ids = null } = {}) {
  n = Math.max(5, Math.min(40, n || 15));
  let [palabras, aviso] = elegir(fuente, nivel, n + 10, ids);
  if (!palabras.length) return { preguntas: [], aviso: 'No hay palabras con traducción para este reto.' };
  const pl = pool(new Set([...palabras.map(p => p.nivel), ...(nivel ? [nivel] : [])]));
  const preguntas = [];
  if (modo === 'emparejar') {
    const ws = sinChoque(palabras);
    for (let i = 0; i < Math.min(ws.length, n); i += 4) if (ws.slice(i, i + 4).length >= 3) preguntas.push(emparejar(ws.slice(i, i + 4)));
    return { preguntas, aviso };
  }
  const tipos = { traduccion: ['en_es', 'es_en'], escribir: ['escribir'], dictado: ['dictado'],
                  mixto: ['en_es', 'es_en', 'escribir', 'dictado', 'en_es', 'escribir'] }[modo] || ['en_es', 'es_en'];
  if (modo === 'dictado' && !(ids && ids.length)) {
    palabras = palabras.filter(p => D.ejemplosDe(D.palabra(p.id) || {}).length);
    if (palabras.length < n) {
      const nv = nivel || (palabras[0] ? palabras[0].nivel : D.config().nivel_inicio);
      palabras = [...palabras, ...azar(conTr().filter(w => w.nivel === nv && D.ejemplosDe(D.palabra(w.id) || {}).length)).slice(0, n * 2)];
    }
  }
  const restantes = [...palabras];
  while (restantes.length && preguntas.length < n) {
    if (modo === 'mixto' && preguntas.length % 6 === 5 && restantes.length >= 4) {
      const g = sinChoque(restantes.slice(0, 6)).slice(0, 4);
      if (g.length >= 3) { preguntas.push(emparejar(g)); g.forEach(x => restantes.splice(restantes.indexOf(x), 1)); continue; }
    }
    const w = restantes.shift();
    let q = null;
    for (const t of azar(tipos)) { q = pregunta(w, t, pl); if (q) break; }
    if (!q && modo !== 'dictado') q = pregunta(w, 'en_es', pl);
    if (q) preguntas.push(q);
  }
  return { preguntas, aviso };
}

// Resultado: ajusta el repaso según lo que demostraste (igual que retos.guardar)
const FALLO_FIABLE = new Set(['forma', 'frase']);
const PRODUCCION = new Set(['escribir', 'frase']);
export function guardar({ modo, aciertos, total, puntos, segundos, mejor_racha, resultados }) {
  const hoy = hoyISO();
  const record = D.guardarReto({ modo, aciertos, total, puntos, segundos, mejor_racha }, hoy);
  let penalizadas = 0, adelantadas = 0, acreditadas = 0, rescatadas = 0;
  const vistos = new Set();
  for (const r of (resultados || []).slice(0, 200)) {
    const pid = String(r.id), g = D.progreso(pid);
    if (!g || vistos.has(pid)) continue;
    vistos.add(pid);
    const fallos = resultados.filter(x => String(x.id) === pid && !x.ok);
    if (fallos.length) {
      if (fallos.some(x => FALLO_FIABLE.has(x.tipo) || (['en_es', 'es_en'].includes(x.tipo) && x.fiable))) { D.responder(pid, 1, hoy); penalizadas++; }
      else if (D.adelantar(pid, hoy)) adelantadas++;
    } else {
      if (g.fallos) rescatadas++;
      const produjo = resultados.some(x => String(x.id) === pid && PRODUCCION.has(x.tipo) && x.ok);
      if (produjo && g.proxima && g.proxima <= hoy) { D.responder(pid, 3, hoy); acreditadas++; }
    }
  }
  const minutos = segundos >= 30 ? Math.max(1, Math.round(segundos / 60)) : 0;
  if (minutos) D.terminarSesion(segundos, 0, hoy);
  return { record, penalizadas, adelantadas, acreditadas, rescatadas, minutos };
}

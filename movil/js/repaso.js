// Repaso espaciado: port exacto de vocab.py (Taap de escritorio) + fsrs 6.3.4 (Python).
// Mismos parámetros que la PC: retención 0.9, sin pasos de aprendizaje, máximo 3650 días, sin fuzz de FSRS
// (Taap aplica su propio ±5 % estable). Así una palabra repasada en el iPhone queda igual que en la PC.

const W = [0.212, 1.2931, 2.3065, 8.2956, 6.4133, 0.8334, 3.0194, 0.001, 1.8722, 0.1666, 0.796, 1.4835, 0.0614,
  0.2629, 1.6483, 0.6014, 1.8729, 0.5425, 0.0912, 0.0658, 0.1542];
const DECAY = -W[20];
const FACTOR = 0.9 ** (1 / DECAY) - 1;
const RETENCION = 0.9;
const MAX_INTERVALO = 3650;
const S_MIN = 0.001;
export const CONOCIDA_DIAS = 90;
export const MASTER_DAYS = 21;
export const ATASCADA = 4;

// round() de Python: redondeo bancario (a par) en los empates .5
export function pyRound(x) {
  const f = Math.floor(x), d = x - f;
  if (Math.abs(d - 0.5) < 1e-12) return f % 2 === 0 ? f : f + 1;
  return Math.round(x);
}
const round4 = x => Number(x.toFixed(4));
const clampD = d => Math.min(Math.max(d, 1), 10);
const clampS = s => Math.max(s, S_MIN);

// ---------- Fechas: días como 'YYYY-MM-DD' en hora local; FSRS usa el mediodía UTC de cada día ----------
export function hoyISO(d = new Date()) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}
const diaNum = iso => Math.round(Date.UTC(+iso.slice(0, 4), +iso.slice(5, 7) - 1, +iso.slice(8, 10)) / 86400000);
const isoDeNum = n => new Date(n * 86400000).toISOString().slice(0, 10);
export const sumarDias = (iso, n) => isoDeNum(diaNum(iso) + n);
const fechaValida = v => (typeof v === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v) ? v : null);

// ---------- FSRS ----------
const initS = g => clampS(W[g - 1]);
const initD = (g, clamp) => { const d = W[4] - Math.exp(W[5] * (g - 1)) + 1; return clamp ? clampD(d) : d; };
function nextInterval(s) {
  let iv = pyRound((s / FACTOR) * (RETENCION ** (1 / DECAY) - 1));
  return Math.min(Math.max(iv, 1), MAX_INTERVALO);
}
function shortTermS(s, g) {
  let inc = Math.exp(W[17] * (g - 3 + W[18])) * s ** -W[19];
  if (g >= 2) inc = Math.max(inc, 1);
  return clampS(s * inc);
}
function nextD(d, g) {
  const delta = -(W[6] * (g - 3));
  const arg2 = d + (10 - d) * delta / 9;
  return clampD(W[7] * initD(4, false) + (1 - W[7]) * arg2);
}
function nextS(d, s, r, g) {
  let n;
  if (g === 1) {
    const largo = W[11] * d ** -W[12] * ((s + 1) ** W[13] - 1) * Math.exp((1 - r) * W[14]);
    n = Math.min(largo, s / Math.exp(W[17] * W[18]));
  } else {
    const hard = g === 2 ? W[15] : 1, easy = g === 4 ? W[16] : 1;
    n = s * (1 + Math.exp(W[8]) * (11 - d) * s ** -W[9] * (Math.exp((1 - r) * W[10]) - 1) * hard * easy);
  }
  return clampS(n);
}
function retrievability(card, hoyN) {
  if (card.last == null || card.s == null) return 0;
  const dias = Math.max(0, hoyN - card.last);
  return (1 + FACTOR * dias / card.s) ** DECAY;
}
// card: {nueva, s, d, last (día num)} → {s, d, iv}
function reviewCard(card, g, hoyN) {
  if (card.nueva) {
    const s = initS(g), d = initD(g, true);
    return { s, d, iv: nextInterval(s) };
  }
  const desde = card.last != null ? hoyN - card.last : null;
  const s = desde != null && desde < 1 ? shortTermS(card.s, g) : nextS(card.d, card.s, retrievability(card, hoyN), g);
  const d = nextD(card.d, g);
  return { s, d, iv: nextInterval(s) };
}

// Card a partir del progreso guardado (igual que _tarjeta_fsrs de vocab.py, incluida la conversión desde SM-2).
function tarjeta(p, hoy) {
  let s = p.estabilidad, d = p.dificultad;
  if (s == null || d == null) {
    if (!p.repeticiones) return { nueva: true };
    const iv = p.intervalo || 0;
    s = iv >= 1 ? iv : Math.max(p.lapso || 0, 0.5);
    d = Math.min(10, Math.max(1, 5 + (2.5 - (p.facilidad || 2.5)) * 4));
  }
  let ultima = fechaValida(p.ultima);
  if (!ultima) ultima = sumarDias(fechaValida(p.proxima) || hoy, -(p.intervalo || 0));
  const last = Math.min(diaNum(ultima), diaNum(hoy));
  return { nueva: false, s: +s, d: +d, last };
}

// {g: [card, intervalo]} con Difícil < Bien < Fácil (como _fsrs de vocab.py)
function opciones(p, hoy) {
  const base = tarjeta(p, hoy), hoyN = diaNum(hoy), out = {};
  for (const g of [1, 2, 3, 4]) { const c = reviewCard(base, g, hoyN); out[g] = [c, Math.max(1, c.iv)]; }
  out[3][1] = Math.max(out[3][1], out[2][1] + (out[2][1] >= 2 ? 1 : 0));
  out[4][1] = Math.max(out[4][1], out[3][1] + 1);
  return out;
}

// ±5 % estable con CRC32 de "id:fecha" (zlib.crc32 en Python)
const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
function crc32(str) {
  const b = new TextEncoder().encode(str); let c = 0xFFFFFFFF;
  for (const x of b) c = CRC[(c ^ x) & 0xFF] ^ (c >>> 8);
  return (c ^ 0xFFFFFFFF) >>> 0;
}
function fuzz(iv, cid, hoy) {
  if (iv < 3 || !cid) return iv;
  const f = 0.95 + (crc32(`${cid}:${hoy}`) % 1000) / 10000;
  return Math.max(1, pyRound(iv * f));
}

// Nuevo estado del progreso. p: progreso o null si es nueva. g: 0 = ya la sé, 1 = otra vez … 4 = fácil.
export function schedule(p0, g, hoy, cid = '') {
  const p = p0 ? { ...p0 } : { estado: 'nueva', intervalo: 0, facilidad: 2.5, repeticiones: 0, fallos: 0 };
  if (p.lapso == null) p.lapso = 0;
  let iv;
  if (g === 0) {
    iv = fuzz(CONOCIDA_DIAS, cid, hoy);
    const facil = opciones({ estado: 'nueva' }, hoy)[4][0];
    p.estado = 'conocida'; p.proxima = sumarDias(hoy, iv);
    p.estabilidad = Math.max(p.estabilidad || 0, CONOCIDA_DIAS);
    p.dificultad = p.dificultad || round4(facil.d);
  } else {
    const [c, ivF] = opciones(p, hoy)[g];
    iv = ivF;
    p.estabilidad = round4(c.s); p.dificultad = round4(c.d);
    if (g === 1) {
      if (p.repeticiones > 0) p.fallos += 1;
      iv = 0; p.estado = 'aprendiendo'; p.proxima = hoy;
    } else {
      iv = fuzz(Math.min(iv, 3650), cid, hoy);
      p.estado = 'repaso'; p.proxima = sumarDias(hoy, iv); p.lapso = 0;
    }
    p.repeticiones += 1;
  }
  p.intervalo = iv; p.ultima = hoy;
  return p;
}

export function fmtDias(d) {
  if (d <= 0) return 'hoy';
  if (d < 30) return `${d} d`;
  if (d < 365) return `${pyRound(d / 30)} m`;
  return `${(Math.round(d / 36.5) / 10).toString().replace('.', ',')} a`;
}
export function previews(p, hoy, cid) {
  const out = {};
  for (const g of [1, 2, 3, 4]) out[g] = g > 1 ? fmtDias(schedule(p, g, hoy, cid).intervalo) : '<1 min';
  return out;
}

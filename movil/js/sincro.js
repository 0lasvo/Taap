// Sincronización con Google Drive: el mismo archivo y las mismas reglas que sync.py (Taap de escritorio).
// - Archivo: taap_sync.json.gz en la carpeta oculta de la app en tu Drive (drive.appdata).
// - Combinación de 3 vías por registro: local, Drive y «base» (cómo quedó todo en la última sincronización).

export const FORMATO = 1;
const ORDEN = ['config', 'palabras_propias', 'palabras_usuario', 'ejemplos_ocultos', 'registro', 'progreso', 'logros',
  'pomodoros', 'tests', 'respuestas', 'sesiones_vocab', 'retos', 'lecturas_hechas', 'escritos', 'gramatica_hecha', 'escuchas_hechas'];
const NUMERICAS_REGISTRO = ['vocab', 'listening', 'reading', 'speaking', 'writing', 'gramatica', 'pasivo', 'palabras_nuevas'];

// Igualdad de valores como en Python (dicts sin importar el orden de las claves; 2 == 2.0)
export function igual(a, b) {
  if (a === b) return true;
  if (a == null || b == null) return a == b && (a === null || a === undefined) && (b === null || b === undefined);
  if (typeof a !== typeof b) return false;
  if (Array.isArray(a)) return Array.isArray(b) && a.length === b.length && a.every((x, i) => igual(x, b[i]));
  if (typeof a === 'object') {
    const ka = Object.keys(a), kb = Object.keys(b);
    return ka.length === kb.length && ka.every(k => Object.prototype.hasOwnProperty.call(b, k) && igual(a[k], b[k]));
  }
  return false;
}

// Tuplas de Python: (ultima, repeticiones, fallos)
function cmpTupla(x, y) {
  for (let i = 0; i < x.length; i++) { if (x[i] < y[i]) return -1; if (x[i] > y[i]) return 1; }
  return 0;
}

function resolver(t, l, r, b, primera) {
  if (l == null) return r;
  if (r == null) return l;
  if (t === 'progreso') {
    const k = x => [x.ultima || '', x.repeticiones || 0, x.fallos || 0];
    return cmpTupla(k(r), k(l)) > 0 ? r : l;  // max() de Python: a igualdad gana el primero (local)
  }
  if (t === 'registro') {
    b = b || {};
    const m = { ...l };
    for (const k of NUMERICAS_REGISTRO) {
      const v = (l[k] || 0) + (r[k] || 0) - (b[k] || 0);
      m[k] = k !== 'palabras_nuevas' ? Math.max(0, Math.min(1440, v)) : Math.max(0, v);
    }
    if (l.notas === b.notas) m.notas = r.notas ?? '';
    m.actualizado = [l.actualizado || '', r.actualizado || ''].sort().pop();
    return m;
  }
  if (t === 'logros') return l.hecho_en ? l : r;
  return primera ? r : l;
}

// Combinación de 3 vías. Devuelve {comb, subidos, recibidos}.
export function combinar(local, remoto, base, primera = false) {
  const comb = {}; let subidos = 0, recibidos = 0;
  const tablas = [...ORDEN, ...new Set([...Object.keys(local), ...Object.keys(remoto)].filter(t => !ORDEN.includes(t)))];
  for (const t of tablas) {
    const L = local[t] || {}, R = remoto[t] || {}, B = base[t] || {}, M = {};
    for (const k of new Set([...Object.keys(L), ...Object.keys(R)])) {
      const lv = L[k], rv = R[k], bv = B[k];
      let m;
      if (igual(lv, rv)) m = lv;
      else if (igual(lv, bv)) m = rv;
      else if (igual(rv, bv)) m = lv;
      else m = resolver(t, lv, rv, bv, primera);
      if (m != null) M[k] = m;
      if (!igual(m, rv)) subidos++;
      if (!igual(m, lv)) recibidos++;
    }
    if (Object.keys(M).length || tablas.includes(t)) comb[t] = M;
  }
  return { comb, subidos, recibidos };
}

// ---------------------------------------------------------------- Google Drive
const ARCHIVO = 'taap_sync.json.gz';
const API = 'https://www.googleapis.com';

async function gzip(texto) {
  const s = new Blob([texto]).stream().pipeThrough(new CompressionStream('gzip'));
  return new Response(s).blob();
}
async function gunzip(buf) {
  const s = new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Response(s).text();
}

export class SyncError extends Error {}

export class Drive {
  constructor(token) { this.token = token; }
  async _req(metodo, url, cuerpo, tipo) {
    const h = { Authorization: `Bearer ${this.token}` };
    if (tipo) h['Content-Type'] = tipo;
    let r;
    try { r = await fetch(url, { method: metodo, headers: h, body: cuerpo }); }
    catch (e) { throw new SyncError('No hay conexión con Google Drive. Revisa tu internet.'); }
    if (r.status === 401 || r.status === 403) { const e = new SyncError('Google Drive no dio permiso. Vuelve a iniciar sesión.'); e.auth = true; throw e; }
    if (!r.ok) throw new SyncError(`Error de Google Drive (${r.status}). Inténtalo más tarde.`);
    return r;
  }
  async buscar() {
    const q = new URLSearchParams({ spaces: 'appDataFolder', q: `name = '${ARCHIVO}'`, fields: 'files(id, modifiedTime)', orderBy: 'modifiedTime desc' });
    const fs = (await (await this._req('GET', `${API}/drive/v3/files?${q}`)).json()).files || [];
    return fs[0] || null;
  }
  async leer() {
    const f = await this.buscar();
    if (!f) return { doc: null, marca: null };
    const buf = await (await this._req('GET', `${API}/drive/v3/files/${f.id}?alt=media`)).arrayBuffer();
    return { doc: JSON.parse(await gunzip(buf)), marca: f.modifiedTime, id: f.id };
  }
  async escribir(doc, id) {
    const cuerpo = await gzip(JSON.stringify(doc));
    if (id) { await this._req('PATCH', `${API}/upload/drive/v3/files/${id}?uploadType=media`, cuerpo, 'application/gzip'); return; }
    const limite = 'taap' + Math.random().toString(16).slice(2);
    const meta = JSON.stringify({ name: ARCHIVO, parents: ['appDataFolder'] });
    const multi = new Blob([`--${limite}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n${meta}\r\n--${limite}\r\nContent-Type: application/gzip\r\n\r\n`,
      cuerpo, `\r\n--${limite}--`]);
    await this._req('POST', `${API}/upload/drive/v3/files?uploadType=multipart`, multi, `multipart/related; boundary=${limite}`);
  }
}

// Sincroniza el documento local con Drive. almacen: {local(), base(), guardar(comb, base)}.
// Antes de subir comprueba que nadie haya escrito el archivo mientras tanto (si pasó, vuelve a combinar).
export async function sincronizar(drive, almacen) {
  for (let intento = 0; intento < 3; intento++) {
    const { doc: remotoDoc, marca, id } = await drive.leer();
    if (remotoDoc && (remotoDoc.formato || FORMATO) > FORMATO) throw new SyncError('Los datos en Drive son de una versión más nueva de Taap. Actualiza la app.');
    const remoto = (remotoDoc && remotoDoc.tablas) || {};
    const base = await almacen.base();
    const local = await almacen.local();
    const { comb, subidos, recibidos } = combinar(local, remoto, base || {}, base == null && Object.keys(remoto).length > 0);
    if (subidos || !remotoDoc) {
      const actual = id ? await drive.buscar() : null;
      if (id && actual && actual.modifiedTime !== marca) continue;  // otro dispositivo escribió justo ahora
      await drive.escribir({ formato: FORMATO, tablas: comb, dispositivo: 'iPhone (Taap móvil)', momento: new Date().toISOString().slice(0, 19) }, id);
    }
    await almacen.guardar(comb, JSON.parse(JSON.stringify(comb)));
    return { subidos, recibidos };
  }
  throw new SyncError('Otro dispositivo está sincronizando en este momento. Inténtalo en un minuto.');
}

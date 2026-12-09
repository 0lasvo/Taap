// Voz en inglés para iPhone (y cualquier navegador): fácil, normal y difícil, como en Taap de escritorio.
// iOS trae sus propias voces (Samantha, Daniel, Karen, Moira…). Las «mejoradas» o «Premium» suenan mucho más
// naturales: se descargan gratis en Ajustes › Accesibilidad › Contenido leído › Voces › Inglés.
export const NIVELES = {
  facil: { nombre: 'Fácil', vel: 0.72, desc: 'Voz clara y lenta, siempre la misma (EE. UU.).' },
  normal: { nombre: 'Normal', vel: 0.9, desc: 'Voz natural de EE. UU. a ritmo moderado.' },
  dificil: { nombre: 'Difícil', vel: 1.05, desc: 'Ritmo nativo y acentos variados: EE. UU., Reino Unido, Australia, Irlanda…' },
};
const hay = typeof speechSynthesis !== 'undefined';
const ACENTOS = ['en-GB', 'en-AU', 'en-IE', 'en-CA', 'en-US', 'en-NZ', 'en-ZA'];
// Preferidas: Edge (Natural) y luego iOS / macOS (Premium o mejoradas primero)
const CLARAS = ['Jenny', 'Aria', 'Samantha', 'Ava', 'Allison', 'Susan', 'Guy', 'Alex', 'Tom', 'Nathan'];
let voces = [];
const lang = v => (v.lang || '').replace('_', '-');
const calidad = v => (/premium/i.test(v.name) ? 3 : /enhanced|mejorada|natural|online/i.test(v.name) ? 2 : v.localService === false ? 1 : 0);
function cargar() { voces = hay ? speechSynthesis.getVoices().filter(v => lang(v).startsWith('en')) : []; }
if (hay) { cargar(); speechSynthesis.addEventListener?.('voiceschanged', cargar); }

export function nivel() {
  try { const n = localStorage.getItem('taapVoz'); return NIVELES[n] ? n : 'normal'; } catch (e) { return 'normal'; }
}
export function setNivel(n) { if (NIVELES[n]) try { localStorage.setItem('taapVoz', n); } catch (e) { /* */ } }
const hash = t => [...t].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7);
const mejores = lista => [...lista].sort((a, b) => calidad(b) - calidad(a));

function vozPara(n, texto, h = 0) {
  if (!voces.length) cargar();
  const us = mejores(voces.filter(v => lang(v) === 'en-US'));
  if (n === 'dificil') {
    const acentos = ACENTOS.filter(l => voces.some(v => lang(v) === l));
    if (acentos.length) {
      const k = hash(texto) + h * 3, l = acentos[k % acentos.length];
      const lista = mejores(voces.filter(v => lang(v) === l));
      return lista[(k >>> 4) % Math.min(lista.length, 3)];
    }
  }
  if (n === 'facil' || h) {
    const orden = h ? [...CLARAS.slice(6), ...CLARAS.slice(0, 6)] : CLARAS;  // segundo personaje: voz de hombre si hay
    for (const nombre of orden) { const v = us.find(x => x.name.includes(nombre)); if (v) return v; }
  }
  return us[h % Math.max(1, us.length)] || voces[0] || null;
}

export function hablar(texto, mult = 1, alTerminar = null, n = nivel(), h = 0, sem = '') {
  if (!hay || !texto) { if (alTerminar) alTerminar(); return; }
  if (!h) speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(texto);
  const v = vozPara(n, sem || texto, h);
  u.lang = v ? lang(v) : 'en-US'; if (v) u.voice = v;
  u.rate = Math.max(0.4, Math.min(1.6, NIVELES[n].vel * mult));
  if (alTerminar) { u.onend = alTerminar; u.onerror = alTerminar; }
  speechSynthesis.speak(u);
}
export const callar = () => { if (hay) speechSynthesis.cancel(); };
export const disponible = () => hay && (voces.length > 0 || (cargar(), voces.length > 0));
export const hayBuenas = () => voces.some(v => calidad(v) >= 2);

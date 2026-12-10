// Service worker: guarda la app y el mazo en el iPhone para que funcione sin internet.
// VERSION la actualiza herramientas/exportar_movil.py: al cambiar, el iPhone descarga la versión nueva.
const VERSION = '34cb3612c96e';
const CACHE = `taap-${VERSION}`;
const ARCHIVOS = ['./', 'index.html', 'app.css', 'config.js', 'manifest.webmanifest', 'fonts/inter.woff2',
  'icons/icon-180.png', 'icons/icon-192.png', 'icons/icon-512.png', 'mazo.json', 'contenido.json',
  'js/app.js', 'js/datos.js', 'js/repaso.js', 'js/retos.js', 'js/sincro.js', 'js/voz.js', 'js/curso.js', 'js/pomodoro.js'];

self.addEventListener('install', e => {
  // cache: 'reload' = siempre del servidor, nunca de la caché HTTP (si no, una versión nueva podría guardar archivos viejos)
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ARCHIVOS.map(u => new Request(u, { cache: 'reload' })))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('taap-') && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
// Primero lo guardado (rápido y sin internet); las llamadas a Google siempre van a la red.
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin) return;
  e.respondWith(caches.match(e.request, { ignoreSearch: true }).then(r => r || fetch(e.request)));
});

# Taap móvil (iPhone)

App web instalable (PWA) con el **vocabulario** (repaso espaciado FSRS), los **retos**, el curso de **gramática**,
la **comprensión auditiva** y el **Pomodoro** de Taap. Funciona sin internet y se sincroniza con Taap de escritorio
a través del mismo archivo de tu Google Drive. El menú está en el ícono de Taap (arriba a la izquierda).

- Mismo algoritmo que la PC: `js/repaso.js` es un port línea por línea de `vocab.py` + `fsrs` (Python).
- Misma sincronización: `js/sincro.js` combina igual que `sync.py` (3 vías, mismas reglas por tabla).
- `tests/test_movil.py` comprueba con Node que ambos dan resultados idénticos.

## Puesta en marcha (una sola vez)

### 1. Publicar la app (GitHub Pages)
1. El repositorio debe ser **público** (GitHub Pages gratis no funciona con repos privados):
   GitHub › `0lasvo/Taap` › **Settings › General › Danger Zone › Change visibility › Public**.
   El repositorio no contiene datos personales ni secretos (`google_client.json` está en `.gitignore`).
2. **Settings › Pages › Build and deployment › Source: GitHub Actions**.
3. Cada `git push` que cambie `movil/` publica la app sola (workflow `.github/workflows/movil.yml`) en:
   **https://0lasvo.github.io/Taap/**

### 2. Acceso a Google Drive (cliente web)
El cliente de escritorio no sirve desde el navegador; hace falta uno de tipo «Aplicación web» en el **mismo proyecto**
de Google Cloud (`taap-517118`), para que la app vea la misma carpeta oculta de Drive.

1. https://console.cloud.google.com/ › proyecto **taap-517118** › **APIs y servicios › Credenciales**.
2. **Crear credenciales › ID de cliente de OAuth › Tipo: Aplicación web**. Nombre: `Taap móvil`.
3. **Orígenes de JavaScript autorizados**: `https://0lasvo.github.io` (y `http://localhost:5078` para probar en la PC).
   No hace falta ningún URI de redireccionamiento.
4. Copia el **ID de cliente** (termina en `.apps.googleusercontent.com`) en `movil/config.js`:
   `export const GOOGLE_CLIENT_ID = '…apps.googleusercontent.com';`
5. En **Pantalla de consentimiento de OAuth**, si la app está «En prueba», tu cuenta debe estar en **Usuarios de prueba**
   (ya lo está si la sincronización de escritorio funciona).

### 3. Instalar en el iPhone
1. Abre **https://0lasvo.github.io/Taap/** en **Safari** (no en Chrome).
2. **Compartir › Añadir a pantalla de inicio**.
3. Abre Taap desde el ícono › **Ajustes › Iniciar sesión con Google** (la misma cuenta que en la PC).
4. Recomendado: descarga una voz en inglés «mejorada» o «Premium» en
   **Ajustes del iPhone › Accesibilidad › Contenido leído › Voces › Inglés**.

## Actualizar el mazo o la app
```
python herramientas/exportar_movil.py   # regenera mazo.json, íconos y la versión del service worker
git add movil && git commit -m "…" && git push
```
Al abrir la app con internet, el iPhone descarga la versión nueva sola.

## Probar en la PC
```
python -m http.server 5078 --bind 127.0.0.1 -d movil
```
y abre http://localhost:5078 (en Edge: F12 › modo dispositivo › iPhone).

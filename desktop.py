"""Lanzador de escritorio de Taap (es el punto de entrada del .exe).

1. Arranca el servidor de la app en 127.0.0.1 (solo accesible desde esta computadora).
2. Abre la app en su propia ventana usando Microsoft Edge en "modo aplicación" (sin pestañas ni barra
   de direcciones). Edge viene con Windows 10/11, así que no hay que instalar nada más.
3. Cuando cierras todas las ventanas de la app (incluida la flotante del Pomodoro), el servidor se apaga.

Solo puede haber una Taap en ejecución: si ya está abierta, se trae al frente su ventana en vez de abrir otra. Si no hay Edge ni Chrome, usa el navegador por defecto.
"""
import os
import sys
import json
import time
import shutil
import socket
import threading
import subprocess
import webbrowser
import urllib.request

import rutas

HOST = "127.0.0.1"
PORT = int(os.environ.get("TAAP_PUERTO") or os.environ.get("PLAN_INGLES_PUERTO") or "5000")
URL = f"http://{HOST}:{PORT}"
LOG = os.path.join(rutas.DATOS, "app.log")
_ultima_peticion = time.time()
_mutex = None

# En el .exe sin consola, stdout/stderr no existen: se mandan a un archivo de log.
if sys.stdout is None or sys.stderr is None:
    _log = open(LOG, "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stdout or _log
    sys.stderr = sys.stderr or _log


def mensaje(texto, titulo="Taap", icono=0x40):
    if os.name == "nt":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, texto, titulo, icono)
    else:
        print(texto)


def ya_corre():
    try:
        with urllib.request.urlopen(URL + "/api/ping", timeout=1.5) as r:
            return json.load(r).get("app") == "taap"
    except Exception:
        return False


def puerto_libre():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((HOST, PORT))
            return True
        except OSError:
            return False


def buscar_navegador():
    pf = [os.environ.get(k) for k in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA")]
    candidatos = [os.path.join(d, *p) for d in pf if d for p in (
        ("Microsoft", "Edge", "Application", "msedge.exe"),
        ("Google", "Chrome", "Application", "chrome.exe"))]
    candidatos += [shutil.which(n) or "" for n in ("msedge", "chrome", "chromium", "google-chrome")]
    return next((c for c in candidatos if c and os.path.exists(c)), None)


def abrir_ventana(exe):
    perfil = os.path.join(rutas.DATOS, "ventana")  # perfil propio: la app no se mezcla con tus pestañas
    return subprocess.Popen([exe, f"--app={URL}", f"--user-data-dir={perfil}", "--window-size=1280,860",
                             "--no-first-run", "--no-default-browser-check", "--disable-features=Translate"])


def tomar_instancia():
    """Mutex con nombre de Windows: True si esta es la única Taap en ejecución. Evita que dos doble clic
    rápidos arranquen dos servidores. El mutex se libera solo cuando termina el proceso."""
    global _mutex
    if os.name != "nt":
        return True
    import ctypes
    k32 = ctypes.windll.kernel32
    k32.CreateMutexW.restype = ctypes.c_void_p
    _mutex = k32.CreateMutexW(None, False, "Local\\TaapInstanciaUnica")
    return not (_mutex and k32.GetLastError() == 183)  # 183 = ERROR_ALREADY_EXISTS


def traer_al_frente(hwnd):
    import ctypes
    u32 = ctypes.windll.user32
    if u32.IsIconic(hwnd):
        u32.ShowWindow(hwnd, 9)  # SW_RESTORE
    # Windows solo deja robar el foco a quien recibió la última entrada; una pulsación simulada de Alt lo permite.
    u32.keybd_event(0x12, 0, 0, 0)
    u32.keybd_event(0x12, 0, 2, 0)
    u32.SetForegroundWindow(hwnd)


def mostrar_existente(exe):
    """Trae al frente la ventana de Taap; si no queda ninguna (solo la flotante o el servidor), abre una."""
    v = ventanas_taap()
    if v:
        traer_al_frente(v[0])
    else:
        abrir_ventana(exe) if exe else webbrowser.open(URL)


def ventanas_taap():
    """Ventanas de Taap abiertas (aunque estén minimizadas). Sus títulos terminan en "· Taap"."""
    if os.name != "nt":
        return []
    import ctypes
    from ctypes import wintypes
    u32 = ctypes.windll.user32
    hay = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def _cb(hwnd, _):
        n = u32.GetWindowTextLengthW(hwnd)
        if n and (u32.IsWindowVisible(hwnd) or u32.IsIconic(hwnd)):
            buf = ctypes.create_unicode_buffer(n + 1)
            u32.GetWindowTextW(hwnd, buf, n + 1)
            if buf.value.rstrip().endswith("· Taap"):
                hay.append(hwnd)
                return False
        return True

    u32.EnumWindows(_cb, 0)
    return hay


def _contar_peticiones(wsgi):
    def app(environ, start_response):
        global _ultima_peticion
        _ultima_peticion = time.time()
        return wsgi(environ, start_response)
    return app


def main():
    if os.name == "nt":  # nitidez en pantallas con escala (125 %, 150 %…)
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except (AttributeError, OSError):
            pass
    exe = buscar_navegador()
    if not tomar_instancia():  # ya hay una Taap: no se abre otra, se muestra la existente
        for _ in range(40):  # si la otra aún está arrancando, se espera a su servidor (máx. ~20 s)
            if ya_corre():
                break
            time.sleep(0.5)
        if ya_corre():
            mostrar_existente(exe)
        return
    if ya_corre():  # servidor de una versión anterior sin mutex
        mostrar_existente(exe)
        return
    if not puerto_libre():
        mensaje(f"El puerto {PORT} está ocupado por otro programa.\n\nCierra ese programa o define la variable "
                "de entorno TAAP_PUERTO con otro número (por ejemplo 5050).", icono=0x10)
        return

    from werkzeug.serving import make_server
    import app as webapp  # crea/migra la base y carga el mazo
    import sync

    # Sincronización automática al abrir (si está activada): se espera un máximo de 15 s para mostrar datos al día.
    hilo = threading.Thread(target=sync.automatica, args=("al abrir",), daemon=True)
    hilo.start()
    hilo.join(15)

    servidor = make_server(HOST, PORT, _contar_peticiones(webapp.app), threaded=True)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    print(time.strftime("%Y-%m-%d %H:%M:%S"), "Servidor iniciado en", URL)

    # Ventana flotante nativa del Pomodoro (sin barra de título). tkinter vive en este hilo principal.
    import tkinter as tk
    from flotante import Flotante
    root = tk.Tk()
    root.withdraw()
    flot = Flotante(root, abrir_app=lambda: mostrar_existente(exe))
    webapp.app.config["FLOTANTE"] = flot

    abrir_ventana(exe) if exe else webbrowser.open(URL)
    # Cada ventana de la app avisa al servidor cada 30 s (ver tick() para las condiciones de apagado).
    # (No se espera al proceso de Edge: puede quedarse en segundo plano aunque cierres las ventanas.)
    global _ultima_peticion
    _ultima_peticion = time.time() + 30  # margen para que la primera ventana cargue

    import pomodoro as pomo
    revision = {"t": 0}

    def tick():
        flot.procesar()
        # Se apaga solo cuando de verdad se cerró todo. Edge puede congelar ventanas minimizadas (sin latidos),
        # por eso también se comprueba si quedan ventanas de Taap y si hay un Pomodoro corriendo.
        if time.time() - _ultima_peticion > 300 and not flot.abierta() and time.time() - revision["t"] > 10:
            revision["t"] = time.time()
            if not ventanas_taap() and pomo.get()["estado"] != "run":
                root.quit()
                return
        root.after(250, tick)

    root.after(250, tick)
    root.mainloop()
    sync.automatica("al cerrar")  # sube lo que estudiaste en esta sesión (si está activada)
    servidor.shutdown()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # sin consola: mostrar el error en una ventana y en el log
        import traceback
        traceback.print_exc()
        mensaje(f"No se pudo iniciar la app:\n\n{e}\n\nDetalles en:\n{LOG}", icono=0x10)

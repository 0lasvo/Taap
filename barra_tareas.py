"""Agrupa la ventana de Taap con su icono de la barra de tareas de Windows.

La ventana de la app la dibuja Microsoft Edge (modo --app), así que Windows la atribuye a Edge: aparece
como un botón aparte del Taap anclado y, si se ancla, se ancla un acceso directo a Edge (que al abrirlo sin
el servidor de Taap solo muestra una página de error de Edge).

La solución es el "AppUserModelID" (AUMID), el identificador con el que la barra de tareas agrupa ventanas:
- A Taap.exe y a sus accesos directos (Escritorio, Inicio, barra de tareas) se les pone el AUMID "Taap.App".
- A cada ventana de Taap se le pone el mismo AUMID y, como comando para "volver a abrir", Taap.exe.
Así la ventana se agrupa con el Taap anclado, y anclarla desde la barra ancla Taap.exe, no Edge.

Solo usa ctypes (no necesita pywin32). Fuera de Windows no hace nada.
"""
import os
import sys
import ctypes
import uuid
import threading

AUMID = "Taap.App"
_ES_WIN = os.name == "nt"

if _ES_WIN:
    from ctypes import wintypes, POINTER, byref, c_void_p, c_long

    class GUID(ctypes.Structure):
        _fields_ = [("d1", ctypes.c_uint32), ("d2", ctypes.c_uint16), ("d3", ctypes.c_uint16),
                    ("d4", ctypes.c_ubyte * 8)]

        @classmethod
        def de(cls, texto):
            g = cls()
            ctypes.memmove(byref(g), uuid.UUID(texto).bytes_le, 16)
            return g

    class PROPERTYKEY(ctypes.Structure):
        _fields_ = [("fmtid", GUID), ("pid", wintypes.DWORD)]

    class PROPVARIANT(ctypes.Structure):  # 24 bytes en 64 bits, 16 en 32 bits
        _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort), ("r2", ctypes.c_ushort),
                    ("r3", ctypes.c_ushort), ("val", c_void_p), ("pad", c_void_p)]

    VT_EMPTY, VT_LPWSTR = 0, 31
    _FMT = "{9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3}"
    PK_RELAUNCH_CMD = PROPERTYKEY(GUID.de(_FMT), 2)
    PK_RELAUNCH_ICONO = PROPERTYKEY(GUID.de(_FMT), 3)
    PK_RELAUNCH_NOMBRE = PROPERTYKEY(GUID.de(_FMT), 4)
    PK_ID = PROPERTYKEY(GUID.de(_FMT), 5)
    IID_IPropertyStore = GUID.de("{886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99}")
    CLSID_ShellLink = GUID.de("{00021401-0000-0000-C000-000000000046}")
    IID_IShellLinkW = GUID.de("{000214F9-0000-0000-C000-000000000046}")
    IID_IPersistFile = GUID.de("{0000010b-0000-0000-C000-000000000046}")

    _ole32 = ctypes.windll.ole32
    _shell32 = ctypes.windll.shell32
    _ole32.CoInitializeEx.restype = c_long
    _ole32.CoInitializeEx.argtypes = [c_void_p, wintypes.DWORD]
    _ole32.CoCreateInstance.restype = c_long
    _ole32.CoCreateInstance.argtypes = [POINTER(GUID), c_void_p, wintypes.DWORD, POINTER(GUID), POINTER(c_void_p)]
    _ole32.PropVariantClear.argtypes = [POINTER(PROPVARIANT)]
    _shell32.SHGetPropertyStoreForWindow.restype = c_long
    _shell32.SHGetPropertyStoreForWindow.argtypes = [wintypes.HWND, POINTER(GUID), POINTER(c_void_p)]
    _shell32.SetCurrentProcessExplicitAppUserModelID.argtypes = [wintypes.LPCWSTR]


def _metodo(obj, indice, *argtypes):
    """Método COM número `indice` de la vtable de `obj` (ya enlazado a obj)."""
    vtabla = ctypes.cast(obj, POINTER(POINTER(c_void_p))).contents
    fn = ctypes.WINFUNCTYPE(c_long, c_void_p, *argtypes)(vtabla[indice])
    return lambda *a: fn(obj, *a)


def _liberar(obj):
    if obj:
        _metodo(obj, 2)()  # IUnknown::Release


def _com():
    """Inicializa COM en este hilo. Devuelve True si hay que llamar a CoUninitialize al terminar."""
    return _ole32.CoInitializeEx(None, 2) >= 0  # COINIT_APARTMENTTHREADED (S_FALSE también cuenta)


# --- IPropertyStore: 5 GetValue, 6 SetValue, 7 Commit ---

def _leer(store, clave):
    pv = PROPVARIANT()
    if _metodo(store, 5, POINTER(PROPERTYKEY), POINTER(PROPVARIANT))(byref(clave), byref(pv)) < 0:
        return None
    try:
        return ctypes.wstring_at(pv.val) if pv.vt == VT_LPWSTR and pv.val else None
    finally:
        _ole32.PropVariantClear(byref(pv))


def _escribir(store, clave, texto):
    buf = ctypes.create_unicode_buffer(texto)  # el store copia el valor; buf vive hasta que termina la llamada
    pv = PROPVARIANT()
    pv.vt = VT_LPWSTR
    pv.val = ctypes.addressof(buf)
    return _metodo(store, 6, POINTER(PROPERTYKEY), POINTER(PROPVARIANT))(byref(clave), byref(pv)) >= 0


def _comando_relanzar():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"', f"{sys.executable},0"
    # En desarrollo (python desktop.py): pythonw sin consola + el lanzador
    py = sys.executable
    pyw = os.path.join(os.path.dirname(py), "pythonw.exe")
    lanzador = os.path.join(os.path.dirname(os.path.abspath(__file__)), "desktop.py")
    icono = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "app.ico")
    return f'"{pyw if os.path.exists(pyw) else py}" "{lanzador}"', f"{icono},0"


def marcar_proceso():
    """Pone el AUMID de Taap a este proceso (Taap.exe): la ventana flotante del Pomodoro también se agrupa."""
    if not _ES_WIN:
        return
    try:
        _shell32.SetCurrentProcessExplicitAppUserModelID(AUMID)
    except (AttributeError, OSError):
        pass


def marcar_ventana(hwnd):
    """Hace que una ventana (de Edge) cuente como de Taap en la barra de tareas. Si ya lo está no hace nada,
    así que se puede llamar a menudo (Edge podría volver a poner su propio identificador)."""
    if not _ES_WIN:
        return False
    inicializado = _com()
    store = c_void_p()
    try:
        if _shell32.SHGetPropertyStoreForWindow(hwnd, byref(IID_IPropertyStore), byref(store)) < 0:
            return False
        if _leer(store, PK_ID) == AUMID:
            return True
        comando, icono = _comando_relanzar()
        # Los datos para "volver a abrir" van antes que el ID: Windows los lee cuando cambia el ID.
        _escribir(store, PK_RELAUNCH_CMD, comando)
        _escribir(store, PK_RELAUNCH_NOMBRE, "Taap")
        _escribir(store, PK_RELAUNCH_ICONO, icono)
        return _escribir(store, PK_ID, AUMID)
    except OSError:
        return False
    finally:
        _liberar(store)
        if inicializado:
            _ole32.CoUninitialize()


def _carpetas_accesos():
    appdata = os.environ.get("APPDATA", "")
    perfil = os.environ.get("USERPROFILE", "")
    carpetas = [os.path.join(appdata, "Microsoft", "Internet Explorer", "Quick Launch", "User Pinned", "TaskBar"),
                os.path.join(appdata, "Microsoft", "Internet Explorer", "Quick Launch", "User Pinned", "StartMenu"),
                os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs"),
                os.path.join(perfil, "Desktop")]
    onedrive = os.environ.get("OneDrive")
    if onedrive:
        carpetas += [os.path.join(onedrive, "Desktop"), os.path.join(onedrive, "Escritorio")]
    return [c for c in carpetas if c and os.path.isdir(c)]


def _arreglar_acceso(ruta, exe):
    link = c_void_p()
    pfile = c_void_p()
    store = c_void_p()
    try:
        if _ole32.CoCreateInstance(byref(CLSID_ShellLink), None, 1, byref(IID_IShellLinkW), byref(link)) < 0:
            return False
        qi = _metodo(link, 0, POINTER(GUID), POINTER(c_void_p))
        if qi(byref(IID_IPersistFile), byref(pfile)) < 0:
            return False
        if _metodo(pfile, 5, wintypes.LPCWSTR, wintypes.DWORD)(ruta, 2) < 0:  # Load(STGM_READWRITE)
            return False
        destino = ctypes.create_unicode_buffer(1024)
        _metodo(link, 3, wintypes.LPWSTR, ctypes.c_int, c_void_p, wintypes.DWORD)(destino, 1024, None, 0)  # GetPath
        if os.path.normcase(os.path.abspath(destino.value or "")) != os.path.normcase(exe):
            return False
        if qi(byref(IID_IPropertyStore), byref(store)) < 0 or _leer(store, PK_ID) == AUMID:
            return False
        if not _escribir(store, PK_ID, AUMID) or _metodo(store, 7)() < 0:  # Commit
            return False
        if _metodo(pfile, 6, wintypes.LPCWSTR, wintypes.BOOL)(None, True) < 0:  # Save
            return False
        _shell32.SHChangeNotify(0x2000, 0x0005, ctypes.c_wchar_p(ruta), None)  # SHCNE_UPDATEITEM, SHCNF_PATHW
        return True
    except OSError:
        return False
    finally:
        for o in (store, pfile, link):
            _liberar(o)


def arreglar_accesos_directos():
    """Pone el AUMID de Taap a los accesos directos a este Taap.exe (anclado en la barra, Inicio, Escritorio),
    incluidos los que la persona creó a mano. Solo en el .exe; tarda unos milisegundos."""
    if not (_ES_WIN and getattr(sys, "frozen", False)):
        return []
    exe = os.path.normcase(os.path.abspath(sys.executable))
    inicializado = _com()
    arreglados = []
    try:
        for carpeta in _carpetas_accesos():
            for raiz, _, archivos in os.walk(carpeta):
                for nombre in archivos:
                    if nombre.lower().endswith(".lnk") and "taap" in nombre.lower():
                        ruta = os.path.join(raiz, nombre)
                        if _arreglar_acceso(ruta, exe):
                            arreglados.append(ruta)
    finally:
        if inicializado:
            _ole32.CoUninitialize()
    return arreglados


def preparar():
    """Al arrancar Taap: identifica el proceso y arregla los accesos directos en segundo plano."""
    marcar_proceso()

    def _hilo():
        for ruta in arreglar_accesos_directos():
            print("Acceso directo asociado a Taap:", ruta)

    threading.Thread(target=_hilo, daemon=True).start()

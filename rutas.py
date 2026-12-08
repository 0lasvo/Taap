r"""Rutas de archivos de Taap: funciona igual como proyecto (python desktop.py) y como ejecutable (PyInstaller).

- RECURSOS: plantillas, estilos, el mazo y los ejemplos. En el .exe están dentro del paquete (sys._MEIPASS).
- DATOS: base de datos, respaldos e instance/. Como ejecutable: %LOCALAPPDATA%\Taap (se conservan aunque
  reinstales o muevas el .exe). Como proyecto: la misma carpeta si ya existe; si no, la del proyecto.
  Las versiones anteriores se llamaban "Plan de Inglés C2" y guardaban en %LOCALAPPDATA%\PlanInglesC2:
  esa carpeta se renombra sola a Taap la primera vez.
  Se puede forzar otra carpeta con la variable de entorno TAAP_DATOS.
"""
import os
import sys

NOMBRE = "Taap"
VERSION = "2.4.0"

PROYECTO = os.path.dirname(os.path.abspath(__file__))
CONGELADO = getattr(sys, "frozen", False)
RECURSOS = getattr(sys, "_MEIPASS", PROYECTO)
_LOCAL = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
APPDATA = os.path.join(_LOCAL, "Taap")
APPDATA_ANTIGUA = os.path.join(_LOCAL, "PlanInglesC2")


def _migrar_carpeta_antigua():
    if os.path.exists(APPDATA) or not os.path.isdir(APPDATA_ANTIGUA):
        return
    try:
        os.rename(APPDATA_ANTIGUA, APPDATA)
    except OSError:  # en uso (p. ej. la versión anterior está abierta): se sigue usando la carpeta antigua
        pass


def _datos():
    forzada = os.environ.get("TAAP_DATOS") or os.environ.get("PLAN_INGLES_DATOS")
    if forzada:
        return forzada
    _migrar_carpeta_antigua()
    for carpeta in (APPDATA, APPDATA_ANTIGUA):  # la antigua solo si no se pudo renombrar
        if os.path.exists(os.path.join(carpeta, "datos", "plan_ingles.db")):
            return carpeta
    return APPDATA if CONGELADO else PROYECTO


DATOS = _datos()
os.makedirs(DATOS, exist_ok=True)

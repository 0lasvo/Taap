r"""Copia tus datos del proyecto (datos\plan_ingles.db e instance\) a la carpeta que usa el ejecutable:
%LOCALAPPDATA%\Taap. Solo copia si allí todavía no hay una base de datos (nunca sobrescribe)."""
import os
import shutil
import sqlite3

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESTINO = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "Taap")

origen_db = os.path.join(RAIZ, "datos", "plan_ingles.db")
destino_db = os.path.join(DESTINO, "datos", "plan_ingles.db")

antigua = os.path.join(os.path.dirname(DESTINO), "PlanInglesC2", "datos", "plan_ingles.db")
if os.path.exists(destino_db) or os.path.exists(antigua):  # la app renombra sola la carpeta antigua
    print(f"Ya existen datos en {DESTINO}: no se copia nada (tus datos de la app no se tocan).")
elif not os.path.exists(origen_db):
    print("No hay datos en el proyecto: la app empezará vacía y te pedirá crear tu usuario.")
else:
    os.makedirs(os.path.dirname(destino_db), exist_ok=True)
    src, dst = sqlite3.connect(origen_db), sqlite3.connect(destino_db)
    with dst:
        src.backup(dst)  # copia consistente aunque la base esté abierta
    src.close()
    dst.close()
    inst = os.path.join(RAIZ, "instance")
    if os.path.isdir(inst):
        shutil.copytree(inst, os.path.join(DESTINO, "instance"), dirs_exist_ok=True)
    print(f"Datos copiados a {DESTINO} (base de datos, usuario y contraseña).")

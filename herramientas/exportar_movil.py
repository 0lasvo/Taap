"""Genera los datos de la app del iPhone (movil/mazo.json) a partir de las mismas fuentes que Taap de escritorio.

Uso:  python herramientas/exportar_movil.py

- movil/mazo.json: palabras del mazo (con IPA, modos de empleo, regla y falso amigo) y sus ejemplos.
- movil/contenido.json: curso de gramática y audios de comprensión auditiva.
- movil/icons/: íconos de la app.
- Actualiza VERSION en movil/sw.js para que los iPhone descarguen la versión nueva.
El mazo se construye en una base temporal (no toca tus datos): igual que una instalación nueva de Taap.
"""
import hashlib
import json
import os
import shutil
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOVIL = os.path.join(RAIZ, "movil")
TMP = tempfile.mkdtemp(prefix="taap_movil_")
os.environ["TAAP_DATOS"] = TMP  # antes de importar db: base temporal, no la tuya
sys.path.insert(0, RAIZ)

import db  # noqa: E402
import formas as F  # noqa: E402
import ipa  # noqa: E402
import reglas as R  # noqa: E402
import vocab  # noqa: E402


def mazo():
    db.init()
    with db.conn() as c:
        filas = c.execute("""SELECT id, palabra, alternativas, tipo, nivel, traduccion, revisada, orden, formas
                             FROM palabras WHERE propia = 0 ORDER BY orden""").fetchall()
        ejemplos = {}
        for r in c.execute("SELECT palabra_id, orden, en, es, forma FROM ejemplos ORDER BY palabra_id, orden"):
            ejemplos.setdefault(r["palabra_id"], []).append([r["en"], r["es"], r["forma"], r["orden"]])
    palabras, reglas_usadas = [], {}
    for r in filas:
        f = F.cargar(r["formas"])
        rid = R.regla_para(f) if f else None
        if rid:
            reglas_usadas[rid] = R.resumen(rid)
        p = {"i": r["id"], "w": r["palabra"], "l": r["nivel"], "o": r["orden"], "t": vocab._split(r["traduccion"])}
        if r["alternativas"]:
            p["a"] = r["alternativas"]
        if r["tipo"]:
            p["p"] = r["tipo"]
        if r["revisada"]:
            p["r"] = 1
        pron = ipa.de(r["palabra"])
        if pron:
            p["ip"] = pron
        m = F.modos(f)
        if m:
            p["m"] = m
        if rid:
            p["rg"] = rid
        fa = R.FALSOS_AMIGOS.get(r["palabra"].lower())
        if fa:
            p["fa"] = fa
        if r["id"] in ejemplos:
            p["e"] = ejemplos[r["id"]]
        palabras.append(p)
    return {"palabras": palabras, "reglas": reglas_usadas, "niveles": vocab.LEVELS}


def contenido():
    """Curso de gramática y comprensión auditiva (mismos archivos que la versión de escritorio)."""
    import escucha_datos
    import gramatica_datos
    return {"gramatica": gramatica_datos.LECCIONES, "escucha": escucha_datos.AUDIOS}


def iconos():
    sys.path.insert(0, os.path.join(RAIZ, "herramientas"))
    import generar_icono as gi
    os.makedirs(os.path.join(MOVIL, "icons"), exist_ok=True)
    for n in (180, 192, 512):
        with open(os.path.join(MOVIL, "icons", f"icon-{n}.png"), "wb") as f:
            f.write(gi.png(n))


def version():
    """Hash de todos los archivos de la app: si cambia algo, el iPhone descarga la versión nueva."""
    h = hashlib.sha1()
    for base, _, archivos in sorted(os.walk(MOVIL)):
        for a in sorted(archivos):
            if a == "sw.js":
                continue
            ruta = os.path.join(base, a)
            h.update(os.path.relpath(ruta, MOVIL).encode())
            with open(ruta, "rb") as f:
                h.update(f.read())
    v = h.hexdigest()[:12]
    sw = os.path.join(MOVIL, "sw.js")
    with open(sw, encoding="utf-8") as f:
        txt = f.read()
    import re
    txt = re.sub(r"const VERSION = '[^']*';", f"const VERSION = '{v}';", txt, count=1)
    with open(sw, "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)
    return v


if __name__ == "__main__":
    try:
        datos = mazo()
        ruta = os.path.join(MOVIL, "mazo.json")  # no en una carpeta «datos/»: .gitignore la excluye (son tus datos en la PC)
        with open(ruta, "w", encoding="utf-8", newline="\n") as f:
            json.dump(datos, f, ensure_ascii=False, separators=(",", ":"))
        with open(os.path.join(MOVIL, "contenido.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(contenido(), f, ensure_ascii=False, separators=(",", ":"))
        iconos()
        v = version()
        print(f"Mazo: {len(datos['palabras'])} palabras ({os.path.getsize(ruta) // 1024} KB) · versión {v}")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)

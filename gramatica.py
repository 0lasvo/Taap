"""Curso de gramática A1–C2: lecciones (gramatica_datos.py), avance y minutos al registro."""
import datetime as dt

import datos
from db import conn
from gramatica_datos import LECCIONES

NIVELES = ["A1", "A2", "B1", "B2", "C1", "C2"]
APROBADA = 80  # % a partir del cual una lección cuenta como dominada
_POR_ID = {l["id"]: l for l in LECCIONES}


def tablas():
    with conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS gramatica_hecha (
          id INTEGER PRIMARY KEY,
          leccion TEXT NOT NULL,
          fecha TEXT NOT NULL CHECK (date(fecha) = fecha),
          aciertos INTEGER NOT NULL,
          total INTEGER NOT NULL,
          segundos INTEGER NOT NULL DEFAULT 0
        )""")


def _avance():
    """{leccion: {"mejor": %, "veces": n, "ultima": fecha}}"""
    with conn() as c:
        return {r["leccion"]: {"mejor": round(100 * r["mejor"]), "veces": r["veces"], "ultima": r["ultima"]}
                for r in c.execute("""SELECT leccion, MAX(aciertos * 1.0 / total) AS mejor, COUNT(*) AS veces,
                                             MAX(fecha) AS ultima FROM gramatica_hecha WHERE total > 0 GROUP BY leccion""")}


def curso():
    """Lecciones agrupadas por nivel con su avance, y un resumen por nivel."""
    av = _avance()
    por_nivel = {n: [] for n in NIVELES}
    for l in LECCIONES:
        a = av.get(l["id"])
        por_nivel[l["nivel"]].append({"id": l["id"], "titulo": l["titulo"], "resumen": l["resumen"],
                                      "ejercicios": len(l["ejercicios"]), "avance": a,
                                      "dominada": bool(a and a["mejor"] >= APROBADA)})
    resumen = {n: {"total": len(ls), "dominadas": sum(x["dominada"] for x in ls)} for n, ls in por_nivel.items()}
    return por_nivel, resumen


def siguiente_recomendada(nivel_actual=None):
    """La primera lección no dominada desde el nivel del alumno (o desde A1)."""
    av = _avance()
    inicio = NIVELES.index(nivel_actual) if nivel_actual in NIVELES else 0
    orden = [l for l in LECCIONES if NIVELES.index(l["nivel"]) >= inicio] + \
            [l for l in LECCIONES if NIVELES.index(l["nivel"]) < inicio]
    for l in orden:
        a = av.get(l["id"])
        if not (a and a["mejor"] >= APROBADA):
            return l
    return None


def leccion(lid):
    l = _POR_ID.get(lid)
    if not l:
        return None
    i = LECCIONES.index(l)
    return {**l, "avance": _avance().get(lid),
            "anterior": LECCIONES[i - 1]["id"] if i > 0 else None,
            "siguiente": LECCIONES[i + 1]["id"] if i + 1 < len(LECCIONES) else None,
            "siguiente_titulo": LECCIONES[i + 1]["titulo"] if i + 1 < len(LECCIONES) else None}


def guardar(lid, aciertos, total, segundos, pomodoro_activo=False, hoy=None):
    """Guarda un intento y suma sus minutos a «Gramática» (salvo que ya los cuente el Pomodoro)."""
    hoy = hoy or dt.date.today()
    if lid not in _POR_ID or total <= 0:
        return None
    aciertos = max(0, min(total, aciertos))
    with conn() as c:
        c.execute("INSERT INTO gramatica_hecha (leccion, fecha, aciertos, total, segundos) VALUES (?, ?, ?, ?, ?)",
                  (lid, hoy.isoformat(), aciertos, total, segundos))
    minutos = max(1, round(segundos / 60)) if segundos >= 30 else 0
    if minutos and not pomodoro_activo:
        datos.registro_sumar(hoy, "gramatica", min(minutos, 240))
    else:
        minutos = 0
    pct = round(100 * aciertos / total)
    return {"porcentaje": pct, "dominada": pct >= APROBADA, "minutos": minutos,
            "mejor": _avance().get(lid, {}).get("mejor", pct)}

"""Comprensión auditiva: diálogos por nivel (escucha_datos.py), resultados y minutos de Listening."""
import datetime as dt

import datos
from db import conn
from escucha_datos import AUDIOS

NIVELES = ["A1", "A2", "B1", "B2", "C1", "C2"]
_POR_ID = {a["id"]: a for a in AUDIOS}


def tablas():
    with conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS escuchas_hechas (
          id INTEGER PRIMARY KEY,
          audio TEXT NOT NULL,
          fecha TEXT NOT NULL CHECK (date(fecha) = fecha),
          aciertos INTEGER NOT NULL,
          total INTEGER NOT NULL,
          escuchas INTEGER NOT NULL DEFAULT 1,
          segundos INTEGER NOT NULL DEFAULT 0
        )""")


def _hechos():
    with conn() as c:
        return {r["audio"]: {"mejor": round(100 * r["mejor"]), "veces": r["veces"]}
                for r in c.execute("""SELECT audio, MAX(aciertos * 1.0 / total) AS mejor, COUNT(*) AS veces
                                      FROM escuchas_hechas WHERE total > 0 GROUP BY audio""")}


def lista():
    h = _hechos()
    out = {n: [] for n in NIVELES}
    for a in AUDIOS:
        palabras = sum(len(t.split()) for _, t in a["lineas"])
        out[a["nivel"]].append({"id": a["id"], "titulo": a["titulo"], "contexto": a["contexto"],
                                "voces": len(a["hablantes"]), "segundos": round(palabras / 2.3), "hecho": h.get(a["id"])})
    return out


def audio(aid):
    a = _POR_ID.get(aid)
    if not a:
        return None
    i = AUDIOS.index(a)
    return {**a, "hecho": _hechos().get(aid), "siguiente": AUDIOS[i + 1]["id"] if i + 1 < len(AUDIOS) else None}


def guardar(aid, aciertos, total, escuchas, segundos, pomodoro_activo=False, hoy=None):
    hoy = hoy or dt.date.today()
    if aid not in _POR_ID or total <= 0:
        return None
    with conn() as c:
        c.execute("""INSERT INTO escuchas_hechas (audio, fecha, aciertos, total, escuchas, segundos)
                     VALUES (?, ?, ?, ?, ?, ?)""", (aid, hoy.isoformat(), max(0, min(total, aciertos)), total, max(1, escuchas), segundos))
    minutos = max(1, round(segundos / 60)) if segundos >= 30 else 0
    if minutos and not pomodoro_activo:
        datos.registro_sumar(hoy, "listening", min(minutos, 240))
    else:
        minutos = 0
    return {"porcentaje": round(100 * aciertos / total), "minutos": minutos}

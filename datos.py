"""Datos del plan (config, registro diario, tests, logros) sobre SQLite."""
import datetime as dt

from db import conn, iso, SKILL_KEYS

SKILLS = [
    ("vocab", "Vocabulario"),
    ("listening", "Listening"),
    ("reading", "Reading"),
    ("speaking", "Speaking"),
    ("writing", "Writing"),
    ("gramatica", "Gramática"),
    ("pasivo", "Pasivo (series/podcast)"),
]
FASES = ["Fase 0", "Fase 1", "Fase 2", "Fase 3", "Fase 4"]
LEVELS = ["Cero", "A1", "A2", "B1", "B2", "C1", "C2"]
# Horas acumuladas aproximadas (estimaciones de "guided learning hours" de Cambridge English)
LEVEL_HOURS = {"Cero": 0, "A1": 90, "A2": 190, "B1": 375, "B2": 550, "C1": 750, "C2": 1100}


def to_date(v):
    s = iso(v)
    return dt.date.fromisoformat(s) if s else None


def to_int(v):
    try:
        return int(float(v)) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


# ---------------- Config ----------------
def get_config():
    with conn() as c:
        raw = {r["clave"]: r["valor"] for r in c.execute("SELECT clave, valor FROM config")}
    return {
        "fecha_inicio": to_date(raw.get("fecha_inicio")) or dt.date.today(),
        "meta_diaria": to_int(raw.get("meta_diaria")) or 120,
        "minimo_diario": to_int(raw.get("minimo_diario")) or 20,
        "nivel_actual": raw.get("nivel_actual") if raw.get("nivel_actual") in LEVELS else "A2",
    }


def set_config(**kv):
    with conn() as c:
        for k, v in kv.items():
            if v is not None:
                c.execute("INSERT OR REPLACE INTO config VALUES (?, ?)", (k, iso(v) if isinstance(v, dt.date) else str(v)))


# ---------------- Registro diario ----------------
def _reg(row):
    e = dict(row)
    e["fecha"] = dt.date.fromisoformat(e["fecha"])
    e["anki_nuevas"] = e.pop("palabras_nuevas")  # nombre usado por las plantillas
    return e


def registro_all():
    with conn() as c:
        return [_reg(r) for r in c.execute("SELECT * FROM registro ORDER BY fecha")]


def registro_get(fecha):
    with conn() as c:
        r = c.execute("SELECT * FROM registro WHERE fecha = ?", (iso(fecha),)).fetchone()
    return _reg(r) if r else None


def marca():
    """Versión de una fila de registro: cambia en cada escritura (bloqueo optimista)."""
    return dt.datetime.now().isoformat(timespec="microseconds")


def registro_upsert(e, version=None):
    """Guarda el día completo. Si se pasa `version` y el día cambió desde que se leyó (por ejemplo, el Pomodoro
    sumó minutos mientras editabas el formulario), NO sobrescribe y devuelve False."""
    cols = ["fecha", "fase", *SKILL_KEYS, "palabras_nuevas", "energia", "notas", "actualizado"]
    vals = [iso(e["fecha"]), e.get("fase", ""), *[int(e.get(k) or 0) for k in SKILL_KEYS],
            e.get("anki_nuevas"), e.get("energia"), e.get("notas", ""), marca()]
    with conn() as c:
        if version is not None:
            r = c.execute("SELECT actualizado FROM registro WHERE fecha = ?", (iso(e["fecha"]),)).fetchone()
            if r is not None and r["actualizado"] != version:
                return False
        c.execute(f"INSERT OR REPLACE INTO registro ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})", vals)
    return True


def registro_delete(fecha):
    with conn() as c:
        c.execute("DELETE FROM registro WHERE fecha = ?", (iso(fecha),))


def ultima_fase():
    with conn() as c:
        r = c.execute("SELECT fase FROM registro WHERE fase <> '' ORDER BY fecha DESC LIMIT 1").fetchone()
    return r["fase"] if r else "Fase 1"


def registro_sumar_vocab(fecha, minutos, nuevas):
    """Suma minutos de vocabulario y palabras nuevas al día (crea el día si no existe)."""
    with conn() as c:
        c.execute("INSERT OR IGNORE INTO registro (fecha, fase) VALUES (?, ?)", (iso(fecha), ultima_fase()))
        c.execute("""UPDATE registro SET vocab = MIN(1440, vocab + ?),
                     palabras_nuevas = COALESCE(palabras_nuevas, 0) + ?, actualizado = ? WHERE fecha = ?""",
                  (minutos, nuevas, marca(), iso(fecha)))


def registro_sumar(fecha, habilidad, minutos):
    """Suma minutos a una habilidad del día (crea el día si no existe)."""
    if habilidad not in SKILL_KEYS or minutos <= 0:
        return
    with conn() as c:
        c.execute("INSERT OR IGNORE INTO registro (fecha, fase) VALUES (?, ?)", (iso(fecha), ultima_fase()))
        c.execute(f"UPDATE registro SET {habilidad} = MIN(1440, {habilidad} + ?), actualizado = ? WHERE fecha = ?",
                  (minutos, marca(), iso(fecha)))


# ---------------- Pomodoro ----------------
def pomodoro_registrar(pid, fecha, inicio, fin, habilidad, minutos, completo):
    """Guarda un bloque y suma sus minutos al registro. Devuelve False si ese bloque ya estaba guardado."""
    with conn() as c:
        cur = c.execute("""INSERT OR IGNORE INTO pomodoros (id, fecha, inicio, fin, habilidad, minutos, completo)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""", (pid, iso(fecha), inicio, fin, habilidad, minutos, 1 if completo else 0))
        nuevo = cur.rowcount == 1
    if nuevo:
        registro_sumar(fecha, habilidad, minutos)
    return nuevo


def pomodoros_del_dia(fecha):
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM pomodoros WHERE fecha = ? ORDER BY fin DESC", (iso(fecha),))]


# ---------------- Tests ----------------
def tests_all():
    with conn() as c:
        rows = c.execute("SELECT * FROM tests ORDER BY fecha DESC, id DESC").fetchall()
    return [{**dict(r), "fecha": dt.date.fromisoformat(r["fecha"])} for r in rows]


def test_add(fecha, test, puntaje, nivel, habilidad, notas):
    with conn() as c:
        c.execute("INSERT INTO tests (fecha, test, puntaje, nivel, habilidad, notas) VALUES (?, ?, ?, ?, ?, ?)",
                  (iso(fecha), test, puntaje, nivel, habilidad, notas))


def test_delete(test_id):
    with conn() as c:
        c.execute("DELETE FROM tests WHERE id = ?", (test_id,))


# ---------------- Logros ----------------
def logros_all():
    with conn() as c:
        rows = c.execute("SELECT * FROM logros ORDER BY id").fetchall()
    return [{"id": r["id"], "nivel": r["nivel"], "logro": r["logro"], "hecho": r["hecho_en"] is not None,
             "fecha": dt.date.fromisoformat(r["hecho_en"]) if r["hecho_en"] else None} for r in rows]


def logro_toggle(logro_id):
    """Marca/desmarca un logro. Devuelve (logro, ahora_hecho) o None."""
    with conn() as c:
        r = c.execute("SELECT * FROM logros WHERE id = ?", (logro_id,)).fetchone()
        if not r:
            return None
        nuevo = None if r["hecho_en"] else dt.date.today().isoformat()
        c.execute("UPDATE logros SET hecho_en = ? WHERE id = ?", (nuevo, logro_id))
    return r["logro"], nuevo is not None


def logro_add(nivel, texto):
    with conn() as c:
        c.execute("INSERT INTO logros (nivel, logro) VALUES (?, ?)", (nivel, texto))


# ---------------- Vista completa (para estadísticas) ----------------
def load():
    return {"config": get_config(), "registro": registro_all(), "tests": tests_all(), "logros": logros_all()}

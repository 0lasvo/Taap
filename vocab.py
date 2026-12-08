"""Vocabulario con repaso espaciado sobre SQLite. Algoritmo: FSRS-6 (librería `fsrs`, la misma base que usa Anki);
si la librería no está instalada se usa un SM-2 corregido.

Lista de palabras por nivel: CEFR-J Wordlist v1.5 (Tono Laboratory, TUFS) y
Octanove Vocabulary Profile C1/C2 v1.0 (CC BY-SA 4.0).
Traducciones: FreeDict/WikDict eng-spa (CC BY-SA 4.0); A1 y A2 revisadas a mano.
"""
import secrets
import datetime as dt

import formas as F
import ipa
import reglas as R
from db import conn

LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]
MASTER_DAYS = 21  # intervalo a partir del cual una palabra cuenta como "dominada"
ATASCADA = 4      # fallos a partir de los cuales una palabra está "atascada" (leech)
TR_SQL = "COALESCE(p.traduccion_usuario, p.traduccion)"
STATUS_SQL = f"""CASE WHEN g.palabra_id IS NULL THEN 'nueva'
     WHEN g.estado = 'conocida' OR (g.estado = 'repaso' AND g.intervalo >= {MASTER_DAYS}) THEN 'dominada'
     ELSE 'aprendiendo' END"""


def _split(s):
    return [t.strip() for t in (s or "").split(";") if t.strip()]


# ---------------- Config ----------------
def get_config():
    with conn() as c:
        raw = {r["clave"]: r["valor"] for r in c.execute("SELECT * FROM config WHERE clave LIKE 'vocab_%'")}
    return {"nuevas_dia": int(raw.get("vocab_nuevas_dia", 15)),
            "nivel_inicio": raw.get("vocab_nivel_inicio", "A1") if raw.get("vocab_nivel_inicio") in LEVELS else "A1",
            "audio_auto": int(raw.get("vocab_audio_auto", 1))}


def set_config(nuevas_dia=None, nivel_inicio=None, audio_auto=None):
    vals = {}
    if nuevas_dia is not None:
        vals["vocab_nuevas_dia"] = max(0, min(200, nuevas_dia))
    if nivel_inicio in LEVELS:
        vals["vocab_nivel_inicio"] = nivel_inicio
    if audio_auto is not None:
        vals["vocab_audio_auto"] = 1 if audio_auto else 0
    with conn() as c:
        c.executemany("INSERT OR REPLACE INTO config VALUES (?, ?)", [(k, str(v)) for k, v in vals.items()])


# ---------------- Repaso espaciado ----------------
def _fmt(days):
    if days <= 0:
        return "hoy"
    if days < 30:
        return f"{days} d"
    if days < 365:
        return f"{round(days / 30)} m"
    return f"{round(days / 365, 1)} a"


CONOCIDA_DIAS = 90   # «Ya la sé»: se comprueba a los 90 días (antes: nunca más)
LAPSO = 0.2          # tras un olvido, la palabra conserva el 20 % de su intervalo


def _fuzz(iv, cid, today):
    """±5 % estable (mismo resultado en la vista previa y al responder) para que los repasos no se amontonen."""
    if iv < 3 or not cid:
        return iv
    import zlib
    f = 0.95 + (zlib.crc32(f"{cid}:{today.isoformat()}".encode()) % 1000) / 10000
    return max(1, round(iv * f))


def _schedule_sm2(p, g, today, cid=""):
    """Calcula el nuevo estado (SM-2 ajustado). p: progreso o None si es nueva. g: 0 = ya la sé, 1 = otra vez,
    2 = difícil, 3 = bien, 4 = fácil."""
    p = dict(p) if p else {"estado": "nueva", "intervalo": 0, "facilidad": 2.5, "repeticiones": 0, "fallos": 0}
    p.setdefault("lapso", 0)
    ef, iv = p["facilidad"], p["intervalo"]
    if g == 0:
        iv = _fuzz(CONOCIDA_DIAS, cid, today)
        p.update(estado="conocida", proxima=(today + dt.timedelta(days=iv)).isoformat())
    elif g == 1:
        if p["repeticiones"] > 0:
            p["fallos"] += 1
            ef = max(1.3, ef - 0.2)
            if iv >= 1:  # olvido de una palabra que ya repasabas: al reaprenderla no vuelve a cero
                p["lapso"] = max(1, round(iv * LAPSO))
        iv = 0
        p.update(estado="aprendiendo", proxima=today.isoformat())
    else:
        if iv < 1:  # aprendiendo (nueva o tras un olvido)
            iv = max({2: 1, 3: 2, 4: 4}[g], round(p["lapso"] * {2: 1, 3: 1, 4: 1.5}[g]))
            p["lapso"] = 0
        else:
            atraso = 0
            if p.get("proxima"):
                try:
                    atraso = max(0, (today - dt.date.fromisoformat(p["proxima"])).days)
                except ValueError:
                    atraso = 0
            if g == 2:  # repasar tarde y aun así recordarla cuenta a tu favor
                iv, ef = max(iv + 1, round((iv + atraso / 4) * 1.2)), max(1.3, ef - 0.15)
            elif g == 3:
                iv = max(iv + 1, round((iv + atraso / 2) * ef))
            else:
                iv, ef = max(iv + 2, round((iv + atraso) * ef * 1.3)), ef + 0.15
        iv = _fuzz(min(iv, 3650), cid, today)
        p.update(estado="repaso", proxima=(today + dt.timedelta(days=iv)).isoformat())
    if g != 0:
        p["repeticiones"] += 1
    p.update(intervalo=iv, facilidad=round(ef, 3), ultima=today.isoformat())
    return p


# ---- FSRS ----
# Pasos de aprendizaje vacíos: Taap trabaja por días. «Otra vez» deja la palabra para hoy (la sesión la repite)
# y FSRS guarda lo que aprendió del olvido (estabilidad y dificultad nuevas).
try:
    from fsrs import Scheduler as _Scheduler, Card as _Card, Rating as _Rating, State as _State
    RETENCION = 0.9  # probabilidad de recordar la palabra el día que vuelve
    FSRS = _Scheduler(desired_retention=RETENCION, learning_steps=(), relearning_steps=(),
                      maximum_interval=3650, enable_fuzzing=False)
except ImportError:  # pragma: no cover
    FSRS = None
ALGORITMO = "FSRS" if FSRS else "SM-2"


def _utc(d):
    return dt.datetime(d.year, d.month, d.day, 12, tzinfo=dt.timezone.utc)


def _fecha(v):
    try:
        return dt.date.fromisoformat(v) if v else None
    except ValueError:
        return None


def _tarjeta_fsrs(p, today):
    """Card de FSRS a partir del progreso guardado. Las palabras que venían de SM-2 se convierten la primera vez:
    estabilidad ≈ intervalo actual (con FSRS, el intervalo es el tiempo en que la recordarías al 90 %)."""
    s, d = p.get("estabilidad"), p.get("dificultad")
    if s is None or d is None:
        if not p.get("repeticiones"):  # nunca respondida (nueva, o agregada desde una lectura)
            return _Card()
        iv = p.get("intervalo") or 0
        s = float(iv if iv >= 1 else max(p.get("lapso") or 0, 0.5))
        d = min(10.0, max(1.0, 5 + (2.5 - (p.get("facilidad") or 2.5)) * 4))
    ultima = _fecha(p.get("ultima"))
    if not ultima:
        prox = _fecha(p.get("proxima")) or today
        ultima = prox - dt.timedelta(days=p.get("intervalo") or 0)
    return _Card(state=_State.Review, stability=float(s), difficulty=float(d),
                 due=_utc(_fecha(p.get("proxima")) or today), last_review=_utc(min(ultima, today)))


def _fsrs(p, today):
    """{calificación: (card, intervalo)} para Otra vez/Difícil/Bien/Fácil, con Difícil < Bien < Fácil."""
    base = _tarjeta_fsrs(p, today)
    out = {}
    for g in (1, 2, 3, 4):
        card, _ = FSRS.review_card(base, _Rating(g), _utc(today))
        out[g] = [card, max(1, (card.due.date() - today).days)]
    out[3][1] = max(out[3][1], out[2][1] + (1 if out[2][1] >= 2 else 0))
    out[4][1] = max(out[4][1], out[3][1] + 1)
    return out


def schedule(p, g, today, cid=""):
    """Calcula el nuevo estado. p: progreso o None si es nueva. g: 0 = ya la sé, 1 = otra vez,
    2 = difícil, 3 = bien, 4 = fácil."""
    if FSRS is None:
        return _schedule_sm2(p, g, today, cid)
    p = dict(p) if p else {"estado": "nueva", "intervalo": 0, "facilidad": 2.5, "repeticiones": 0, "fallos": 0}
    p.setdefault("lapso", 0)
    if g == 0:
        iv = _fuzz(CONOCIDA_DIAS, cid, today)
        facil = _fsrs({"estado": "nueva"}, today)[4][0]
        p.update(estado="conocida", proxima=(today + dt.timedelta(days=iv)).isoformat(),
                 estabilidad=max(p.get("estabilidad") or 0, float(CONOCIDA_DIAS)),
                 dificultad=p.get("dificultad") or round(facil.difficulty, 4))
    else:
        card, iv = _fsrs(p, today)[g]
        p.update(estabilidad=round(card.stability, 4), dificultad=round(card.difficulty, 4))
        if g == 1:
            if p["repeticiones"] > 0:
                p["fallos"] += 1
            iv = 0
            p.update(estado="aprendiendo", proxima=today.isoformat())
        else:
            iv = _fuzz(min(iv, 3650), cid, today)
            p.update(estado="repaso", proxima=(today + dt.timedelta(days=iv)).isoformat(), lapso=0)
        p["repeticiones"] += 1
    p.update(intervalo=iv, ultima=today.isoformat())
    return p


def recuerdo(p, today=None):
    """Probabilidad (0-100) de que hoy recuerdes la palabra, según FSRS. None si no aplica."""
    if FSRS is None or not p or p.get("estabilidad") is None:
        return None
    today = today or dt.date.today()
    return round(100 * FSRS.get_card_retrievability(_tarjeta_fsrs(p, today), _utc(today)))


def _previews(p, today, cid=""):
    return {str(g): _fmt(schedule(p, g, today, cid)["intervalo"]) if g > 1 else "<1 min" for g in (1, 2, 3, 4)}


def _card(row, today):
    p = None
    if row["estado"]:
        p = {k: row[k] for k in ("estado", "intervalo", "facilidad", "repeticiones", "fallos", "proxima", "lapso",
                                 "ultima", "estabilidad", "dificultad")}
    return {"id": row["id"], "w": row["palabra"], "ipa": ipa.de(row["palabra"]), "alt": row["alternativas"], "pos": row["tipo"], "lvl": row["nivel"],
            "tr": _split(row["tr"]), "auto": not (row["revisada"] or row["traduccion_usuario"]),
            "mine": bool(row["propia"]), "nueva": p is None, "prev": _previews(p, today, row["id"]),
            "iv": (p or {}).get("intervalo") or 0, "fallos": (p or {}).get("fallos") or 0,
            "atascada": ((p or {}).get("fallos") or 0) >= ATASCADA, "frase": row["frase_usuario"] or "",
            "reportada": bool(row["reportada"]),
            "modos": F.modos(F.cargar(row["formas"])),
            "regla": R.resumen(R.regla_para(F.cargar(row["formas"])) or ""),
            "falso_amigo": R.FALSOS_AMIGOS.get(row["palabra"].lower())}


CARD_SQL = f"""SELECT p.id, p.palabra, p.alternativas, p.tipo, p.nivel, {TR_SQL} AS tr, p.revisada, p.traduccion_usuario,
       p.propia, p.formas, p.frase_usuario, p.reportada, g.estado, g.intervalo, g.facilidad, g.repeticiones, g.fallos,
       g.proxima, g.lapso, g.ultima, g.estabilidad, g.dificultad
FROM palabras p LEFT JOIN progreso g ON g.palabra_id = p.id"""


def _nuevas_hoy(c, today):
    return c.execute("""SELECT COUNT(*) FROM respuestas WHERE substr(momento, 1, 10) = ?
                        AND era_nueva = 1 AND calificacion > 0""", (today.isoformat(),)).fetchone()[0]


def nuevas_restantes(c, today, cfg=None):
    cfg = cfg or get_config()
    return max(0, cfg["nuevas_dia"] - _nuevas_hoy(c, today))


def session(today=None, max_reviews=200):
    today = today or dt.date.today()
    cfg = get_config()
    start = LEVELS.index(cfg["nivel_inicio"])
    with conn() as c:
        due = c.execute(f"""{CARD_SQL} WHERE g.estado IN ('aprendiendo', 'repaso', 'conocida') AND g.proxima <= ?
                            ORDER BY g.proxima LIMIT ?""", (today.isoformat(), max_reviews)).fetchall()
        n_new = nuevas_restantes(c, today, cfg)
        # Primero tus palabras propias, luego el mazo en orden desde el nivel elegido.
        news = c.execute(f"""{CARD_SQL} WHERE g.palabra_id IS NULL AND {TR_SQL} <> ''
                             AND (p.propia = 1 OR p.nivel IN ({','.join('?' * len(LEVELS[start:]))}))
                             ORDER BY p.propia DESC, p.orden LIMIT ?""", (*LEVELS[start:], n_new + 30)).fetchall()
    rep, nue = [_card(r, today) for r in due], [_card(r, today) for r in news]
    _con_ejemplos(rep + nue)
    return {"repasos": rep, "nuevas": nue, "limite_nuevas": n_new}


def ejemplos_de(ids):
    """{palabra_id: [{en, es, forma}, …]} para varias palabras a la vez."""
    ids = list(ids)
    out = {}
    with conn() as c:
        for i in range(0, len(ids), 500):
            lote = ids[i:i + 500]
            for r in c.execute(f"""SELECT * FROM ejemplos WHERE oculto = 0 AND palabra_id IN ({','.join('?' * len(lote))})
                                   ORDER BY orden""", lote):
                out.setdefault(r["palabra_id"], []).append({"en": r["en"], "es": r["es"], "forma": r["forma"], "n": r["orden"]})
    return out


def _con_ejemplos(cards):
    ej = ejemplos_de(c["id"] for c in cards)
    for c in cards:
        c["ejemplos"] = ej.get(c["id"], [])


def answer(cid, g, today=None):
    today = today or dt.date.today()
    if g not in (0, 1, 2, 3, 4):
        return None
    with conn() as c:
        if not c.execute("SELECT 1 FROM palabras WHERE id = ?", (cid,)).fetchone():
            return None
        old = c.execute("SELECT * FROM progreso WHERE palabra_id = ?", (cid,)).fetchone()
        p = schedule(dict(old) if old else None, g, today, cid)
        c.execute("""INSERT OR REPLACE INTO progreso (palabra_id, estado, intervalo, facilidad, repeticiones, fallos, proxima,
                                                      ultima, lapso, estabilidad, dificultad)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                  (cid, p["estado"], p["intervalo"], p["facilidad"], p["repeticiones"], p["fallos"], p["proxima"],
                   p["ultima"], p["lapso"], p.get("estabilidad"), p.get("dificultad")))
        c.execute("""INSERT INTO respuestas (momento, palabra_id, calificacion, era_nueva, intervalo_nuevo)
                     VALUES (?, ?, ?, ?, ?)""",
                  (dt.datetime.combine(today, dt.datetime.now().time()).isoformat(timespec="seconds"), cid, g, 0 if old else 1, p["intervalo"]))
        row = c.execute(f"{CARD_SQL} WHERE p.id = ?", (cid,)).fetchone()
        restantes = nuevas_restantes(c, today)
    card = _card(row, today)
    _con_ejemplos([card])
    return {"card": card, "nuevas_restantes": restantes}


def add_session(segundos, minutos, today=None):
    today = today or dt.date.today()
    with conn() as c:
        c.execute("INSERT INTO sesiones_vocab (fecha, segundos, minutos) VALUES (?, ?, ?)", (today.isoformat(), segundos, minutos))


# ---------------- Edición ----------------
def set_translation(cid, tr):
    trs = "; ".join(_split(tr)[:5])
    with conn() as c:
        r = c.execute("SELECT propia FROM palabras WHERE id = ?", (cid,)).fetchone()
        if not r:
            return
        if r["propia"]:
            c.execute("UPDATE palabras SET traduccion = ?, reportada = 0 WHERE id = ?", (trs, cid))
        else:
            c.execute("UPDATE palabras SET traduccion_usuario = ?, reportada = 0 WHERE id = ?", (trs or None, cid))


def reportar(cid, tipo, orden=None):
    """Traducción mala → se marca para revisarla (filtro «Reportadas»). Ejemplo malo → se oculta."""
    with conn() as c:
        if tipo == "traduccion":
            return c.execute("UPDATE palabras SET reportada = 1 WHERE id = ?", (cid,)).rowcount == 1
        if tipo == "ejemplo" and orden is not None:
            return c.execute("UPDATE ejemplos SET oculto = 1 WHERE palabra_id = ? AND orden = ?", (cid, orden)).rowcount == 1
    return False


def set_frase(cid, frase):
    with conn() as c:
        c.execute("UPDATE palabras SET frase_usuario = ? WHERE id = ?", (frase.strip()[:300], cid))


def add_word(w, tr, pos=""):
    with conn() as c:
        n = secrets.token_hex(4)  # id aleatorio: no choca con palabras creadas en otra computadora (sincronización)
        orden = c.execute("SELECT COALESCE(MAX(orden), 0) + 1 FROM palabras").fetchone()[0]
        c.execute("""INSERT INTO palabras (id, palabra, tipo, nivel, traduccion, revisada, propia, orden, formas)
                     VALUES (?, ?, ?, 'Mías', ?, 1, 1, ?, ?)""",
                  (f"u{n}", w, pos, "; ".join(_split(tr)), orden, F.to_json(w, pos) or ""))


def reset_word(cid):
    with conn() as c:
        c.execute("DELETE FROM progreso WHERE palabra_id = ?", (cid,))


# ---------------- Estadísticas ----------------
def stats(today=None):
    today = today or dt.date.today()
    cfg = get_config()
    with conn() as c:
        niveles = [dict(r) for r in c.execute(f"""
            SELECT p.nivel, COUNT(*) AS total,
                   SUM({STATUS_SQL} = 'dominada') AS dominadas, SUM({STATUS_SQL} = 'aprendiendo') AS aprendiendo
            FROM palabras p LEFT JOIN progreso g ON g.palabra_id = p.id
            GROUP BY p.nivel
            ORDER BY CASE p.nivel WHEN 'A1' THEN 1 WHEN 'A2' THEN 2 WHEN 'B1' THEN 3 WHEN 'B2' THEN 4
                     WHEN 'C1' THEN 5 WHEN 'C2' THEN 6 ELSE 7 END""")]
        pendientes = c.execute("SELECT COUNT(*) FROM progreso WHERE estado IN ('aprendiendo', 'repaso', 'conocida') AND proxima <= ?",
                               (today.isoformat(),)).fetchone()[0]
        h = c.execute("SELECT * FROM historial_vocab WHERE fecha = ?", (today.isoformat(),)).fetchone()
        hoy = dict(h) if h else {"repasos": 0, "nuevas": 0, "aciertos": 0, "minutos": 0}
        restantes = nuevas_restantes(c, today, cfg)
    return {"niveles": niveles, "pendientes": pendientes, "nuevas_hoy": restantes, "hoy": hoy,
            "total": sum(n["total"] for n in niveles), "dominadas": sum(n["dominadas"] for n in niveles),
            "aprendiendo": sum(n["aprendiendo"] for n in niveles), "cfg": cfg, "error": None, "algoritmo": ALGORITMO}


def browse(nivel="", estado="", q="", page=1, per=60):
    where, args = [], []
    if nivel:
        where.append("p.nivel = ?")
        args.append(nivel)
    if estado in ("nueva", "aprendiendo", "dominada"):
        where.append(f"({STATUS_SQL}) = ?")
        args.append(estado)
    elif estado == "reportadas":
        where.append("p.reportada = 1")
    elif estado == "atascadas":
        where.append(f"g.fallos >= {ATASCADA}")
    elif estado == "sin_traduccion":
        where.append(f"{TR_SQL} = ''")
    q = q.strip().lower()
    if q:
        where.append(f"(lower(p.palabra) LIKE ? OR lower({TR_SQL}) LIKE ?)")
        args += [f"%{q}%", f"%{q}%"]
    w = ("WHERE " + " AND ".join(where)) if where else ""
    page = max(1, page)
    with conn() as c:
        total = c.execute(f"SELECT COUNT(*) FROM palabras p LEFT JOIN progreso g ON g.palabra_id = p.id {w}", args).fetchone()[0]
        rows = c.execute(f"""SELECT p.*, {TR_SQL} AS tr, {STATUS_SQL} AS st, g.proxima
                             FROM palabras p LEFT JOIN progreso g ON g.palabra_id = p.id {w}
                             ORDER BY CASE p.nivel WHEN 'A1' THEN 1 WHEN 'A2' THEN 2 WHEN 'B1' THEN 3 WHEN 'B2' THEN 4
                                      WHEN 'C1' THEN 5 WHEN 'C2' THEN 6 ELSE 7 END, lower(p.palabra)
                             LIMIT ? OFFSET ?""", (*args, per, (page - 1) * per)).fetchall()
    items = [{"id": r["id"], "w": r["palabra"], "ipa": ipa.de(r["palabra"]), "pos": r["tipo"], "formas": F.resumen(F.cargar(r["formas"])), "lvl": r["nivel"], "tr": _split(r["tr"]),
              "rev": bool(r["revisada"] or r["traduccion_usuario"]), "estado": r["st"],
              "proxima": dt.date.fromisoformat(r["proxima"]) if r["proxima"] else None} for r in rows]
    _con_ejemplos(items)
    return {"items": items, "total": total, "page": page, "pages": max(1, (total + per - 1) // per)}


# ---------------- Aprendizaje real (no solo esfuerzo) ----------------
def aprendizaje(today=None):
    """Métricas de resultado: cuánto recuerdas de verdad, no cuánto tiempo estudiaste."""
    today = today or dt.date.today()
    hace30 = (today - dt.timedelta(days=30)).isoformat()
    hace90 = (today - dt.timedelta(days=90)).isoformat()
    with conn() as c:
        r = c.execute("""SELECT COUNT(*) AS n, SUM(calificacion >= 2) AS ok FROM respuestas
                         WHERE era_nueva = 0 AND calificacion > 0 AND momento >= ?""", (hace30,)).fetchone()
        # Retención madura: repasos de palabras cuyo intervalo anterior era de 21 días o más.
        m = c.execute("""SELECT COUNT(*) AS n, SUM(calificacion >= 2) AS ok FROM (
                           SELECT calificacion, momento,
                                  LAG(intervalo_nuevo) OVER (PARTITION BY palabra_id ORDER BY momento) AS previo
                           FROM respuestas WHERE calificacion > 0)
                         WHERE previo >= 21 AND momento >= ?""", (hace90,)).fetchone()
        estables = c.execute("SELECT COUNT(*) FROM progreso WHERE estado IN ('repaso', 'conocida') AND intervalo >= 21").fetchone()[0]
        atascadas = c.execute("SELECT COUNT(*) FROM progreso WHERE fallos >= ?", (ATASCADA,)).fetchone()[0]
        p = c.execute("""SELECT SUM(aciertos) AS ok, SUM(total) AS n FROM retos
                         WHERE modo IN ('escribir', 'frases') AND fecha >= ?""", (hace30[:10],)).fetchone()
        t = c.execute("SELECT nivel, fecha FROM tests WHERE nivel <> '' ORDER BY fecha DESC, id DESC LIMIT 1").fetchone()
    pct = lambda ok, n: round(100 * (ok or 0) / n) if n else None
    return {"retencion": pct(r["ok"], r["n"]), "repasos_30": r["n"],
            "retencion_madura": pct(m["ok"], m["n"]), "repasos_maduros": m["n"],
            "estables": estables, "atascadas": atascadas,
            "produccion": pct(p["ok"], p["n"]), "produccion_n": p["n"] or 0,
            "nivel_test": t["nivel"] if t else None, "fecha_test": t["fecha"] if t else None}

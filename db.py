"""Base de datos SQLite (datos/plan_ingles.db): conexión, esquema, migración desde Excel y respaldos."""
import os
import json
import shutil
import sqlite3
import hashlib
import datetime as dt
from contextlib import contextmanager

import rutas

DATA_DIR = os.path.join(rutas.DATOS, "datos")
DB_PATH = os.path.join(DATA_DIR, "plan_ingles.db")
BACKUP_DIR = os.path.join(DATA_DIR, "respaldos")
OLD_DIR = os.path.join(DATA_DIR, "excel_migrado")
VOCAB_JSON = os.path.join(rutas.RECURSOS, "vocab_base.json")
VOCAB_EXTRA_JSON = os.path.join(rutas.RECURSOS, "vocab_extra.json")
EJEMPLOS_JSON = os.path.join(rutas.RECURSOS, "ejemplos.json")
KEEP_BACKUPS = 30

SKILL_KEYS = ["vocab", "listening", "reading", "speaking", "writing", "gramatica", "pasivo"]
NIVELES = ("Cero", "A1", "A2", "B1", "B2", "C1", "C2")

_skill_cols = ",\n  ".join(f"{k} INTEGER NOT NULL DEFAULT 0 CHECK ({k} BETWEEN 0 AND 1440)" for k in SKILL_KEYS)

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS config (
  clave TEXT PRIMARY KEY,
  valor TEXT NOT NULL
);

-- Un registro por día estudiado; los minutos por habilidad son columnas fijas.
CREATE TABLE IF NOT EXISTS registro (
  fecha TEXT PRIMARY KEY CHECK (date(fecha) = fecha),
  fase TEXT NOT NULL DEFAULT '',
  {_skill_cols},
  palabras_nuevas INTEGER CHECK (palabras_nuevas >= 0),
  energia INTEGER CHECK (energia BETWEEN 1 AND 5),
  notas TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS tests (
  id INTEGER PRIMARY KEY,
  fecha TEXT NOT NULL CHECK (date(fecha) = fecha),
  test TEXT NOT NULL,
  puntaje TEXT NOT NULL DEFAULT '',
  nivel TEXT NOT NULL DEFAULT '' CHECK (nivel IN ('', 'A1', 'A2', 'B1', 'B2', 'C1', 'C2')),
  habilidad TEXT NOT NULL DEFAULT '',
  notas TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS ix_tests_fecha ON tests(fecha);

-- hecho_en NULL = pendiente; con fecha = logrado ese día.
CREATE TABLE IF NOT EXISTS logros (
  id INTEGER PRIMARY KEY,
  nivel TEXT NOT NULL,
  logro TEXT NOT NULL,
  hecho_en TEXT CHECK (hecho_en IS NULL OR date(hecho_en) = hecho_en)
);

-- Catálogo de palabras: las del mazo (id w#) y las tuyas (id u#, propia = 1).
CREATE TABLE IF NOT EXISTS palabras (
  id TEXT PRIMARY KEY,
  palabra TEXT NOT NULL,
  alternativas TEXT NOT NULL DEFAULT '',
  tipo TEXT NOT NULL DEFAULT '',
  nivel TEXT NOT NULL,
  traduccion TEXT NOT NULL DEFAULT '',          -- traducción del mazo, separada por ';'
  traduccion_usuario TEXT,                      -- tu corrección (si existe, tiene prioridad)
  revisada INTEGER NOT NULL DEFAULT 0 CHECK (revisada IN (0, 1)),
  propia INTEGER NOT NULL DEFAULT 0 CHECK (propia IN (0, 1)),
  orden INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_palabras_nivel ON palabras(nivel, orden);

-- Estado del repaso espaciado; solo existe para palabras que ya viste.
CREATE TABLE IF NOT EXISTS progreso (
  palabra_id TEXT PRIMARY KEY REFERENCES palabras(id) ON DELETE CASCADE,
  estado TEXT NOT NULL CHECK (estado IN ('aprendiendo', 'repaso', 'conocida')),
  intervalo INTEGER NOT NULL DEFAULT 0,
  facilidad REAL NOT NULL DEFAULT 2.5,
  repeticiones INTEGER NOT NULL DEFAULT 0,
  fallos INTEGER NOT NULL DEFAULT 0,
  proxima TEXT,
  ultima TEXT
);
CREATE INDEX IF NOT EXISTS ix_progreso_proxima ON progreso(estado, proxima);

-- Bitácora de cada respuesta (0 = ya la sé, 1 = otra vez ... 4 = fácil).
CREATE TABLE IF NOT EXISTS respuestas (
  id INTEGER PRIMARY KEY,
  momento TEXT NOT NULL,
  palabra_id TEXT NOT NULL REFERENCES palabras(id) ON DELETE CASCADE,
  calificacion INTEGER NOT NULL CHECK (calificacion BETWEEN 0 AND 4),
  era_nueva INTEGER NOT NULL CHECK (era_nueva IN (0, 1)),
  intervalo_nuevo INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_respuestas_momento ON respuestas(momento);

-- Sesiones de estudio de vocabulario (tiempo activo).
CREATE TABLE IF NOT EXISTS sesiones_vocab (
  id INTEGER PRIMARY KEY,
  fecha TEXT NOT NULL CHECK (date(fecha) = fecha),
  segundos INTEGER NOT NULL CHECK (segundos >= 0),
  minutos INTEGER NOT NULL CHECK (minutos >= 0)
);
CREATE INDEX IF NOT EXISTS ix_sesiones_fecha ON sesiones_vocab(fecha);

-- Resumen diario de vocabulario, calculado a partir de las tablas anteriores.
CREATE VIEW IF NOT EXISTS historial_vocab AS
SELECT d.fecha,
       COALESCE(r.repasos, 0) AS repasos, COALESCE(r.nuevas, 0) AS nuevas,
       COALESCE(r.aciertos, 0) AS aciertos, COALESCE(s.minutos, 0) AS minutos
FROM (SELECT substr(momento, 1, 10) AS fecha FROM respuestas UNION SELECT fecha FROM sesiones_vocab) d
LEFT JOIN (SELECT substr(momento, 1, 10) AS fecha,
                  SUM(calificacion > 0 AND era_nueva = 0) AS repasos,
                  SUM(calificacion > 0 AND era_nueva = 1) AS nuevas,
                  SUM(calificacion >= 2) AS aciertos
           FROM respuestas GROUP BY 1) r ON r.fecha = d.fecha
LEFT JOIN (SELECT fecha, SUM(minutos) AS minutos FROM sesiones_vocab GROUP BY 1) s ON s.fecha = d.fecha;

-- Vista práctica del registro con el total del día.
-- Bloques de Pomodoro: cada uno suma sus minutos a la habilidad del día en `registro`.
CREATE TABLE IF NOT EXISTS pomodoros (
  id TEXT PRIMARY KEY,                       -- generado por la app (evita registrar dos veces el mismo bloque)
  fecha TEXT NOT NULL CHECK (date(fecha) = fecha),
  inicio TEXT,
  fin TEXT NOT NULL,
  habilidad TEXT NOT NULL,
  minutos INTEGER NOT NULL CHECK (minutos BETWEEN 1 AND 240),
  completo INTEGER NOT NULL DEFAULT 1 CHECK (completo IN (0, 1))
);
CREATE INDEX IF NOT EXISTS ix_pomodoros_fecha ON pomodoros(fecha);

-- Frases de ejemplo por palabra (Tatoeba, CC BY 2.0 FR).
CREATE TABLE IF NOT EXISTS ejemplos (
  palabra_id TEXT NOT NULL REFERENCES palabras(id) ON DELETE CASCADE,
  orden INTEGER NOT NULL,
  en TEXT NOT NULL,
  es TEXT NOT NULL,
  forma TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (palabra_id, orden)
);

-- Resultados de los Retos de vocabulario.
CREATE TABLE IF NOT EXISTS retos (
  id INTEGER PRIMARY KEY,
  fecha TEXT NOT NULL CHECK (date(fecha) = fecha),
  modo TEXT NOT NULL,
  aciertos INTEGER NOT NULL,
  total INTEGER NOT NULL,
  puntos INTEGER NOT NULL,
  segundos INTEGER NOT NULL DEFAULT 0,
  mejor_racha INTEGER NOT NULL DEFAULT 0
);

CREATE VIEW IF NOT EXISTS registro_con_total AS
SELECT *, ({' + '.join(SKILL_KEYS)}) AS total FROM registro;
"""

DEFAULT_CONFIG = {
    "fecha_inicio": "", "meta_diaria": "120", "minimo_diario": "20", "nivel_actual": "A2",
    "vocab_nuevas_dia": "15", "vocab_nivel_inicio": "A1", "vocab_audio_auto": "1",
}
DEFAULT_LOGROS = [
    ("A2", "Me presento y hablo de mi rutina 2 minutos sin parar"),
    ("A2", "Terminé el mazo de las 1.000 palabras más frecuentes"),
    ("B1", "Veo un capítulo de serie para aprendices con subtítulos en inglés y entiendo la trama"),
    ("B1", "Leí mi primer libro graduado completo"),
    ("B1", "Primera clase de conversación de 30 min con un tutor"),
    ("B2", "Veo una serie normal con subtítulos en inglés entendiendo ~80%"),
    ("B2", "Escribo un texto de 250 palabras con pocos errores"),
    ("B2", "Sostengo 30 min de conversación sobre temas variados"),
    ("C1", "Veo YouTube / podcasts para nativos SIN subtítulos"),
    ("C1", "Leí una novela original en inglés"),
    ("C1", "Defiendo una opinión en un debate con argumentos"),
    ("C2", "Entiendo humor, ironía y modismos sin esfuerzo"),
    ("C2", "Escribo un ensayo argumentativo con registro formal"),
    ("C2", "Aprobé (o simulé con buen puntaje) el examen Cambridge C2 Proficiency"),
]


def _connect():
    con = sqlite3.connect(DB_PATH, timeout=15)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


@contextmanager
def conn():
    """Conexión con transacción: confirma al salir, deshace si hay error."""
    con = _connect()
    try:
        with con:
            yield con
    finally:
        con.close()


def iso(v):
    """Convierte date/datetime/str a 'YYYY-MM-DD' (o None)."""
    if isinstance(v, dt.datetime):
        return v.date().isoformat()
    if isinstance(v, dt.date):
        return v.isoformat()
    if isinstance(v, str) and v.strip():
        s = v.strip()
        for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
            try:
                return dt.datetime.strptime(s[:10], fmt).date().isoformat()
            except ValueError:
                pass
    return None


def _int(v):
    try:
        return int(float(v)) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


# ---------------- Mazo de palabras ----------------
RETIRADAS = ("w5091",)

def _seed_palabras(con):
    """Carga/actualiza el mazo (vocab_base.json + vocab_extra.json) si cambió. No toca tus correcciones ni tu progreso.
    Las palabras extra (phrasal verbs, expresiones) se reparten dentro de su nivel para que salgan mezcladas."""
    if not os.path.exists(VOCAB_JSON):
        return
    raws = [open(VOCAB_JSON, "rb").read()]
    if os.path.exists(VOCAB_EXTRA_JSON):
        raws.append(open(VOCAB_EXTRA_JSON, "rb").read())
    version = hashlib.sha1(b"".join(raws)).hexdigest()
    row = con.execute("SELECT valor FROM config WHERE clave = 'vocab_base_version'").fetchone()
    if row and row["valor"] == version:
        return
    base = json.loads(raws[0].decode("utf-8"))
    extra = json.loads(raws[1].decode("utf-8")) if len(raws) > 1 else []
    existentes = {e["w"].lower() for e in base}
    extra = [e for e in extra if e["w"].lower() not in existentes]
    mezclado = []
    for nivel in ("A1", "A2", "B1", "B2", "C1", "C2"):
        b_n = [e for e in base if e["lvl"] == nivel]
        x_n = [e for e in extra if e["lvl"] == nivel]
        paso = max(1, len(b_n) // (len(x_n) + 1)) if x_n else 0
        for i, e in enumerate(b_n):
            mezclado.append(e)
            if x_n and paso and (i + 1) % paso == 0:
                mezclado.append(x_n.pop(0))
        mezclado += x_n
    mezclado += [e for e in base if e["lvl"] not in ("A1", "A2", "B1", "B2", "C1", "C2")]
    if "formas" not in [r["name"] for r in con.execute("PRAGMA table_info(palabras)")]:
        con.execute("ALTER TABLE palabras ADD COLUMN formas TEXT")
    con.executemany(
        """INSERT INTO palabras (id, palabra, alternativas, tipo, nivel, traduccion, revisada, propia, orden)
           VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
           ON CONFLICT(id) DO UPDATE SET
             formas = CASE WHEN palabras.palabra IS NOT excluded.palabra OR palabras.tipo IS NOT excluded.tipo
                           THEN NULL ELSE palabras.formas END,
             palabra = excluded.palabra, alternativas = excluded.alternativas,
             tipo = excluded.tipo, nivel = excluded.nivel, traduccion = excluded.traduccion,
             revisada = excluded.revisada, orden = excluded.orden""",
        [(e["id"], e["w"], e.get("alt", ""), e.get("pos", ""), e["lvl"], "; ".join(e.get("tr", [])),
          1 if e.get("rev") else 0, i) for i, e in enumerate(mezclado)])
    # Entradas retiradas del mazo (p. ej. un insulto que no debe estudiarse); sus repasos se borran en cascada.
    con.executemany("DELETE FROM palabras WHERE id = ? AND propia = 0", [(i,) for i in RETIRADAS])
    con.execute("INSERT OR REPLACE INTO config VALUES ('vocab_base_version', ?)", (version,))


def _seed_ejemplos(con):
    """Frases de ejemplo de Tatoeba (CC BY 2.0 FR) para cada palabra, con la forma usada (pasado, plural…)."""
    if not os.path.exists(EJEMPLOS_JSON):
        return
    raw = open(EJEMPLOS_JSON, "rb").read()
    version = hashlib.sha1(raw).hexdigest()
    row = con.execute("SELECT valor FROM config WHERE clave = 'ejemplos_version'").fetchone()
    if row and row["valor"] == version:
        return
    datos_ej = json.loads(raw.decode("utf-8"))
    ids = {r[0] for r in con.execute("SELECT id FROM palabras")}
    ocultos = {(r[0], r[1]) for r in con.execute("SELECT palabra_id, en FROM ejemplos WHERE oculto = 1")}
    con.execute("DELETE FROM ejemplos")
    con.executemany("INSERT INTO ejemplos (palabra_id, orden, en, es, forma) VALUES (?, ?, ?, ?, ?)",
                    [(pid, i, en, es, forma) for pid, ejs in datos_ej.items() if pid in ids
                     for i, (en, es, forma) in enumerate(ejs)])
    con.executemany("UPDATE ejemplos SET oculto = 1 WHERE palabra_id = ? AND en = ?", list(ocultos))
    con.execute("INSERT OR REPLACE INTO config VALUES ('ejemplos_version', ?)", (version,))


def _seed_formas(con):
    """Guarda en la columna `formas` los modos de empleo de cada palabra (se recalcula si cambia formas.py)."""
    import formas
    cols = [r["name"] for r in con.execute("PRAGMA table_info(palabras)")]
    if "formas" not in cols:
        con.execute("ALTER TABLE palabras ADD COLUMN formas TEXT")
    version = formas.VERSION
    row = con.execute("SELECT valor FROM config WHERE clave = 'formas_version'").fetchone()
    if row and row["valor"] == version and not con.execute(
            "SELECT 1 FROM palabras WHERE formas IS NULL AND tipo <> '' LIMIT 1").fetchone():
        return
    rows = con.execute("SELECT id, palabra, tipo FROM palabras").fetchall()
    con.executemany("UPDATE palabras SET formas = ? WHERE id = ?",
                    [(formas.to_json(r["palabra"], r["tipo"]) or "", r["id"]) for r in rows])
    con.execute("INSERT OR REPLACE INTO config VALUES ('formas_version', ?)", (version,))


# ---------------- Migración desde Excel ----------------
def _migrate_excel(con):
    """Importa datos/datos_ingles.xlsx y datos/vocabulario.xlsx (si existen) y los mueve a datos/excel_migrado/."""
    old_plan = os.path.join(DATA_DIR, "datos_ingles.xlsx")
    old_vocab = os.path.join(DATA_DIR, "vocabulario.xlsx")
    if not (os.path.exists(old_plan) or os.path.exists(old_vocab)):
        return []
    from openpyxl import load_workbook
    moved = []

    if os.path.exists(old_plan):
        wb = load_workbook(old_plan)
        for r in wb["Config"].iter_rows(min_row=2, values_only=True):
            if r[0] in ("fecha_inicio", "meta_diaria", "minimo_diario", "nivel_actual") and r[1] is not None:
                val = iso(r[1]) if r[0] == "fecha_inicio" else str(_int(r[1]) if r[0] != "nivel_actual" else r[1])
                if val and val != "None":
                    con.execute("INSERT OR REPLACE INTO config VALUES (?, ?)", (r[0], val))
        for r in wb["Registro"].iter_rows(min_row=2, values_only=True):
            f = iso(r[0])
            if not f:
                continue
            mins = [max(0, min(1440, _int(v) or 0)) for v in r[2:9]]
            en = _int(r[10])
            con.execute(f"""INSERT OR REPLACE INTO registro (fecha, fase, {', '.join(SKILL_KEYS)}, palabras_nuevas, energia, notas)
                            VALUES (?, ?, {', '.join('?' * len(SKILL_KEYS))}, ?, ?, ?)""",
                        (f, r[1] or "", *mins, _int(r[9]), en if en in (1, 2, 3, 4, 5) else None, r[11] or ""))
        for r in wb["Tests"].iter_rows(min_row=2, values_only=True):
            if any(r[:2]):
                nivel = r[3] if r[3] in NIVELES[1:] else ""
                con.execute("INSERT INTO tests (fecha, test, puntaje, nivel, habilidad, notas) VALUES (?, ?, ?, ?, ?, ?)",
                            (iso(r[0]) or dt.date.today().isoformat(), r[1] or "", str(r[2] or ""), nivel, r[4] or "", r[5] or ""))
        rows = [r for r in wb["Logros"].iter_rows(min_row=2, values_only=True) if r[0] and r[1]]
        if rows:
            hoy = dt.date.today().isoformat()
            con.execute("DELETE FROM logros")
            con.executemany("INSERT INTO logros (nivel, logro, hecho_en) VALUES (?, ?, ?)",
                            [(r[0], r[1], (iso(r[3]) or hoy) if r[2] == "Sí" else None) for r in rows])
        moved.append(old_plan)

    if os.path.exists(old_vocab):
        wb = load_workbook(old_vocab)
        orden = con.execute("SELECT COALESCE(MAX(orden), 0) FROM palabras").fetchone()[0]
        for r in wb["Mis palabras"].iter_rows(min_row=2, values_only=True):
            if r[0] and r[1]:
                orden += 1
                con.execute("""INSERT OR IGNORE INTO palabras (id, palabra, tipo, nivel, traduccion, revisada, propia, orden)
                               VALUES (?, ?, ?, 'Mías', ?, 1, 1, ?)""", (r[0], r[1], r[2] or "", r[3] or "", orden))
        for r in wb["Traducciones editadas"].iter_rows(min_row=2, values_only=True):
            if r[0] and r[2]:
                con.execute("UPDATE palabras SET traduccion_usuario = ? WHERE id = ?", (str(r[2]), r[0]))
        for r in wb["Progreso"].iter_rows(min_row=2, values_only=True):
            if r[0] and r[3] in ("aprendiendo", "repaso", "conocida"):
                con.execute("""INSERT OR REPLACE INTO progreso VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                            (r[0], r[3], _int(r[4]) or 0, float(r[5] or 2.5), _int(r[6]) or 0, _int(r[7]) or 0, iso(r[8]), iso(r[9])))
        for r in wb["Historial"].iter_rows(min_row=2, values_only=True):
            f = iso(r[0])
            if f and _int(r[4]):
                con.execute("INSERT INTO sesiones_vocab (fecha, segundos, minutos) VALUES (?, ?, ?)", (f, _int(r[4]) * 60, _int(r[4])))
        for r in wb["Config"].iter_rows(min_row=2, values_only=True):
            if r[0] in ("nuevas_dia", "nivel_inicio", "audio_auto") and r[1] is not None:
                con.execute("INSERT OR REPLACE INTO config VALUES (?, ?)", ("vocab_" + r[0], str(r[1])))
        moved.append(old_vocab)
    return moved


def _move_old(files):
    os.makedirs(OLD_DIR, exist_ok=True)
    for f in files:
        try:
            shutil.move(f, os.path.join(OLD_DIR, os.path.basename(f)))
        except OSError as e:
            print("Aviso: no se pudo mover", f, e)


def backup():
    """Una copia diaria de la base en datos/respaldos (se guardan las últimas 30)."""
    if not os.path.exists(DB_PATH):
        return
    os.makedirs(BACKUP_DIR, exist_ok=True)
    dst = os.path.join(BACKUP_DIR, f"plan_ingles_{dt.date.today().isoformat()}.db")
    if not os.path.exists(dst):
        src, out = _connect(), sqlite3.connect(dst)
        try:
            src.backup(out)
        finally:
            out.close()
            src.close()
    olds = sorted(f for f in os.listdir(BACKUP_DIR) if f.startswith("plan_ingles_") and f.endswith(".db"))
    for f in olds[:-KEEP_BACKUPS]:
        os.remove(os.path.join(BACKUP_DIR, f))


def _columna(con, tabla, columna, ddl):
    if columna not in [r["name"] for r in con.execute(f"PRAGMA table_info({tabla})")]:
        con.execute(f"ALTER TABLE {tabla} ADD COLUMN {columna} {ddl}")


def _migraciones(con):
    """Cambios de esquema de la auditoría v2.2 (idempotentes: se pueden ejecutar siempre)."""
    _columna(con, "registro", "actualizado", "TEXT NOT NULL DEFAULT ''")       # bloqueo optimista (C3)
    _columna(con, "progreso", "lapso", "INTEGER NOT NULL DEFAULT 0")           # intervalo tras un olvido (M3)
    _columna(con, "palabras", "reportada", "INTEGER NOT NULL DEFAULT 0")       # traducción reportada (A1)
    _columna(con, "palabras", "frase_usuario", "TEXT NOT NULL DEFAULT ''")     # tu frase propia (M4)
    _columna(con, "ejemplos", "oculto", "INTEGER NOT NULL DEFAULT 0")          # ejemplo reportado (M7)
    _columna(con, "progreso", "estabilidad", "REAL")                           # FSRS: días hasta bajar al 90 %
    _columna(con, "progreso", "dificultad", "REAL")                            # FSRS: 1 (fácil) a 10 (difícil)
    # A2: "Ya la sé" ya no es "nunca más": las conocidas sin fecha vuelven en los próximos 90 días, repartidas.
    con.execute("""UPDATE progreso SET intervalo = 90,
                   proxima = date(COALESCE(ultima, date('now')), '+' || (60 + abs(random()) % 61) || ' days')
                   WHERE estado = 'conocida' AND proxima IS NULL""")


def init():
    """Crea la base si no existe, aplica el esquema, carga el mazo y migra los Excel antiguos."""
    os.makedirs(DATA_DIR, exist_ok=True)
    nueva = not os.path.exists(DB_PATH)
    con = _connect()
    try:
        con.execute("PRAGMA journal_mode = WAL")
        with con:
            con.executescript(SCHEMA)
            _migraciones(con)
            for k, v in DEFAULT_CONFIG.items():  # la fecha de inicio por defecto es el día en que se instala
                v = dt.date.today().isoformat() if k == "fecha_inicio" else v
                con.execute("INSERT OR IGNORE INTO config VALUES (?, ?)", (k, v))
            _seed_palabras(con)
            _seed_formas(con)
            _seed_ejemplos(con)
            moved = _migrate_excel(con) if nueva else []
            if nueva and not con.execute("SELECT 1 FROM logros LIMIT 1").fetchone():
                con.executemany("INSERT INTO logros (nivel, logro) VALUES (?, ?)", DEFAULT_LOGROS)
    finally:
        con.close()
    if moved:
        _move_old(moved)
        print("Migrado desde Excel:", ", ".join(os.path.basename(m) for m in moved), "→ movidos a datos/excel_migrado/")
    backup()

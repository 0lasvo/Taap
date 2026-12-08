"""Práctica más allá de las tarjetas: lectura graduada, shadowing (pronunciación), escritura con corrección por IA
y test de ubicación. Todo el contenido en inglés usa la variante de EE. UU.
"""
import datetime as dt
import json
import os
import random
import re

import datos
import ipa
import rutas
import vocab
from db import conn

LEVELS = vocab.LEVELS


def _tablas():
    with conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS lecturas_hechas (
          id INTEGER PRIMARY KEY,
          lectura TEXT NOT NULL,
          fecha TEXT NOT NULL CHECK (date(fecha) = fecha),
          aciertos INTEGER NOT NULL,
          total INTEGER NOT NULL,
          segundos INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS escritos (
          id INTEGER PRIMARY KEY,
          fecha TEXT NOT NULL CHECK (date(fecha) = fecha),
          nivel TEXT NOT NULL DEFAULT '',
          tema TEXT NOT NULL DEFAULT '',
          texto TEXT NOT NULL,
          palabras INTEGER NOT NULL DEFAULT 0,
          correccion TEXT,
          segundos INTEGER NOT NULL DEFAULT 0
        );""")



def sumar_minutos(habilidad, segundos, pomodoro_activo):
    """Suma el tiempo a la habilidad de hoy, salvo que ya lo esté contando un Pomodoro. Devuelve los minutos sumados."""
    minutos = max(1, round(segundos / 60)) if segundos >= 30 else 0
    if minutos and not pomodoro_activo:
        datos.registro_sumar(dt.date.today(), habilidad, min(minutos, 240))
        return minutos
    return 0


# ---------------- Diccionario: clic en una palabra ----------------
_FORMAS = {"t": None}


def _indice_formas():
    """forma flexionada → id de la palabra base (went → go, children → child, bigger → big)."""
    if _FORMAS["t"] is None:
        idx = {}
        with conn() as c:
            for r in c.execute("SELECT id, palabra, formas FROM palabras ORDER BY propia DESC, orden"):
                idx.setdefault(r["palabra"].lower(), r["id"])
                try:
                    f = json.loads(r["formas"]) if r["formas"] else {}
                except ValueError:
                    f = {}
                for k in ("s3", "past", "pp", "ing", "pl", "comp", "sup"):
                    for v in str(f.get(k) or "").split("/"):
                        v = v.replace("the ", "").strip().lower()
                        if v and " " not in v:
                            idx.setdefault(v, r["id"])
        _FORMAS["t"] = idx
    return _FORMAS["t"]


def buscar(palabra):
    w = re.sub(r"[^a-z'\-]", "", (palabra or "").lower()).strip("'-")
    if not w:
        return None
    pid = _indice_formas().get(w) or _indice_formas().get(w.removesuffix("'s"))
    if not pid:
        return {"w": w, "ipa": ipa.de(w), "encontrada": False}
    with conn() as c:
        r = c.execute(f"""SELECT p.id, p.palabra, p.tipo, p.nivel, {vocab.TR_SQL} AS tr, g.estado
                          FROM palabras p LEFT JOIN progreso g ON g.palabra_id = p.id WHERE p.id = ?""", (pid,)).fetchone()
    return {"w": w, "base": r["palabra"], "id": r["id"], "pos": r["tipo"], "lvl": r["nivel"], "tr": vocab._split(r["tr"]),
            "ipa": ipa.de(w) or (f'{r["palabra"]}: {ipa.de(r["palabra"])}' if ipa.de(r["palabra"]) else ""),
            "estado": r["estado"] or "nueva", "encontrada": True}


def estudiar_hoy(pid):
    """Pone una palabra nueva en el repaso de hoy (aparece en tu próxima sesión de Vocabulario)."""
    with conn() as c:
        if not c.execute("SELECT 1 FROM palabras WHERE id = ?", (pid,)).fetchone():
            return False
        c.execute("""INSERT OR IGNORE INTO progreso (palabra_id, estado, intervalo, proxima)
                     VALUES (?, 'aprendiendo', 0, ?)""", (pid, dt.date.today().isoformat()))
        c.execute("UPDATE progreso SET proxima = MIN(proxima, ?) WHERE palabra_id = ?", (dt.date.today().isoformat(), pid))
    return True


# ---------------- Lectura graduada ----------------
def _lecturas():
    with open(os.path.join(rutas.RECURSOS, "lecturas.json"), encoding="utf-8") as f:
        return json.load(f)


def lecturas():
    hechas = {}
    with conn() as c:
        for r in c.execute("""SELECT lectura, MAX(aciertos * 1.0 / total) AS mejor, COUNT(*) AS veces
                              FROM lecturas_hechas WHERE total > 0 GROUP BY lectura"""):
            hechas[r["lectura"]] = {"mejor": round(100 * r["mejor"]), "veces": r["veces"]}
    out = []
    for l in _lecturas():
        palabras = len(re.findall(r"[A-Za-z']+", l["texto"]))
        out.append({**l, "palabras": palabras, "minutos": max(1, round(palabras / 130)), "hecha": hechas.get(l["id"])})
    return out


def lectura(lid):
    return next((l for l in lecturas() if l["id"] == lid), None)


def guardar_lectura(lid, aciertos, total, segundos):
    with conn() as c:
        c.execute("INSERT INTO lecturas_hechas (lectura, fecha, aciertos, total, segundos) VALUES (?, ?, ?, ?, ?)",
                  (lid, dt.date.today().isoformat(), aciertos, total, segundos))


# ---------------- Shadowing ----------------
def _ipa_frase(frase):
    out = []
    for tok in re.findall(r"[A-Za-z']+|[^A-Za-z'\s]+", frase):
        if re.match(r"[A-Za-z']", tok):
            t = tok.lower()
            v = ipa.de(t) or ipa.de(t.removesuffix("'s"))  # sin entrada: mejor no inventar la pronunciación
            out.append({"t": tok, "ipa": v.strip("/")})
    return out


def frases_shadowing(nivel, n=10):
    nivel = nivel if nivel in LEVELS else "A2"
    with conn() as c:
        filas = c.execute("""SELECT e.en, e.es FROM ejemplos e JOIN palabras p ON p.id = e.palabra_id
                             WHERE p.nivel = ? AND e.oculto = 0 ORDER BY RANDOM() LIMIT 400""", (nivel,)).fetchall()
    vistas, out = set(), []
    for r in filas:
        n_pal = len(r["en"].split())
        if 5 <= n_pal <= 14 and r["en"] not in vistas:
            vistas.add(r["en"])
            out.append({"en": r["en"], "es": r["es"], "palabras": _ipa_frase(r["en"])})
        if len(out) >= n:
            break
    return out


# ---------------- Escritura ----------------
TEMAS = {
    "A1": ["Describe your family. Who are they, and what do they do?",
           "Write about your daily routine on a typical weekday."],
    "A2": ["Write an email to a friend about your last vacation.",
           "Describe your favorite place in your city and explain why you like it."],
    "B1": ["Do you prefer living in a city or in the countryside? Give your reasons.",
           "Write about a problem you solved and what you learned from it."],
    "B2": ["Some people say social media does more harm than good. Do you agree? Explain your opinion.",
           "Write a review of a movie, series, or book you enjoyed."],
    "C1": ["Should governments limit working hours? Discuss the advantages and disadvantages.",
           "Write a formal letter to a company complaining about a service and requesting a solution."],
    "C2": ["\"Technology has made us more connected but lonelier.\" Discuss.",
           "Should learning a second language be mandatory in schools? Write a well-argued essay."],
}
PALABRAS_META = {"A1": 50, "A2": 80, "B1": 120, "B2": 180, "C1": 250, "C2": 300}

# Corrección con IA DESACTIVADA: Taap no se conecta a ninguna IA ni gasta tokens (ni siquiera con una clave guardada
# o la variable ANTHROPIC_API_KEY). Para activarla en el futuro, cambia a True.
IA_ACTIVA = False
MODELO_IA = "claude-opus-5-5"
SISTEMA_IA = """You are an experienced native speaker of American English and an EFL/ESL writing teacher. \
You correct texts written by a Spanish-speaking learner.

Rules:
- Correct every grammar, spelling, punctuation, word-choice, collocation, and register error. Use US English \
spelling and usage consistently.
- Keep the learner's ideas and voice. Rewrite only what is wrong or clearly unnatural; do not make the text \
more sophisticated than necessary for the learner's level.
- List each correction separately. "original" is the exact fragment the learner wrote, "correccion" is the \
corrected fragment, and "explicacion" is a short, clear explanation in Spanish.
- "tipo" must be one of: gramática, vocabulario, ortografía, puntuación, estilo.
- Estimate the CEFR level the text demonstrates, considering range and accuracy.
- "puntos_fuertes" and "consejo" are written in Spanish. "consejo" is the single most useful thing the learner \
should practice next.
- If the text is not in English, return it unchanged, with no errors, and explain this in "consejo"."""

ESQUEMA_IA = {
    "type": "object",
    "properties": {
        "texto_corregido": {"type": "string"},
        "errores": {"type": "array", "items": {
            "type": "object",
            "properties": {"original": {"type": "string"}, "correccion": {"type": "string"},
                           "tipo": {"type": "string", "enum": ["gramática", "vocabulario", "ortografía", "puntuación", "estilo"]},
                           "explicacion": {"type": "string"}},
            "required": ["original", "correccion", "tipo", "explicacion"], "additionalProperties": False}},
        "nivel_estimado": {"type": "string", "enum": LEVELS},
        "puntos_fuertes": {"type": "array", "items": {"type": "string"}},
        "consejo": {"type": "string"},
    },
    "required": ["texto_corregido", "errores", "nivel_estimado", "puntos_fuertes", "consejo"],
    "additionalProperties": False,
}


def contar_palabras(texto):
    return len(re.findall(r"[A-Za-z0-9']+", texto or ""))


def prompt_para_copiar(texto, tema, nivel):
    """Para corregir en cualquier chat de IA si no configuraste una clave de API."""
    return (SISTEMA_IA.replace(" \\\n", " ") + "\n\nAnswer in this format (headings in Spanish):\n"
            "1. Texto corregido\n2. Errores (original → corrección · tipo · explicación en español)\n"
            "3. Nivel MCER estimado\n4. Puntos fuertes\n5. Consejo\n\n"
            f"Learner's target level: {nivel}\nTask: {tema}\n\nText:\n\"\"\"\n{texto}\n\"\"\"")


def clave_ia():
    if not IA_ACTIVA:
        return ""
    with conn() as c:
        r = c.execute("SELECT valor FROM config WHERE clave = 'ia_clave'").fetchone()
    return (r["valor"] if r else "") or os.environ.get("ANTHROPIC_API_KEY", "")


def set_clave_ia(clave):
    with conn() as c:
        c.execute("INSERT OR REPLACE INTO config VALUES ('ia_clave', ?)", ((clave or "").strip(),))


class ErrorIA(Exception):
    pass


def corregir_con_ia(texto, tema, nivel):
    """Corrige el texto con Claude (SDK oficial `anthropic`). Devuelve el dict de ESQUEMA_IA."""
    if not IA_ACTIVA:
        raise ErrorIA("La corrección con IA está desactivada. Usa «Copiar para otro chat».")
    try:
        import anthropic
    except ImportError:
        raise ErrorIA("Falta la librería de Claude. Instálala con:  python -m pip install --user anthropic  "
                      "y reinicia Taap. Mientras tanto usa «Copiar para otro chat».")
    clave = clave_ia()
    client = anthropic.Anthropic(api_key=clave) if clave else anthropic.Anthropic()
    contenido = f"Learner's target level: {nivel}\nTask: {tema}\n\nText:\n\"\"\"\n{texto}\n\"\"\""
    params = dict(model=MODELO_IA, max_tokens=16000, system=SISTEMA_IA,
                  messages=[{"role": "user", "content": contenido}],
                  output_config={"effort": "medium", "format": {"type": "json_schema", "schema": ESQUEMA_IA}})
    try:
        try:  # si un filtro de seguridad rechaza la petición, el servidor la reintenta con otro modelo
            resp = client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **params)
        except TypeError:  # SDK antiguo sin estos parámetros
            resp = client.messages.create(**params)
    except anthropic.AuthenticationError:
        raise ErrorIA("La clave de API no es válida. Revísala en Ajustes.")
    except anthropic.PermissionDeniedError:
        raise ErrorIA("Tu clave de API no tiene permiso para usar este modelo.")
    except anthropic.RateLimitError:
        raise ErrorIA("Demasiadas peticiones seguidas. Espera un minuto e intenta de nuevo.")
    except anthropic.APIStatusError as e:
        raise ErrorIA(f"El servicio de IA respondió con un error ({e.status_code}). Intenta más tarde.")
    except anthropic.APIConnectionError:
        raise ErrorIA("No hay conexión a internet (la corrección con IA la necesita).")
    except Exception as e:  # p. ej. no hay ninguna credencial configurada
        raise ErrorIA(f"No se pudo usar la IA: {e}. Configura tu clave en Ajustes.")
    if resp.stop_reason == "refusal":
        raise ErrorIA("La IA no pudo corregir este texto. Prueba con «Copiar para otro chat».")
    if resp.stop_reason == "max_tokens":
        raise ErrorIA("El texto es demasiado largo para corregirlo de una vez. Divídelo en partes.")
    txt = next((b.text for b in resp.content if b.type == "text"), "")
    try:
        return json.loads(txt)
    except ValueError:
        raise ErrorIA("La respuesta de la IA llegó incompleta. Intenta de nuevo.")


def guardar_escrito(nivel, tema, texto, segundos, correccion=None, eid=None):
    with conn() as c:
        if eid:
            c.execute("UPDATE escritos SET correccion = ? WHERE id = ?", (json.dumps(correccion, ensure_ascii=False), eid))
            return eid
        cur = c.execute("""INSERT INTO escritos (fecha, nivel, tema, texto, palabras, correccion, segundos)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (dt.date.today().isoformat(), nivel, tema, texto, contar_palabras(texto),
                         json.dumps(correccion, ensure_ascii=False) if correccion else None, segundos))
        return cur.lastrowid


def escritos(limite=30):
    with conn() as c:
        filas = [dict(r) for r in c.execute("SELECT * FROM escritos ORDER BY id DESC LIMIT ?", (limite,))]
    for f in filas:
        f["correccion"] = json.loads(f["correccion"]) if f["correccion"] else None
    return filas


def escrito(eid):
    with conn() as c:
        r = c.execute("SELECT * FROM escritos WHERE id = ?", (eid,)).fetchone()
    if not r:
        return None
    r = dict(r)
    r["correccion"] = json.loads(r["correccion"]) if r["correccion"] else None
    return r


# ---------------- Test de ubicación ----------------
# Parte 1: ¿conoces estas palabras? (sí / no). Incluye palabras inventadas: decir «sí» a una de ellas resta,
# así el resultado no sube por adivinar (mismo principio que el test LexTALE).
PSEUDOPALABRAS = ["plindle", "crantive", "bralting", "fendrous", "scrupent", "morlish", "dregant", "glavish",
                  "prenticle", "sniverate", "quarnel", "blorsome", "tranify", "mudgeon", "flerate", "snapsome",
                  "gradulent", "pliction", "crombish", "despurt", "unfrable", "stobbish", "clandery", "wrestify"]
POR_NIVEL_VOCAB = 8
N_PSEUDO = 12

# Parte 2: gramática, 4 preguntas por nivel. Una sola respuesta correcta en cada una.
GRAMATICA = [
    ("A1", "She ___ from Brazil.", ["is", "are", "am", "be"], 0),
    ("A1", "___ you like coffee?", ["Do", "Does", "Are", "Is"], 0),
    ("A1", "There ___ two books on the table.", ["are", "is", "be", "has"], 0),
    ("A1", "I usually ___ to work by bus.", ["go", "goes", "going", "am go"], 0),
    ("A2", "We ___ to the beach last weekend.", ["went", "go", "have gone", "were go"], 0),
    ("A2", "This bag is ___ than that one.", ["heavier", "more heavy", "heaviest", "the heavier"], 0),
    ("A2", "I ___ a shower when the phone rang, so I didn't answer it.", ["was taking", "took", "have taken", "take"], 0),
    ("A2", "You ___ wear a seat belt. It's the law.", ["have to", "don't have to", "might", "would"], 0),
    ("B1", "If it rains tomorrow, we ___ the picnic.", ["will cancel", "would cancel", "canceled", "would have canceled"], 0),
    ("B1", "I've lived here ___ 2015.", ["since", "for", "from", "during"], 0),
    ("B1", "The museum ___ in 1890.", ["was built", "built", "has built", "is building"], 0),
    ("B1", "She asked me where ___.", ["I lived", "did I live", "do I live", "I do live"], 0),
    ("B2", "If I ___ about the traffic, I would have left earlier.", ["had known", "knew", "have known", "would know"], 0),
    ("B2", "By the time we arrived, the movie ___.", ["had already started", "already starts", "has already started", "is already starting"], 0),
    ("B2", "I'm not used to ___ up so early.", ["getting", "get", "got", "have gotten"], 0),
    ("B2", "He denied ___ the window.", ["breaking", "to break", "break", "that broke"], 0),
    ("C1", "Not only ___ late, but he also forgot the tickets.", ["was he", "he was", "he is", "did he be"], 0),
    ("C1", "___ the bad weather, the event went ahead as planned.", ["Despite", "Although", "In spite", "However"], 0),
    ("C1", "I'd rather you ___ anyone about this yet.", ["didn't tell", "don't tell", "won't tell", "haven't told"], 0),
    ("C1", "She must ___ the bus. She's usually here by eight.", ["have missed", "missed", "has missed", "had missed"], 0),
    ("C2", "Little ___ that his decision would change the company forever.", ["did he know", "he knew", "he did know", "knew he"], 0),
    ("C2", "Were the government ___ taxes, there would be protests.", ["to raise", "raise", "raising", "raised"], 0),
    ("C2", "It's high time we ___ something about the noise.", ["did", "do", "will do", "have done"], 0),
    ("C2", "The report, ___ findings were published yesterday, has caused controversy.", ["whose", "which", "who's", "that"], 0),
]


def test_generar():
    palabras = []
    with conn() as c:
        for nv in LEVELS:
            for r in c.execute("""SELECT palabra FROM palabras WHERE nivel = ? AND propia = 0 AND palabra NOT LIKE '% %'
                                  AND palabra NOT LIKE '%-%' AND length(palabra) >= 4 AND tipo NOT LIKE 'nombre%'
                                  ORDER BY RANDOM() LIMIT ?""", (nv, POR_NIVEL_VOCAB)):
                palabras.append({"w": r["palabra"], "nivel": nv})
    palabras += [{"w": w, "nivel": ""} for w in random.sample(PSEUDOPALABRAS, N_PSEUDO)]
    random.shuffle(palabras)
    gram = []
    for i, (nv, q, ops, ok) in enumerate(GRAMATICA):
        orden = list(range(len(ops)))
        random.shuffle(orden)
        gram.append({"i": i, "nivel": nv, "q": q, "opciones": [ops[j] for j in orden], "correcta": orden.index(ok)})
    return {"vocab": palabras, "gramatica": gram}


def test_evaluar(vocab_resp, gram_resp):
    """vocab_resp: [{"w", "nivel", "si"}]; gram_resp: [{"nivel", "ok"}]. Devuelve el nivel y el detalle."""
    pseudo = [v for v in vocab_resp if not v.get("nivel")]
    falsas = sum(1 for v in pseudo if v.get("si")) / max(1, len(pseudo))
    detalle, nivel, fallos_seguidos = [], None, 0
    for nv in LEVELS:
        reales = [v for v in vocab_resp if v.get("nivel") == nv]
        voc = max(0.0, sum(1 for v in reales if v.get("si")) / max(1, len(reales)) - falsas)
        gs = [g for g in gram_resp if g.get("nivel") == nv]
        gr = sum(1 for g in gs if g.get("ok")) / max(1, len(gs))
        punt = 0.5 * voc + 0.5 * gr
        detalle.append({"nivel": nv, "vocab": round(100 * voc), "gramatica": round(100 * gr), "total": round(100 * punt)})
        if fallos_seguidos < 2:
            if punt >= 0.6:
                nivel, fallos_seguidos = nv, 0
            else:
                fallos_seguidos += 1
    nivel = nivel or "A1"
    total = round(sum(d["total"] for d in detalle) / len(detalle))
    return {"nivel": nivel, "detalle": detalle, "falsas": round(100 * falsas), "total": total,
            "aviso": ("Marcaste como conocidas varias palabras inventadas, así que el resultado de vocabulario se "
                      "ajustó a la baja. Responde «sí» solo si sabes qué significa la palabra.") if falsas > 0.25 else None}


def test_guardar(res):
    datos.test_add(fecha=dt.date.today(), test="Test de ubicación de Taap", puntaje=f"{res['total']} %",
                   nivel=res["nivel"], habilidad="Vocabulario y gramática",
                   notas=" · ".join(f"{d['nivel']} {d['total']} %" for d in res["detalle"]))

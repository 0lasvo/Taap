"""Retos de vocabulario: ejercicios que obligan a comparar y producir, no solo a reconocer.

Tipos de pregunta:
- en_es:     palabra en inglés → elegir la traducción entre 4 (mismas categoría y nivel).
- es_en:     traducción → elegir la palabra en inglés entre 4.
- escribir:  traducción → escribir la palabra en inglés.
- forma:     «pasado de go», «plural de child»… → elegir entre la forma correcta y errores típicos.
- emparejar: unir 4 palabras con sus 4 traducciones.

Las preguntas llevan la respuesta: la app es local y personal, se corrige en el navegador.
"""
import random
import re
import datetime as dt

import formas as F
import reglas as R
import vocab
from db import conn

TIPOS = ("en_es", "es_en", "escribir", "forma", "frase", "emparejar")
MODOS = {"mixto": "Mixto", "frases": "Completar frases", "dictado": "Dictado (escucha y escribe)",
         "traduccion": "Traducción (opción múltiple)",
         "escribir": "Escribir la palabra", "formas": "Formas (pasado, participio, plural…)", "emparejar": "Emparejar"}
TR_SQL = vocab.TR_SQL


def _tr(txt, n=2):
    return "; ".join(vocab._split(txt)[:n])


def _trset(txt):
    return {t.lower() for t in vocab._split(txt)}


def _grupo(tipo):
    t = (tipo or "").lower()
    for g in ("verbo", "sustantivo", "adjetivo", "adverbio"):
        if t.startswith(g):
            return g
    return "otro"


# ---------------- Selección de palabras ----------------
def _filas(where, args, limite=None, orden="RANDOM()"):
    sql = f"""SELECT p.id, p.palabra, p.alternativas, p.tipo, p.nivel, p.formas, {TR_SQL} AS tr, g.estado,
                     (p.revisada = 1 OR p.traduccion_usuario IS NOT NULL) AS fiable, g.fallos, g.intervalo
              FROM palabras p LEFT JOIN progreso g ON g.palabra_id = p.id
              WHERE {TR_SQL} <> '' AND {where} ORDER BY {orden}""" + (" LIMIT ?" if limite else "")
    with conn() as c:
        return [dict(r) for r in c.execute(sql, (*args, limite) if limite else args)]


def elegir(fuente, nivel, n, ids=None):
    """Devuelve (palabras del reto, aviso)."""
    if ids:
        ids = [str(i) for i in ids][:60]
        return _filas(f"p.id IN ({','.join('?' * len(ids))})", ids), None
    if fuente == "estudiadas":
        filas = _filas("g.palabra_id IS NOT NULL", [], n)
        if len(filas) >= 8:
            return filas, None
        nivel = nivel or vocab.get_config()["nivel_inicio"]
        aviso = f"Aún has estudiado pocas palabras: el reto usa palabras de nivel {nivel}."
        return _filas("p.nivel = ?", [nivel], n), aviso
    if fuente == "dificiles":
        filas = _filas("g.fallos > 0 OR g.estado = 'aprendiendo'", [], n, "g.fallos DESC, RANDOM()")
        if len(filas) >= 6:
            return filas, None
        return elegir("estudiadas", nivel, n)[0], "Todavía no tienes palabras difíciles: el reto usa tus palabras estudiadas."
    nivel = nivel if nivel in vocab.LEVELS + ["Mías"] else "A1"
    if fuente == "no_estudiadas":
        filas = _filas("p.nivel = ? AND g.palabra_id IS NULL", [nivel], n)
        if len(filas) >= 4:
            return filas, None
        return _filas("p.nivel = ?", [nivel], n), f"Ya estudiaste casi todas las palabras de {nivel}: el reto usa todo el nivel."
    return _filas("p.nivel = ?", [nivel], n), None


def _distractores_pool(niveles):
    """Palabras para opciones incorrectas: mismos niveles, agrupadas por categoría gramatical."""
    pool = {}
    with conn() as c:
        q = f"""SELECT p.id, p.palabra, p.tipo, {TR_SQL} AS tr FROM palabras p
                WHERE {TR_SQL} <> '' AND p.nivel IN ({','.join('?' * len(niveles))}) ORDER BY RANDOM() LIMIT 1500"""
        for r in c.execute(q, list(niveles)):
            pool.setdefault(_grupo(r["tipo"]), []).append(dict(r))
    return pool


def _opciones_traduccion(w, pool, campo):
    """3 opciones incorrectas que no comparten ninguna traducción con la correcta (sin ambigüedad)."""
    propias = _trset(w["tr"])
    usados = {w["palabra"].lower()}
    cand = pool.get(_grupo(w["tipo"]), []) + [x for g, xs in pool.items() for x in xs]
    salida = []
    for x in cand:
        if len(salida) == 3:
            break
        tr_x = _trset(x["tr"])
        clave = x["palabra"].lower() if campo == "palabra" else _tr(x["tr"], 1).lower()
        if x["id"] == w["id"] or tr_x & propias or clave in usados or x["palabra"].lower() in usados:
            continue
        usados.add(clave)
        usados.add(x["palabra"].lower())
        salida.append(x)
    return salida


# ---------------- Formas con errores típicos ----------------
# Las opciones incorrectas son errores reales de estudiantes, para que tengas que comparar de verdad:
# regularizar un irregular (goed), confundir pasado / participio / gerundio (went · gone · going),
# ortografía mal aplicada (stoped, studyed), «more bigger», «childrens».
def _swaps(base):
    """Analogías con otros irregulares: sing → sang / sung ⇒ bring → brang / brung."""
    m = re.search(r"i(ng|nk|m|n)$", base)
    if not m or F._silabas(base) != 1:
        return set()
    raiz = base[:m.start()]
    return {raiz + "a" + m.group(1), raiz + "u" + m.group(1)}


def _malas_verbo(f, cual):
    base, correcta = f["base"], set(f[cual].split("/"))
    malas = {f["ing"]}
    if f.get("irregular"):
        otra = f["pp" if cual == "past" else "past"].split("/")
        malas |= set(otra) | {F._ed(base)} | _swaps(base)
    else:
        c = correcta.pop() if len(correcta) == 1 else None
        correcta = set(f[cual].split("/"))
        if c is None:
            return [], correcta
        if base.endswith("y") and c.endswith("ied"):
            malas |= {base + "ed", base[:-1] + "ed"}             # studyed, studed
        elif c == base + base[-1] + "ed":
            malas |= {base + "ed", base + base[-1] + "ing"}       # stoped
        elif base.endswith("e"):
            malas |= {base + "ed"}                                # liveed
        elif F._cvc(base):
            malas |= {base + base[-1] + "ed"}                     # visitted
        else:
            return [], correcta                                   # work → worked: demasiado fácil
    return [m for m in malas if m not in correcta and m != base], correcta


def _pregunta_forma(w):
    f = F.cargar(w["formas"])
    if not f or " " in w["palabra"].strip() or "-" in w["palabra"]:
        return None
    t = f.get("t")
    regla = R.regla_para(f)
    if t == "verbo" and f["base"].split()[0] in ("lie", "hang"):
        return None  # lie (mentir / acostarse), hang (colgar / ahorcar): dos respuestas válidas
    if t == "verbo":
        cual = random.choice(["past", "pp"]) if f.get("irregular") and f["past"] != f["pp"] else "past"
        malas, correctas = _malas_verbo(f, cual)
        if cual == "pp":
            regla = "participio"
        prompt = f"¿Cuál es {'el participio' if cual == 'pp' else 'el pasado simple'} de «{f['base']}»?"
        explic = f"{f['base']} · {f['past'].replace('/', ' / ')} · {f['pp'].replace('/', ' / ')} · {f['ing']}"
    elif t == "sustantivo" and f.get("pl") and w["nivel"] in ("A1", "A2", "B1", "Mías"):
        s, pl = w["palabra"], f["pl"]
        claros = ("man", "woman", "child", "person", "foot", "tooth", "mouse", "goose")
        if pl not in (s + "s", s + "es") and not pl.endswith(("ies", "ves")) and not s.endswith(claros):
            return None  # plurales latinos/griegos: a veces ambos son válidos (curricula / curriculums)
        correctas = {pl}
        malas = {s + "s", s + "es"}
        if not pl.endswith("s"):
            malas.add(pl + "s")                                    # childrens, mens
        if s.endswith("y"):
            malas.add(s[:-1] + "ies" if pl == s + "s" else s + "es")
        if s.endswith("f"):
            malas.add(s[:-1] + "ves")
        if s.endswith("fe"):
            malas |= {s[:-2] + "ves", s + "s"}
        if pl == s + "s" and len(malas - {pl}) < 2:
            return None
        malas = [m for m in malas if m not in correctas]
        prompt = f"¿Cuál es el plural de «{s}»?"
        explic = f"{s} → {pl}"
    elif (t == "adjetivo" and f.get("comp") and not w["palabra"].endswith(("ed", "en", "ing"))
          and (not f["comp"].startswith("more ") or w["nivel"] in ("A1", "A2", "Mías"))):
        s = w["palabra"]
        correctas = set(f["comp"].split("/"))
        c = f["comp"].split("/")[0]
        if c.startswith("more "):
            malas = {s + "er", "the most " + s}
            if s.endswith("y"):
                malas.add(s[:-1] + "ier")
        else:
            malas = {"more " + s, "more " + c, f["sup"].split("/")[0]}  # more bigger, the biggest
            if c == s + s[-1] + "er":
                malas.add(s + "er")                               # biger
            if s.endswith("y"):
                malas.add(s + "er")                               # happyer
        malas = [m for m in malas if m not in correctas]
        prompt = f"¿Cuál es el comparativo de «{s}»?"
        explic = f"{s} → {f['comp'].replace('/', ' / ')} → {f['sup'].replace('/', ' / ')}"
    else:
        return None
    if len(malas) < 2:
        return None
    random.shuffle(malas)
    buena = sorted(correctas)[0]
    opciones = [buena] + malas[:3]
    random.shuffle(opciones)
    return {"tipo": "forma", "prompt": prompt, "opciones": [{"t": o} for o in opciones],
            "correcta": opciones.index(buena), "explicacion": explic,
            "regla": R.resumen(regla) if regla else None}


# ---------------- Completar la frase ----------------
def _formas_lista(w):
    """Formas distintas de la palabra que pueden aparecer en una frase."""
    f = F.cargar(w["formas"]) or {}
    t = f.get("t")
    if t == "verbo":
        out = [f["base"], f["s3"], f["past"].split("/")[0], f["pp"].split("/")[0], f["ing"]]
    elif t == "sustantivo" and f.get("pl"):
        out = [w["palabra"], f["pl"]]
    elif t == "adjetivo" and f.get("comp") and not f["comp"].startswith("more") and not w["palabra"].endswith("ly"):
        out = [w["palabra"], f["comp"].split("/")[0], f["sup"].split("/")[0].replace("the ", "")]
    else:
        out = [w["palabra"]]
    vistos, res = set(), []
    for x in out:
        if x.lower() not in vistos:
            vistos.add(x.lower())
            res.append(x)
    return res, f


def _pregunta_frase(w, ejemplos, pool):
    if not ejemplos:
        return None
    formas_w, f = _formas_lista(w)
    for ej in random.sample(ejemplos, len(ejemplos)):
        en = ej["en"]
        m = None
        for forma in sorted(formas_w, key=len, reverse=True):
            m = re.search(r"\b" + r"\s+".join(map(re.escape, forma.split())) + r"\b", en, re.I)
            if m:
                correcta = forma
                break
        if not m or (m.start() > 0 and en[m.start()].isupper()):  # evita nombres propios (Mr Wilder)
            continue
        hueco = en[:m.start()] + "_____" + en[m.end():]
        if len(formas_w) >= 3:  # elegir la forma correcta de la misma palabra
            malas = [x for x in formas_w if x.lower() != correcta.lower()]
            if f.get("t") == "verbo" and len(malas) < 3:
                malas.append(F._ed(f["base"].split()[0]) + (" " + " ".join(f["base"].split()[1:]) if " " in f["base"] else ""))
            random.shuffle(malas)
            opciones = [correcta] + malas[:3]
            regla = R.regla_para(f)
        else:  # elegir la palabra correcta (por significado)
            if correcta.lower() != w["palabra"].lower():
                continue  # una forma flexionada entre palabras base delataría la respuesta
            otras = _opciones_traduccion(w, pool, "palabra")
            if len(otras) < 3:
                continue
            opciones = [correcta] + [o["palabra"] for o in otras]
            regla = None
        opciones = list(dict.fromkeys(opciones))
        if len(opciones) < 3:
            continue
        random.shuffle(opciones)
        return {"tipo": "frase", "prompt": hueco, "sub": ej["es"], "opciones": [{"t": o} for o in opciones],
                "correcta": opciones.index(correcta), "explicacion": en + (f"  ({ej['forma']})" if ej.get("forma") else ""),
                "regla": R.resumen(regla) if regla else None}
    return None


# ---------------- Ensamblado ----------------
_SINONIMOS = {"t": 0, "idx": {}}


def _indice_sinonimos():
    """traducción → palabras inglesas que la tienen (se recarga cada 5 min)."""
    import time
    if time.time() - _SINONIMOS["t"] > 300:
        idx = {}
        with conn() as c:
            for r in c.execute(f"SELECT p.palabra, {TR_SQL} AS tr FROM palabras p WHERE {TR_SQL} <> ''"):
                for t in _trset(r["tr"]):
                    idx.setdefault(t, set()).add(r["palabra"])
        _SINONIMOS.update(t=time.time(), idx=idx)
    return _SINONIMOS["idx"]


def _pregunta(w, tipo, pool, ejemplos=None):
    base = {"id": w["id"], "w": w["palabra"], "tr": _tr(w["tr"], 3), "nivel": w["nivel"],
            "estudiada": w["estado"] is not None, "falso_amigo": R.FALSOS_AMIGOS.get(w["palabra"].lower()),
            "fiable": bool(w.get("fiable")), "fallos": w.get("fallos") or 0, "madura": (w.get("intervalo") or 0) >= 21}
    if tipo == "forma":
        q = _pregunta_forma(w)
        return {**base, **q} if q else None
    if tipo == "frase":
        q = _pregunta_frase(w, (ejemplos or {}).get(w["id"], []), pool)
        return {**base, **q} if q else None
    if tipo == "dictado":
        ejs = [e for e in (ejemplos or {}).get(w["id"], []) if 4 <= len(e["en"].split()) <= 12]
        if not ejs:
            return None
        e = random.choice(ejs)
        return {**base, "tipo": "dictado", "prompt": "", "frase": e["en"], "es": e["es"]}
    if tipo == "escribir":
        alts = [a for a in (w.get("alternativas") or "").split("/") if a]
        idx = _indice_sinonimos()  # cualquier palabra con una de las traducciones mostradas también vale
        sinonimos = set().union(*(idx.get(t, set()) for t in _trset(_tr(w["tr"], 3)))) - {w["palabra"]}
        return {**base, "tipo": "escribir", "prompt": _tr(w["tr"], 3), "aceptadas": list({w["palabra"], *alts}),
                "sinonimos": sorted(sinonimos)[:40],
                "pista": w["palabra"][0] + " _" * (len(w["palabra"]) - 1)}
    campo = "tr" if tipo == "en_es" else "palabra"
    malas = _opciones_traduccion(w, pool, campo)
    if len(malas) < 3:
        return None
    todas = [w] + malas
    random.shuffle(todas)
    if tipo == "en_es":  # al responder se muestra a qué palabra corresponde cada opción: así comparas
        ops = [{"t": _tr(x["tr"], 2), "otra": x["palabra"]} for x in todas]
        prompt = w["palabra"]
    else:
        ops = [{"t": x["palabra"], "otra": _tr(x["tr"], 2)} for x in todas]
        prompt = _tr(w["tr"], 2)
    return {**base, "tipo": tipo, "prompt": prompt, "opciones": ops, "correcta": todas.index(w)}


def _emparejar(ws):
    pares = [{"id": w["id"], "w": w["palabra"], "tr": _tr(w["tr"], 1)} for w in ws]
    der = list(range(len(pares)))
    random.shuffle(der)
    return {"tipo": "emparejar", "id": "+".join(p["id"] for p in pares), "pares": pares, "orden_der": der}


def _sin_choque(ws):
    """Palabras para emparejar sin traducciones repetidas entre sí."""
    vistos, salida = set(), []
    for w in ws:
        t = _trset(w["tr"])
        if not (t & vistos):
            vistos |= t
            salida.append(w)
    return salida


def generar(modo="mixto", fuente="estudiadas", nivel="", n=15, ids=None):
    n = max(5, min(40, n or 15))
    palabras, aviso = elegir(fuente, nivel, n + 10, ids)
    if not palabras:
        return {"preguntas": [], "aviso": "No hay palabras con traducción para este reto."}
    pool = _distractores_pool({p["nivel"] for p in palabras} | ({nivel} if nivel else set()))
    preguntas = []
    if modo == "emparejar":
        ws = _sin_choque(palabras)
        for i in range(0, min(len(ws), n), 4):
            if len(ws[i:i + 4]) >= 3:
                preguntas.append(_emparejar(ws[i:i + 4]))
        return {"preguntas": preguntas, "aviso": aviso}
    tipos_modo = {"traduccion": ["en_es", "es_en"], "escribir": ["escribir"], "formas": ["forma"], "frases": ["frase"], "dictado": ["dictado"],
                  "mixto": ["en_es", "es_en", "escribir", "forma", "frase", "frase", "dictado", "en_es", "escribir"]}[modo if modo in MODOS else "mixto"]
    if modo in ("frases", "dictado") and not ids:
        con_ej = vocab.ejemplos_de(p["id"] for p in palabras)
        palabras = [p for p in palabras if p["id"] in con_ej]
        if len(palabras) < n:  # completa con palabras del mismo nivel que sí tienen ejemplos
            nv = nivel or (palabras[0]["nivel"] if palabras else vocab.get_config()["nivel_inicio"])
            palabras += _filas("p.nivel = ? AND p.id IN (SELECT palabra_id FROM ejemplos)", [nv], n * 2)
    ejemplos = vocab.ejemplos_de(p["id"] for p in palabras)
    if modo == "formas" and not ids:
        palabras = [p for p in palabras if p["formas"]]
        if len(palabras) < n * 2:  # completa con verbos irregulares básicos (los que más se equivocan)
            palabras += _filas("p.formas LIKE ? AND p.nivel IN ('A1', 'A2', 'B1')", ['%"irregular": true%'], n * 2)
        random.shuffle(palabras)
    restantes = list(palabras)
    while restantes and len(preguntas) < n:
        if modo == "mixto" and len(preguntas) % 6 == 5 and len(restantes) >= 4:
            grupo = _sin_choque(restantes[:6])[:4]
            if len(grupo) >= 3:
                preguntas.append(_emparejar(grupo))
                for g in grupo:
                    restantes.remove(g)
                continue
        w = restantes.pop(0)
        orden = random.sample(tipos_modo, len(tipos_modo))
        for t in orden:
            q = _pregunta(w, t, pool, ejemplos)
            if q:
                preguntas.append(q)
                break
        else:
            if modo not in ("formas", "frases", "dictado"):  # sin forma posible: cae a traducción
                q = _pregunta(w, "en_es", pool)
                if q:
                    preguntas.append(q)
    return {"preguntas": preguntas, "aviso": aviso}


# ---------------- Resultado ----------------
# Fallos que sí indican que no sabes la palabra (penalizan el repaso). El resto solo la adelanta a hoy:
# una traducción automática o un sinónimo no deben arruinar una palabra que conoces.
FALLO_FIABLE = {"forma", "frase"}
PRODUCCION = {"escribir", "frase"}


def guardar(modo, aciertos, total, puntos, segundos, mejor_racha, resultados, today=None):
    """Guarda el resultado y ajusta el repaso según lo que demostraste en el reto.

    resultados: [{"id", "tipo", "ok", "fiable"}]. Reglas:
    - Fallo fiable (forma, frase, o en_es/es_en con traducción revisada) → como «Otra vez».
    - Otro fallo → la palabra vuelve hoy, sin bajar su intervalo ni su facilidad.
    - Acierto al producir (escribir, frase) en una palabra que ya tocaba repasar → cuenta como «Bien».
    """
    today = today or dt.date.today()
    res = [r for r in (resultados or []) if isinstance(r, dict) and r.get("id")][:200]
    with conn() as c:
        c.execute("""INSERT INTO retos (fecha, modo, aciertos, total, puntos, segundos, mejor_racha)
                     VALUES (?, ?, ?, ?, ?, ?, ?)""", (today.isoformat(), modo, aciertos, total, puntos, segundos, mejor_racha))
        ids = list({str(r["id"]) for r in res})
        prog = {row["palabra_id"]: dict(row) for row in c.execute(
            f"SELECT * FROM progreso WHERE palabra_id IN ({','.join('?' * len(ids))})", ids)} if ids else {}
        record = c.execute("SELECT MAX(puntos) FROM retos WHERE modo = ?", (modo,)).fetchone()[0]
    penalizadas, adelantadas, acreditadas, rescatadas, vistos = 0, 0, 0, 0, set()
    for r in res:
        pid = str(r["id"])
        g = prog.get(pid)
        if not g or pid in vistos:
            continue
        vistos.add(pid)
        fallo_de_esta = [x for x in res if str(x["id"]) == pid and not x.get("ok")]
        if fallo_de_esta:
            fiable = any(x.get("tipo") in FALLO_FIABLE or (x.get("tipo") in ("en_es", "es_en") and x.get("fiable"))
                         for x in fallo_de_esta)
            if fiable:
                vocab.answer(pid, 1, today)
                penalizadas += 1
            elif g["proxima"] and g["proxima"] > today.isoformat():
                with conn() as c:
                    c.execute("UPDATE progreso SET proxima = ? WHERE palabra_id = ?", (today.isoformat(), pid))
                adelantadas += 1
        else:
            if g["fallos"]:
                rescatadas += 1
            produjo = any(x.get("tipo") in PRODUCCION and x.get("ok") for x in res if str(x["id"]) == pid)
            if produjo and g["proxima"] and g["proxima"] <= today.isoformat():
                vocab.answer(pid, 3, today)
                acreditadas += 1
    return {"record": record, "a_repaso": penalizadas + adelantadas, "penalizadas": penalizadas,
            "acreditadas": acreditadas, "rescatadas": rescatadas}


def records():
    with conn() as c:
        return {r["modo"]: dict(r) for r in c.execute(
            "SELECT modo, MAX(puntos) AS puntos, COUNT(*) AS jugados FROM retos GROUP BY modo")}

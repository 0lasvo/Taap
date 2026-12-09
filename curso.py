"""«Mi curso»: el temario de cada nivel (como el de una escuela) con tu avance en cada área.

Un nivel se considera terminado cuando cumples los criterios de NIVEL_COMPLETO: gramática dominada, vocabulario del
nivel aprendido y la mayoría de lecturas y audios aprobados. Son criterios de práctica, no un certificado oficial:
para confirmar tu nivel, haz el test de ubicación o un examen externo (EF SET, Cambridge, TOEFL…).
"""
import datos
import escucha
import gramatica
import habla_datos
import practica
import vocab
from db import conn

NIVELES = ["A1", "A2", "B1", "B2", "C1", "C2"]
CRITERIOS = {"gramatica": 80, "vocab": 70, "lecturas": 75, "escucha": 75}  # % mínimos para dar el nivel por terminado
HORAS_NIVEL = {"A1": 90, "A2": 180, "B1": 350, "B2": 500, "C1": 700, "C2": 1000}  # horas guiadas acumuladas aprox. (Cambridge)

# Lo que se espera que puedas hacer al terminar cada nivel (descriptores MCER resumidos).
PUEDO = {
    "A1": ["Presentarte y hablar de tu familia, trabajo y rutina con frases sencillas.",
           "Entender preguntas básicas si te hablan despacio y claro.", "Pedir comida, preguntar precios y direcciones.",
           "Llenar un formulario con tus datos y escribir mensajes muy cortos."],
    "A2": ["Contar lo que hiciste el fin de semana o en un viaje.", "Resolver situaciones del día a día: hotel, médico, tiendas.",
           "Entender la idea principal de anuncios y mensajes cortos.", "Escribir correos sencillos para invitar, agradecer o disculparte."],
    "B1": ["Defenderte en casi cualquier situación de viaje.", "Dar tu opinión y explicarla con razones.",
           "Entender lo esencial de series y noticias sobre temas conocidos.", "Escribir textos conectados sobre experiencias y planes."],
    "B2": ["Hablar con nativos con fluidez sin que sea un esfuerzo para nadie.", "Debatir temas de actualidad con argumentos a favor y en contra.",
           "Entender conferencias y películas si el acento no es muy marcado.", "Escribir textos claros y detallados, como informes o ensayos."],
    "C1": ["Expresarte con fluidez y espontaneidad sin buscar las palabras.", "Usar el idioma con eficacia en el trabajo y en estudios superiores.",
           "Entender textos largos y exigentes y captar significados implícitos.", "Escribir textos bien estructurados sobre temas complejos."],
    "C2": ["Entender prácticamente todo lo que oyes o lees.", "Expresarte con precisión, matizando significados sutiles.",
           "Resumir y reconstruir argumentos de distintas fuentes de forma coherente.", "Moverte entre registros (formal, coloquial, técnico) con naturalidad."],
}


def _pct(a, b):
    return round(100 * a / b) if b else 0


def avance():
    """{nivel: {...}} con el avance de cada área y si el nivel está completo."""
    _, g_res = gramatica.curso()
    v_niv = {n["nivel"]: n for n in vocab.stats()["niveles"]}
    lects = practica.lecturas()
    auds = escucha.lista()
    with conn() as c:
        escritos = {r["nivel"]: r["n"] for r in c.execute("SELECT nivel, COUNT(*) AS n FROM escritos GROUP BY nivel")}
        logros = {}
        for r in c.execute("SELECT nivel, COUNT(*) AS total, SUM(hecho_en IS NOT NULL) AS hechos FROM logros GROUP BY nivel"):
            logros[r["nivel"]] = {"total": r["total"], "hechos": r["hechos"] or 0}
    out = {}
    for n in NIVELES:
        g = g_res.get(n, {"total": 0, "dominadas": 0})
        v = v_niv.get(n, {"dominadas": 0, "aprendiendo": 0, "total": 0})
        l_n = [x for x in lects if x["nivel"] == n]
        l_ok = sum(1 for x in l_n if x["hecha"] and x["hecha"]["mejor"] >= CRITERIOS["lecturas"])
        a_n = auds.get(n, [])
        a_ok = sum(1 for x in a_n if x["hecho"] and x["hecho"]["mejor"] >= CRITERIOS["escucha"])
        areas = [
            {"clave": "gramatica", "nombre": "Gramática", "icono": "bi-journal-text", "hecho": g["dominadas"], "total": g["total"],
             "pct": _pct(g["dominadas"], g["total"]), "meta": CRITERIOS["gramatica"], "url": ("gramatica_inicio", {}),
             "detalle": f"{g['dominadas']} de {g['total']} lecciones dominadas"},
            {"clave": "vocab", "nombre": "Vocabulario del nivel", "icono": "bi-translate", "hecho": v["dominadas"], "total": v["total"],
             "pct": _pct(v["dominadas"], v["total"]), "meta": CRITERIOS["vocab"], "url": ("vocab_palabras", {"nivel": n}),
             "detalle": f"{v['dominadas']} de {v['total']} palabras dominadas · {v['aprendiendo']} en aprendizaje"},
            {"clave": "lecturas", "nombre": "Lectura", "icono": "bi-book-half", "hecho": l_ok, "total": len(l_n),
             "pct": _pct(l_ok, len(l_n)), "meta": CRITERIOS["lecturas"], "url": ("practica_lecturas", {}),
             "detalle": f"{l_ok} de {len(l_n)} lecturas con {CRITERIOS['lecturas']} % o más"},
            {"clave": "escucha", "nombre": "Comprensión auditiva", "icono": "bi-headphones", "hecho": a_ok, "total": len(a_n),
             "pct": _pct(a_ok, len(a_n)), "meta": CRITERIOS["escucha"], "url": ("practica_escuchas", {}),
             "detalle": f"{a_ok} de {len(a_n)} audios con {CRITERIOS['escucha']} % o más"},
        ]
        completo = all(a["total"] == 0 or a["pct"] >= a["meta"] for a in areas)
        out[n] = {"areas": areas, "completo": completo,
                  "global": round(sum(min(100, a["pct"] * 100 / a["meta"]) for a in areas if a["total"]) / max(1, sum(1 for a in areas if a["total"]))),
                  "escritos": escritos.get(n, 0), "conversacion": sum(1 for t in habla_datos.TEMAS if t["nivel"] == n),
                  "logros": logros.get(n), "puedo": PUEDO[n], "horas": HORAS_NIVEL[n]}
    return out


def nivel_en_curso(av=None):
    """El primer nivel no terminado (desde el nivel que marcaste en Ajustes)."""
    av = av or avance()
    actual = datos.get_config()["nivel_actual"]
    inicio = NIVELES.index(actual) if actual in NIVELES else 0
    for n in NIVELES[inicio:]:
        if not av[n]["completo"]:
            return n
    return NIVELES[-1]


def plan_semanal(meta_diaria):
    """Reparto sugerido de una semana de estudio a partir de tu meta diaria (minutos)."""
    m = max(20, meta_diaria or 60)
    bloques = [("Vocabulario (repasos + nuevas)", 0.25), ("Gramática (1 lección o repaso)", 0.15),
               ("Comprensión auditiva / series", 0.2), ("Lectura", 0.15), ("Speaking: conversación o shadowing", 0.15),
               ("Escritura", 0.1)]
    return [{"actividad": a, "minutos": max(5, round(m * p / 5) * 5)} for a, p in bloques]

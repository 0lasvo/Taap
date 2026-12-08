"""Cálculo de estadísticas para el dashboard."""
import math
import re
import datetime as dt

from datos import SKILLS, SKILL_KEYS, LEVELS, LEVEL_HOURS

DAY = dt.timedelta(days=1)
DIAS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
DIAS_LARGOS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]


def dia_corto(d):
    return f"{DIAS[d.weekday()]} {d.day}"


def dia_largo(d):
    return f"{DIAS_LARGOS[d.weekday()]} {d.strftime('%d/%m/%Y')}"


def total(e):
    return sum(e.get(k) or 0 for k in SKILL_KEYS)


def compute(db, today=None):
    today = today or dt.date.today()
    cfg = db["config"]
    start, meta, minimo = cfg["fecha_inicio"], cfg["meta_diaria"], cfg["minimo_diario"]
    nivel = cfg.get("nivel_actual", "A2")
    by = {e["fecha"]: e for e in db["registro"]}
    mins = {d: total(e) for d, e in by.items()}
    total_min = sum(mins.values())
    cumplidos = {d for d, m in mins.items() if m >= minimo}

    # Rachas
    d = today if today in cumplidos else today - DAY
    racha = 0
    while d in cumplidos:
        racha += 1
        d -= DAY
    racha_max, run, prev = 0, 0, None
    for d in sorted(cumplidos):
        run = run + 1 if prev and d - prev == DAY else 1
        racha_max = max(racha_max, run)
        prev = d

    hoy = mins.get(today, 0)
    prom7 = sum(mins.get(today - i * DAY, 0) for i in range(7)) / 7

    # Ritmo para proyectar: promedio de los últimos 30 días (o desde el inicio)
    elapsed = (today - start).days + 1
    window = max(1, min(30, elapsed)) if elapsed > 0 else 0
    ritmo = sum(mins.get(today - i * DAY, 0) for i in range(window)) / window if window else 0

    horas = total_min / 60
    base = LEVEL_HOURS.get(nivel, 0)
    acumuladas = base + horas
    meta_c2 = LEVEL_HOURS["C2"]
    restantes = max(0.0, meta_c2 - acumuladas)
    fecha_c2 = today + dt.timedelta(days=math.ceil(restantes * 60 / ritmo)) if ritmo > 0 and restantes > 0 else None

    sig_nivel, horas_sig = None, 0
    for lv in LEVELS:
        if LEVEL_HOURS[lv] > acumuladas:
            sig_nivel, horas_sig = lv, LEVEL_HOURS[lv] - acumuladas
            break

    # Semanas
    last = max([today] + list(by.keys()))
    n_weeks = max(1, (last - start).days // 7 + 1) if last >= start else 1
    semanas = []
    for w in range(n_weeks):
        ws = start + dt.timedelta(weeks=w)
        m = sum(v for d, v in mins.items() if ws <= d < ws + dt.timedelta(days=7))
        semanas.append({"label": f"S{w + 1} ({ws.strftime('%d/%m')})", "horas": round(m / 60, 2)})

    # Últimos 30 días por habilidad
    dias30 = [today - i * DAY for i in range(29, -1, -1)]
    ult30 = {
        "labels": [d.strftime("%d/%m") for d in dias30],
        "series": [{"key": k, "name": n, "data": [(by.get(d) or {}).get(k, 0) or 0 for d in dias30]} for k, n in SKILLS],
        "meta": meta, "minimo": minimo,
    }

    # Mapa de calor (18 semanas, columnas = semanas lunes-domingo)
    monday = today - dt.timedelta(days=today.weekday())
    first = monday - dt.timedelta(weeks=17)
    heat = []
    for w in range(18):
        col = []
        for i in range(7):
            d = first + dt.timedelta(weeks=w, days=i)
            m = mins.get(d, 0)
            if d > today:
                lvl = -1
            elif m == 0:
                lvl = 0
            elif m < minimo:
                lvl = 1
            elif m < meta * 0.5:
                lvl = 2
            elif m < meta:
                lvl = 3
            else:
                lvl = 4
            col.append({"fecha": d.strftime("%d/%m/%Y"), "iso": d.isoformat(), "min": m, "lvl": lvl})
        heat.append(col)

    habilidades = [{"name": n, "horas": round(sum((e.get(k) or 0) for e in by.values()) / 60, 2)} for k, n in SKILLS]

    tests = []
    for t in sorted([t for t in db["tests"] if t["fecha"]], key=lambda t: t["fecha"]):
        m = re.search(r"\d+(\.\d+)?", t["puntaje"] or "")
        if m:
            tests.append({"label": t["fecha"].strftime("%d/%m/%Y"), "score": float(m.group()), "nivel": t["nivel"]})

    energia = [e for e in by.values() if e.get("energia")]
    return {
        "hoy": hoy, "meta": meta, "minimo": minimo,
        "falta_minimo": max(0, minimo - hoy), "falta_meta": max(0, meta - hoy),
        "pct_hoy": min(100, round(hoy / meta * 100)) if meta else 0,
        "racha": racha, "racha_max": racha_max,
        "horas": round(horas, 1), "dias_registrados": len(mins), "dias_cumplidos": len(cumplidos),
        "prom7": round(prom7), "ritmo": round(ritmo),
        "nivel": nivel, "sig_nivel": sig_nivel, "horas_sig": round(horas_sig),
        "restantes": round(restantes), "fecha_c2": fecha_c2.strftime("%d/%m/%Y") if fecha_c2 else None,
        "pct_c2": round(min(100, acumuladas / meta_c2 * 100), 1),
        "energia_prom": round(sum(e["energia"] for e in energia) / len(energia), 1) if energia else None,
        "antes_inicio": today < start, "inicio": start.strftime("%d/%m/%Y"),
        "charts": {"semanas": semanas, "meta_semanal": round(meta * 7 / 60, 1), "ult30": ult30,
                   "habilidades": habilidades, "tests": tests},
        "heat": heat,
    }


def serie(db, dias, today=None):
    """Minutos por habilidad en un rango (dias = 7, 30, 90, 365 o 0 = todo). Agrupa por semana si el rango es largo."""
    today = today or dt.date.today()
    by = {e["fecha"]: e for e in db["registro"]}
    inicio = (min(by) if by else today) if not dias else today - dt.timedelta(days=dias - 1)
    inicio = min(inicio, today)
    n = (today - inicio).days + 1
    semanal = n > 92
    if semanal:
        inicio -= dt.timedelta(days=inicio.weekday())
        cubetas = [inicio + dt.timedelta(weeks=w) for w in range((today - inicio).days // 7 + 1)]
        etiqueta = lambda d: "Sem. " + d.strftime("%d/%m/%y")
        clave = lambda d: d - dt.timedelta(days=d.weekday())
    else:
        cubetas = [inicio + i * DAY for i in range(n)]
        etiqueta = dia_corto if n <= 7 else (lambda d: d.strftime("%d/%m"))
        clave = lambda d: d
    pos = {c: i for i, c in enumerate(cubetas)}
    series = {k: [0] * len(cubetas) for k in SKILL_KEYS}
    for d, e in by.items():
        if inicio <= d <= today:
            i = pos.get(clave(d))
            if i is not None:
                for k in SKILL_KEYS:
                    series[k][i] += e.get(k) or 0
    totales = [sum(series[k][i] for k in SKILL_KEYS) for i in range(len(cubetas))]
    dias_con = sum(1 for d, e in by.items() if inicio <= d <= today and total(e) > 0)
    return {
        "labels": [etiqueta(c) for c in cubetas], "semanal": semanal,
        "series": [{"key": k, "name": nm.split(" (")[0], "data": series[k]} for k, nm in SKILLS],
        "totales": totales, "habilidades": [{"name": nm.split(" (")[0], "min": sum(series[k])} for k, nm in SKILLS],
        "resumen": {"minutos": sum(totales), "dias_activos": dias_con, "dias": (today - inicio).days + 1,
                    "promedio": round(sum(totales) / max(1, (today - inicio).days + 1))},
        "minimo": db["config"]["minimo_diario"] * (7 if semanal else 1),
    }

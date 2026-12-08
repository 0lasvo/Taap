"""Motor del Pomodoro en el servidor: una sola fuente de verdad para todas las ventanas.

Las páginas web y la ventana flotante nativa leen y modifican este estado. Al terminar un bloque de
enfoque, sus minutos se registran solos en la habilidad elegida (aunque no haya ninguna ventana abierta).
El estado se guarda en la tabla config para sobrevivir a reinicios.
"""
import json
import threading
import time
import uuid
import datetime as dt

import datos
from datos import SKILLS
from db import conn

FASES = {"trabajo": "Enfoque", "corto": "Descanso corto", "largo": "Descanso largo"}
SKILL_NOMBRES = {k: n.split(" (")[0] for k, n in SKILLS}
DEF_CFG = {"trabajo": 25, "corto": 5, "largo": 15, "ciclos": 4, "autoDescanso": True, "autoTrabajo": False, "sonido": True}
DEF_FLOTANTE = {"tamano": "compacto", "x": None, "y": None, "encima": True, "tema": "claro"}
_lock = threading.RLock()
_estado = None


def _ahora_ms():
    return int(time.time() * 1000)


def _dur(fase, cfg):
    return int(cfg.get(fase, DEF_CFG[fase]) * 60000)


def _inicial():
    cfg = dict(DEF_CFG)
    return {"cfg": cfg, "habilidad": "listening", "fase": "trabajo", "estado": "idle", "duracion": _dur("trabajo", cfg),
            "restante": _dur("trabajo", cfg), "fin": 0, "inicio": None, "id": uuid.uuid4().hex, "hechos": 0,
            "dia": dt.date.today().isoformat(), "rev": 0, "aviso": None, "flotante": dict(DEF_FLOTANTE)}


def _cargar():
    global _estado
    if _estado is None:
        with conn() as c:
            r = c.execute("SELECT valor FROM config WHERE clave = 'pomodoro_estado'").fetchone()
        try:
            _estado = {**_inicial(), **json.loads(r["valor"])} if r else _inicial()
        except ValueError:
            _estado = _inicial()
        _estado["cfg"] = {**DEF_CFG, **(_estado.get("cfg") or {})}
        _estado["flotante"] = {**DEF_FLOTANTE, **(_estado.get("flotante") or {})}
    return _estado


def _guardar(s):
    s["rev"] = s.get("rev", 0) + 1
    with conn() as c:
        c.execute("INSERT OR REPLACE INTO config VALUES ('pomodoro_estado', ?)", (json.dumps(s),))


def restante(s=None):
    s = s or _cargar()
    return max(0, s["fin"] - _ahora_ms()) if s["estado"] == "run" else s["restante"]


def _nuevo_bloque(s, fase, correr):
    s.update(fase=fase, id=uuid.uuid4().hex, duracion=_dur(fase, s["cfg"]), inicio=None)
    if correr:
        s.update(estado="run", fin=_ahora_ms() + s["duracion"], inicio=dt.datetime.now().isoformat(timespec="seconds"))
    else:
        s.update(estado="idle", restante=s["duracion"])


GRACIA_MS = 10 * 60_000  # si un bloque terminó hace más de 10 min con la app cerrada, no se acredita


def _registrar(s, minutos, completo, cuando=None):
    """Registra el bloque en el día en que terminó (no en el día en que se abrió la app)."""
    if minutos >= 1 and s["habilidad"] in SKILL_NOMBRES:
        fin = cuando or dt.datetime.now()
        datos.pomodoro_registrar(s["id"], fin.date(), s["inicio"], fin.isoformat(timespec="seconds"),
                                 s["habilidad"], min(240, minutos), completo)


def _completar(s):
    """El bloque llegó a cero: registra (si era enfoque) y pasa a la siguiente fase."""
    if s["fase"] == "trabajo":
        mins = round(s["duracion"] / 60000)
        _registrar(s, mins, True, dt.datetime.fromtimestamp(s["fin"] / 1000))
        s["hechos"] += 1
        largo = s["hechos"] % s["cfg"]["ciclos"] == 0
        texto = f"¡Bloque terminado! +{mins} min de {SKILL_NOMBRES.get(s['habilidad'], '')}. Toca {'descanso largo' if largo else 'descanso'}."
        _nuevo_bloque(s, "largo" if largo else "corto", s["cfg"]["autoDescanso"])
    else:
        texto = "Descanso terminado. ¿Listo para el siguiente bloque?"
        _nuevo_bloque(s, "trabajo", s["cfg"]["autoTrabajo"])
    s["aviso"] = {"n": (s.get("aviso") or {}).get("n", 0) + 1, "texto": texto}


def get():
    """Estado actual (completa el bloque si ya terminó)."""
    with _lock:
        s = _cargar()
        cambio = False
        if s["estado"] == "run" and _ahora_ms() - s["fin"] > GRACIA_MS:
            # La app estuvo cerrada: no sabemos si estudiaste, así que no se inventan minutos.
            _nuevo_bloque(s, "trabajo", False)
            s["aviso"] = {"n": (s.get("aviso") or {}).get("n", 0) + 1,
                          "texto": "Un Pomodoro quedó abierto mientras Taap estaba cerrada y no se registró."}
            cambio = True
        while s["estado"] == "run" and _ahora_ms() >= s["fin"]:
            _completar(s)
            cambio = True
        hoy = dt.date.today().isoformat()
        if s.get("dia") != hoy and s["estado"] == "idle":
            s.update(dia=hoy, hechos=0)
            cambio = True
        if cambio:
            _guardar(s)
        return s


def publico():
    s = get()
    return {**{k: v for k, v in s.items() if k != "flotante"}, "restante": restante(s), "ahora": _ahora_ms(),
            "skills": SKILL_NOMBRES, "fases": FASES}


def accion(nombre, **kw):
    """Acciones: start, pause, toggle, reset, skip, guardar, skill, cfg. Devuelve (estado, mensaje)."""
    with _lock:
        s = get()
        msg = None
        if nombre == "toggle":
            nombre = "pause" if s["estado"] == "run" else "start"
        if nombre == "start" and s["estado"] != "run":
            s["fin"] = _ahora_ms() + (s["duracion"] if s["estado"] == "idle" else s["restante"])
            s["inicio"] = s["inicio"] or dt.datetime.now().isoformat(timespec="seconds")
            s.update(estado="run", dia=dt.date.today().isoformat())
        elif nombre == "pause" and s["estado"] == "run":
            s.update(restante=restante(s), estado="pause")
        elif nombre == "reset":
            _nuevo_bloque(s, s["fase"], False)
        elif nombre == "skip":
            if s["fase"] == "trabajo":
                s["hechos"] += 1
                sig = "largo" if s["hechos"] % s["cfg"]["ciclos"] == 0 else "corto"
            else:
                sig = "trabajo"
            _nuevo_bloque(s, sig, False)
        elif nombre == "guardar":
            if s["fase"] == "trabajo" and s["estado"] != "idle":
                mins = int((s["duracion"] - restante(s)) // 60000)
                _registrar(s, mins, False)
                msg = f"+{mins} min guardados" if mins >= 1 else "Menos de 1 minuto: no se guardó nada."
                _nuevo_bloque(s, "trabajo", False)
        elif nombre == "skill" and kw.get("habilidad") in SKILL_NOMBRES:
            s["habilidad"] = kw["habilidad"]
        elif nombre == "cfg":
            c = s["cfg"]
            for k in ("trabajo", "corto", "largo"):
                if k in kw:
                    try:
                        c[k] = max(1, min(240, int(kw[k])))
                    except (TypeError, ValueError):
                        pass
            if "ciclos" in kw:
                try:
                    c["ciclos"] = max(1, min(12, int(kw["ciclos"])))
                except (TypeError, ValueError):
                    pass
            for k in ("autoDescanso", "autoTrabajo", "sonido"):
                if k in kw:
                    c[k] = bool(kw[k])
            if s["estado"] == "idle":
                s["duracion"] = s["restante"] = _dur(s["fase"], c)
        _guardar(s)
        return s, msg


def enfoque_activo():
    """¿Hay un bloque de enfoque corriendo o en pausa? (su tiempo se acreditará al terminar)."""
    s = get()
    return s["fase"] == "trabajo" and s["estado"] in ("run", "pause")


# ---------------- Preferencias de la ventana flotante ----------------
def flotante():
    with _lock:
        return dict(get()["flotante"])


def set_flotante(**kw):
    with _lock:
        s = get()
        f = s["flotante"]
        if kw.get("tamano") in ("minimo", "compacto", "detalle"):
            f["tamano"] = kw["tamano"]
        if kw.get("tema") in ("claro", "oscuro"):
            f["tema"] = kw["tema"]
        if "encima" in kw:
            f["encima"] = bool(kw["encima"])
        for k in ("x", "y"):
            if k in kw:
                f[k] = int(kw[k]) if kw[k] is not None else None
        _guardar(s)
        return dict(f)


def resumen_hoy():
    """Minutos de hoy por habilidad (para la ventana flotante)."""
    hoy = dt.date.today()
    e = datos.registro_get(hoy) or {}
    cfg = datos.get_config()
    skills = [{"k": k, "name": SKILL_NOMBRES[k], "min": int(e.get(k) or 0)} for k, _ in SKILLS]
    return {"total": sum(x["min"] for x in skills), "meta": cfg["meta_diaria"], "minimo": cfg["minimo_diario"], "skills": skills}


def _vigilar():
    while True:  # completa los bloques a tiempo aunque no haya ninguna ventana abierta
        try:
            get()
        except Exception:  # noqa: BLE001 — el vigilante nunca debe morir
            pass
        time.sleep(1)


def iniciar_vigilante():
    t = threading.Thread(target=_vigilar, daemon=True, name="pomodoro")
    t.start()
    return t

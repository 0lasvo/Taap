"""Taap — tu plan de inglés hasta C2. App web local (solo esta computadora). Ejecutar: python app.py o desktop.py"""
import os
import json
import time
import hmac
import secrets
import threading
import sqlite3
import webbrowser
import datetime as dt

from flask import Flask, render_template, request, redirect, url_for, session, flash, abort, jsonify, send_file

import rutas
import db
import datos
import stats
import vocab
import retos
import reglas
import perfil
import practica
import gramatica
import escucha
import habla_datos
import curso
import apariencia
import pomodoro as pomo
import sync
from datos import SKILLS, SKILL_KEYS, FASES, LEVELS, to_date, to_int

INST = os.path.join(rutas.DATOS, "instance")
AUTH_FILE = os.path.join(INST, "auth.json")
KEY_FILE = os.path.join(INST, "secret.key")
HOST, PORT = "127.0.0.1", 5000  # solo accesible desde esta computadora
os.makedirs(INST, exist_ok=True)
db.init()  # crea/migra la base SQLite
practica._tablas()  # lecturas hechas y textos escritos
gramatica.tablas()  # lecciones de gramática hechas
escucha.tablas()  # audios de comprensión auditiva hechos
sync.migrar()  # identificadores globales para sincronizar entre computadoras
pomo.iniciar_vigilante()  # completa los bloques del Pomodoro a tiempo, haya o no ventanas abiertas


def _secret_key():
    if not os.path.exists(KEY_FILE):
        with open(KEY_FILE, "w") as f:
            f.write(secrets.token_hex(32))
    with open(KEY_FILE) as f:
        return f.read().strip()


app = Flask(__name__, template_folder=os.path.join(rutas.RECURSOS, "templates"),
            static_folder=os.path.join(rutas.RECURSOS, "static"))
app.config.update(
    SECRET_KEY=_secret_key(),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Strict",
    PERMANENT_SESSION_LIFETIME=dt.timedelta(hours=4),
)

HOSTS_LOCALES = ("127.0.0.1", "localhost")


def _migrar_login_antiguo():
    """Versiones anteriores tenían usuario y contraseña: el usuario pasa a ser el nombre del perfil."""
    viejo = os.path.join(INST, "auth.json")
    if os.path.exists(viejo) and not perfil.get()["completo"]:
        try:
            with open(viejo, encoding="utf-8") as f:
                perfil.guardar(nombre=json.load(f).get("usuario", ""))
        except (OSError, ValueError):
            pass


_migrar_login_antiguo()


def _csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


@app.context_processor
def _ctx():
    p = perfil.get()
    return {"csrf_token": _csrf_token, "SKILLS": SKILLS, "FASES": FASES, "LEVELS": LEVELS,
            "perfil": p, "avatar": perfil.avatar_info(p["avatar"]), "APP_VERSION": rutas.VERSION,
            "paleta": apariencia.actual(), "paleta_css": apariencia.css_vars()}


@app.before_request
def _guard():
    # Sin login: Taap solo atiende a esta computadora. Rechazar otros nombres de host evita que una página
    # web maliciosa use "DNS rebinding" para leer tus datos a través del navegador.
    if request.host.rsplit(":", 1)[0].strip("[]") not in HOSTS_LOCALES:
        abort(403)
    if request.endpoint in ("static", "api_ping", "api_mostrar"):
        return
    session.permanent = True
    if request.method == "POST":
        sent = request.form.get("csrf") or request.headers.get("X-CSRF", "")
        if not session.get("csrf") or not hmac.compare_digest(sent, session["csrf"]):
            if request.path.startswith("/api/"):
                return jsonify({"error": "La página estaba abierta desde hace mucho. Recárgala e intenta de nuevo."}), 400
            abort(400, "Token de seguridad inválido. Recarga la página.")
    if not perfil.get()["completo"] and request.endpoint != "bienvenida":
        if request.path.startswith("/api/"):
            return jsonify({"error": "Crea tu perfil primero."}), 409
        return redirect(url_for("bienvenida"))


@app.after_request
def _headers(resp):
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; media-src 'self' blob:; "
        "form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
    return resp


@app.errorhandler(sqlite3.OperationalError)
def _db_error(e):
    msg = ("La base de datos está ocupada (¿la tienes abierta en otro programa?). Intenta de nuevo."
           if "locked" in str(e) else f"Error de base de datos: {e}")
    if request.path.startswith("/api/"):
        return jsonify({"error": msg}), 503
    flash(msg, "error")
    return redirect(request.referrer or url_for("dashboard"))


# ---------------- Perfil ----------------
def _leer_perfil_form():
    edad = to_int(request.form.get("edad"))
    avatar = request.form.get("avatar", "")
    foto = request.form.get("foto", "")
    if avatar == "foto":
        avatar = foto if perfil.foto_valida(foto) else None
    return request.form.get("nombre", "").strip(), edad, avatar


@app.route("/bienvenida", methods=["GET", "POST"])
def bienvenida():
    if perfil.get()["completo"]:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        nombre, edad, avatar = _leer_perfil_form()
        if not nombre:
            flash("Escribe tu nombre.", "error")
        else:
            perfil.guardar(nombre=nombre, edad=edad, avatar=avatar or perfil.AVATARES[0][0])
            nivel = request.form.get("nivel") if request.form.get("nivel") in LEVELS else "A1"
            meta = to_int(request.form.get("meta_diaria"))
            datos.set_config(fecha_inicio=dt.date.today(), nivel_actual=nivel,
                             meta_diaria=meta if meta and 5 <= meta <= 1440 else None)
            # El mazo empieza dos niveles por debajo del tuyo: repasar lo básico va rápido con «Ya la sé».
            idx = max(0, LEVELS.index(nivel) - 2)
            vocab.set_config(nivel_inicio=vocab.LEVELS[min(idx, len(vocab.LEVELS) - 1)])
            flash(f"¡Bienvenido a Taap, {nombre.split()[0]}!", "ok")
            return redirect(url_for("dashboard"))
    return render_template("bienvenida.html", mini=True, avatares=perfil.AVATARES)


@app.route("/perfil", methods=["GET", "POST"])
def perfil_view():
    if request.method == "POST":
        nombre, edad, avatar = _leer_perfil_form()
        if not nombre:
            flash("El nombre no puede quedar vacío.", "error")
        else:
            perfil.guardar(nombre=nombre, edad=edad, avatar=avatar)
            if request.form.get("avatar") == "foto" and not avatar:
                flash("La imagen no es válida o es muy grande. Prueba con otra.", "error")
            else:
                flash("Perfil actualizado.", "ok")
        return redirect(url_for("perfil_view"))
    return render_template("perfil.html", avatares=perfil.AVATARES, s=stats.compute(datos.load()), v=vocab.stats())


# ---------------- Páginas ----------------
@app.route("/")
def dashboard():
    db_ = datos.load()
    return render_template("dashboard.html", s=stats.compute(db_), v=vocab.stats(), hoy=_resumen_hoy(),
                           ap=vocab.aprendizaje())


@app.route("/api/dashboard/serie")
def api_dashboard_serie():
    dias = to_int(request.args.get("dias"))
    return jsonify(stats.serie(datos.load(), dias if dias in (7, 30, 90, 365) else 0))


@app.route("/api/dia")
def api_dia():
    f = to_date(request.args.get("fecha")) or dt.date.today()
    e = datos.registro_get(f) or {}
    with db.conn() as c:
        voc = c.execute("SELECT repasos, nuevas, aciertos FROM historial_vocab WHERE fecha = ?", (f.isoformat(),)).fetchone()
        rets = c.execute("SELECT modo, aciertos, total, puntos FROM retos WHERE fecha = ? ORDER BY id", (f.isoformat(),)).fetchall()
    return jsonify({
        "fecha": f.isoformat(), "titulo": stats.dia_largo(f),
        "skills": [{"k": k, "name": n.split(" (")[0], "min": int(e.get(k) or 0)} for k, n in SKILLS],
        "total": stats.total(e) if e else 0, "notas": e.get("notas") or "", "energia": e.get("energia"),
        "pomodoros": [{"hab": dict(SKILLS).get(p["habilidad"], "").split(" (")[0], "min": p["minutos"], "fin": p["fin"][11:16]}
                      for p in datos.pomodoros_del_dia(f)],
        "vocab": dict(voc) if voc else None, "retos": [dict(r) for r in rets],
        "editar": url_for("registro", fecha=f.isoformat()), "minimo": datos.get_config()["minimo_diario"],
    })


@app.route("/api/registro/sumar", methods=["POST"])
def api_registro_sumar():
    """Registro rápido desde el dashboard: suma (o resta) minutos a una habilidad de hoy."""
    d = request.get_json(silent=True) or {}
    hab, minutos = d.get("habilidad"), to_int(d.get("minutos")) or 0
    if hab not in SKILL_KEYS or not -240 <= minutos <= 240 or minutos == 0:
        return jsonify({"error": "Datos inválidos"}), 400
    hoy = dt.date.today()
    if minutos > 0:
        datos.registro_sumar(hoy, hab, minutos)
    else:
        with db.conn() as c:
            c.execute(f"UPDATE registro SET {hab} = MAX(0, {hab} + ?), actualizado = ? WHERE fecha = ?",
                      (minutos, datos.marca(), hoy.isoformat()))
    s = stats.compute(datos.load())
    return jsonify({**_resumen_hoy(), "racha": s["racha"], "prom7": s["prom7"], "horas": s["horas"]})


@app.route("/api/vocab/pronostico")
def api_vocab_pronostico():
    hoy = dt.date.today()
    dias = [hoy + dt.timedelta(days=i) for i in range(7)]
    with db.conn() as c:
        rows = dict(c.execute("""SELECT MAX(proxima, ?) AS d, COUNT(*) FROM progreso
                                 WHERE estado IN ('aprendiendo', 'repaso', 'conocida') AND proxima <= ? GROUP BY 1""",
                              (hoy.isoformat(), dias[-1].isoformat())).fetchall())
    return jsonify({"labels": ["Hoy", "Mañana"] + [stats.dia_corto(d) for d in dias[2:]],
                    "data": [rows.get(d.isoformat(), 0) for d in dias]})


# ---------------- Vocabulario ----------------
@app.route("/vocab")
def vocab_inicio():
    return render_template("vocab.html", v=vocab.stats())


@app.route("/vocab/estudiar")
def vocab_estudiar():
    return render_template("estudiar.html", cfg=vocab.get_config())


@app.route("/vocab/reglas")
def vocab_reglas():
    return render_template("reglas.html", generales=reglas.GENERALES, por_nivel=reglas.POR_NIVEL,
                           falsos=sorted(reglas.FALSOS_AMIGOS.items()), nivel=datos.get_config()["nivel_actual"])


@app.route("/vocab/retos")
def vocab_retos():
    return render_template("retos.html", modos=retos.MODOS, records=retos.records(),
                           niveles=vocab.LEVELS, cfg=vocab.get_config(), v=vocab.stats())


@app.route("/api/vocab/reto")
def api_vocab_reto():
    a = request.args
    ids = [i for i in a.get("ids", "").split(",") if i][:60] or None
    return jsonify(retos.generar(modo=a.get("modo", "mixto"), fuente=a.get("fuente", "estudiadas"),
                                 nivel=a.get("nivel", ""), n=to_int(a.get("n")) or 15, ids=ids))


@app.route("/api/vocab/reto/terminar", methods=["POST"])
def api_vocab_reto_terminar():
    d = request.get_json(silent=True) or {}
    modo = d.get("modo") if d.get("modo") in retos.MODOS else "mixto"
    total = max(0, min(200, to_int(d.get("total")) or 0))
    aciertos = max(0, min(total, to_int(d.get("aciertos")) or 0))
    segundos = max(0, min(4 * 3600, to_int(d.get("segundos")) or 0))
    resultados = d.get("resultados")
    if not isinstance(resultados, list):  # compatibilidad: solo la lista de fallos
        resultados = [{"id": str(x), "tipo": "", "ok": False} for x in (d.get("fallos") or [])]
    res = retos.guardar(modo, aciertos, total, max(0, to_int(d.get("puntos")) or 0), segundos,
                        max(0, to_int(d.get("mejor_racha")) or 0), resultados)
    minutos = max(1, round(segundos / 60)) if segundos >= 30 else 0
    if minutos and pomo.enfoque_activo():  # ya lo cuenta el Pomodoro
        minutos = 0
    if minutos:  # el tiempo de los retos cuenta como Vocabulario
        vocab.add_session(segundos, minutos)
        datos.registro_sumar_vocab(dt.date.today(), minutos, 0)
    return jsonify({**res, "minutos": minutos})


@app.route("/vocab/config", methods=["POST"])
def vocab_config():
    vocab.set_config(nuevas_dia=to_int(request.form.get("nuevas_dia")),
                     nivel_inicio=request.form.get("nivel_inicio"),
                     audio_auto=request.form.get("audio_auto") == "1")
    flash("Preferencias de vocabulario guardadas.", "ok")
    return redirect(url_for("vocab_inicio"))


@app.route("/vocab/palabras")
def vocab_palabras():
    nivel = request.args.get("nivel", "")
    estado = request.args.get("estado", "")
    q = request.args.get("q", "")[:60]
    page = to_int(request.args.get("page")) or 1
    res = vocab.browse(nivel=nivel, estado=estado, q=q, page=page)
    return render_template("palabras.html", r=res, nivel=nivel, estado=estado, q=q,
                           niveles=vocab.LEVELS + ["Mías"])


@app.route("/vocab/palabras/editar", methods=["POST"])
def vocab_editar():
    cid = request.form.get("id", "")
    if request.form.get("accion") == "reiniciar":
        vocab.reset_word(cid)
        flash("Progreso de la palabra reiniciado.", "ok")
    else:
        vocab.set_translation(cid, request.form.get("tr", "")[:200])
        flash("Traducción guardada.", "ok")
    return redirect(request.referrer or url_for("vocab_palabras"))


@app.route("/vocab/palabras/nueva", methods=["POST"])
def vocab_nueva():
    w = request.form.get("w", "").strip()[:80]
    tr = request.form.get("tr", "").strip()[:200]
    if w and tr:
        vocab.add_word(w, tr, request.form.get("pos", "").strip()[:30])
        flash(f"“{w}” agregada. Aparecerá primero en tu próxima sesión.", "ok")
    else:
        flash("Escribe la palabra y su traducción.", "error")
    return redirect(request.referrer or url_for("vocab_palabras"))


@app.route("/api/vocab/sesion")
def api_vocab_sesion():
    return jsonify(vocab.session())


@app.route("/api/vocab/responder", methods=["POST"])
def api_vocab_responder():
    data = request.get_json(silent=True) or {}
    res = vocab.answer(str(data.get("id", "")), to_int(data.get("g")))
    if res is None:
        return jsonify({"error": "Tarjeta inválida"}), 400
    return jsonify(res)


@app.route("/api/vocab/reportar", methods=["POST"])
def api_vocab_reportar():
    d = request.get_json(silent=True) or {}
    ok = vocab.reportar(str(d.get("id", "")), d.get("tipo"), to_int(d.get("orden")))
    return (jsonify({"ok": True}) if ok else (jsonify({"error": "No encontrado"}), 404))


@app.route("/api/vocab/frase", methods=["POST"])
def api_vocab_frase():
    d = request.get_json(silent=True) or {}
    vocab.set_frase(str(d.get("id", "")), str(d.get("frase", "")))
    return jsonify({"ok": True})


@app.route("/api/vocab/traduccion", methods=["POST"])
def api_vocab_traduccion():
    data = request.get_json(silent=True) or {}
    vocab.set_translation(str(data.get("id", "")), str(data.get("tr", ""))[:200])
    return jsonify({"ok": True})


@app.route("/api/vocab/terminar", methods=["POST"])
def api_vocab_terminar():
    """Guarda la sesión y suma los minutos y las palabras nuevas al registro del día."""
    data = request.get_json(silent=True) or {}
    segundos = max(0, min(6 * 3600, to_int(data.get("segundos")) or 0))
    nuevas = max(0, min(500, to_int(data.get("nuevas")) or 0))
    minutos = max(1, round(segundos / 60)) if segundos >= 30 else 0
    aviso = None
    if minutos and pomo.enfoque_activo():  # ese tiempo ya lo está contando el Pomodoro: no se cuenta dos veces
        minutos, aviso = 0, "Tu Pomodoro ya está contando este tiempo, así que la sesión no suma minutos aparte."
    if segundos:
        vocab.add_session(segundos, minutos)
    if minutos or nuevas:
        datos.registro_sumar_vocab(dt.date.today(), minutos, nuevas)
    return jsonify({"ok": True, "minutos": minutos, "aviso": aviso})


# ---------------- Pomodoro ----------------
@app.route("/pomodoro")
def pomodoro():
    return render_template("pomodoro.html", hoy=_resumen_hoy())


@app.route("/pomodoro/mini")
def pomodoro_mini():
    return render_template("pomodoro_mini.html", mini=True, popout=True)


def _resumen_hoy():
    hoy = dt.date.today()
    cfg = datos.get_config()
    e = datos.registro_get(hoy) or {}
    skills = [{"k": k, "name": n.split(" (")[0], "min": int(e.get(k) or 0)} for k, n in SKILLS]
    poms = datos.pomodoros_del_dia(hoy)
    return {"fecha": hoy.isoformat(), "total": sum(x["min"] for x in skills), "skills": skills,
            "minimo": cfg["minimo_diario"], "meta": cfg["meta_diaria"],
            "pomodoros": len([p for p in poms if p["completo"]]),
            "bloques": [{"hab": dict(SKILLS).get(p["habilidad"], p["habilidad"]).split(" (")[0], "min": p["minutos"],
                         "fin": p["fin"][11:16], "completo": bool(p["completo"])} for p in poms]}


@app.route("/api/hoy")
def api_hoy():
    return jsonify(_resumen_hoy())


@app.route("/api/pomodoro/registrar", methods=["POST"])
def api_pomodoro_registrar():
    d = request.get_json(silent=True) or {}
    pid = str(d.get("id", ""))[:64]
    hab = d.get("habilidad")
    minutos = to_int(d.get("minutos")) or 0
    if not pid or hab not in SKILL_KEYS or not 1 <= minutos <= 240:
        return jsonify({"error": "Bloque inválido"}), 400
    ahora = dt.datetime.now()
    inicio = str(d.get("inicio", ""))[:19] or None
    datos.pomodoro_registrar(pid, ahora.date(), inicio, ahora.isoformat(timespec="seconds"), hab, minutos, bool(d.get("completo")))
    return jsonify(_resumen_hoy())


@app.route("/api/pomodoro")
def api_pomodoro():
    return jsonify({**pomo.publico(), "flotante_abierta": _flotante_abierta()})


@app.route("/api/pomodoro/accion", methods=["POST"])
def api_pomodoro_accion():
    d = request.get_json(silent=True) or {}
    nombre = d.pop("accion", "")
    if nombre not in ("start", "pause", "toggle", "reset", "skip", "guardar", "skill", "cfg"):
        return jsonify({"error": "Acción inválida"}), 400
    permitidas = ("habilidad", "trabajo", "corto", "largo", "ciclos", "autoDescanso", "autoTrabajo", "sonido")
    _, msg = pomo.accion(nombre, **{k: d[k] for k in permitidas if k in d})
    out = {"estado": {**pomo.publico(), "flotante_abierta": _flotante_abierta()}, "mensaje": msg}
    if nombre == "guardar":
        out["hoy"] = _resumen_hoy()
    return jsonify(out)


def _flotante_abierta():
    f = app.config.get("FLOTANTE")
    return bool(f and f.abierta())


@app.route("/api/flotante", methods=["GET", "POST"])
def api_flotante():
    """Controla la ventana flotante nativa (solo existe cuando Taap se abre como app de escritorio)."""
    f = app.config.get("FLOTANTE")
    if request.method == "POST" and f:
        d = request.get_json(silent=True) or {}
        acc = d.get("accion")
        if acc not in ("abrir", "cerrar", "alternar", "tamano", "esquina", "encima", "tema"):
            return jsonify({"error": "Acción inválida"}), 400
        f.enviar(acc, d.get("valor"))
        f.esperar(0.6)
    return jsonify({"disponible": bool(f), "abierta": bool(f and f.abierta()), "prefs": pomo.flotante()})


@app.route("/api/mostrar", methods=["POST"])
def api_mostrar():
    """Lo llama un segundo Taap.exe que se abrió con Taap ya en marcha: en vez de abrir otra Taap, esta
    trae al frente su ventana (o abre una si no queda ninguna). Solo atiende al lanzador, que conoce la clave
    guardada en la carpeta de datos (así una página web no puede andar abriendo ventanas)."""
    mostrar, clave = app.config.get("MOSTRAR"), app.config.get("CLAVE_LANZADOR")
    if not mostrar or not clave or not hmac.compare_digest(request.headers.get("X-Taap-Clave", ""), clave):
        abort(403)
    mostrar()
    return jsonify({"ok": True})


@app.route("/api/ventana/encima", methods=["POST"])
def api_ventana_encima():
    """Mantiene la ventana flotante del Pomodoro siempre visible (solo Windows)."""
    d = request.get_json(silent=True) or {}
    return jsonify({"ok": ventana_encima(bool(d.get("on", True)))})


@app.route("/api/ping")
def api_ping():
    return jsonify({"app": "taap"})


def ventana_encima(on):
    if os.name != "nt":
        return False
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    hallada = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def _cb(hwnd, _):
        n = user32.GetWindowTextLengthW(hwnd)
        if n and user32.IsWindowVisible(hwnd):
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            if buf.value.startswith("⏱"):  # título de la ventana flotante: "⏱ 24:59 · …"
                hallada.append(hwnd)
        return True

    user32.EnumWindows(_cb, 0)
    for hwnd in hallada:  # HWND_TOPMOST = -1, HWND_NOTOPMOST = -2; SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE
        user32.SetWindowPos(hwnd, wintypes.HWND(-1 if on else -2), 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)
    return bool(hallada)


# ---------------- Práctica: lectura, shadowing, escritura, test de ubicación ----------------
# ---------------- Mi curso ----------------
@app.route("/curso")
def curso_inicio():
    av = curso.avance()
    meta = datos.get_config()["meta_diaria"]
    return render_template("curso.html", av=av, en_curso=curso.nivel_en_curso(av), criterios=curso.CRITERIOS,
                           plan=curso.plan_semanal(meta), meta=meta)


# ---------------- Gramática ----------------
@app.route("/gramatica")
def gramatica_inicio():
    por_nivel, resumen = gramatica.curso()
    nivel = datos.get_config()["nivel_actual"]
    return render_template("gramatica.html", por_nivel=por_nivel, resumen=resumen, nivel=nivel,
                           sugerida=gramatica.siguiente_recomendada(nivel), aprobada=gramatica.APROBADA)


@app.route("/gramatica/<lid>")
def gramatica_leccion(lid):
    l = gramatica.leccion(lid)
    if not l:
        abort(404)
    return render_template("gramatica_leccion.html", l=l, aprobada=gramatica.APROBADA)


@app.route("/api/gramatica/terminar", methods=["POST"])
def api_gramatica_terminar():
    d = request.get_json(silent=True) or {}
    total = max(0, min(100, to_int(d.get("total")) or 0))
    res = gramatica.guardar(str(d.get("id", "")), to_int(d.get("aciertos")) or 0, total,
                            max(0, min(4 * 3600, to_int(d.get("segundos")) or 0)), pomo.enfoque_activo())
    if res is None:
        return jsonify({"error": "Lección no encontrada"}), 400
    return jsonify(res)


@app.route("/practica")
def practica_inicio():
    with db.conn() as c:
        n_lect = c.execute("SELECT COUNT(DISTINCT lectura) FROM lecturas_hechas").fetchone()[0]
        n_esc = c.execute("SELECT COUNT(*) FROM escritos").fetchone()[0]
        n_esc_aud = c.execute("SELECT COUNT(DISTINCT audio) FROM escuchas_hechas").fetchone()[0]
        test = c.execute("""SELECT nivel, fecha FROM tests WHERE test = 'Test de ubicación de Taap'
                            ORDER BY fecha DESC, id DESC LIMIT 1""").fetchone()
    return render_template("practica.html", n_lect=n_lect, n_total=len(practica.lecturas()), n_esc=n_esc,
                           n_esc_aud=n_esc_aud, n_aud=len(escucha.AUDIOS),
                           test=dict(test) if test else None, ia=bool(practica.clave_ia()))


@app.route("/practica/lectura")
def practica_lecturas():
    return render_template("lecturas.html", lecturas=practica.lecturas(), niveles=vocab.LEVELS,
                           nivel=datos.get_config()["nivel_actual"])


@app.route("/practica/lectura/<lid>")
def practica_lectura(lid):
    l = practica.lectura(lid)
    if not l:
        abort(404)
    return render_template("lectura.html", l=l)


@app.route("/api/practica/palabra")
def api_practica_palabra():
    r = practica.buscar(request.args.get("w", "")[:40])
    return jsonify(r or {"encontrada": False})


@app.route("/api/practica/estudiar", methods=["POST"])
def api_practica_estudiar():
    d = request.get_json(silent=True) or {}
    return jsonify({"ok": practica.estudiar_hoy(str(d.get("id", "")))})


@app.route("/api/practica/lectura/terminar", methods=["POST"])
def api_practica_lectura_terminar():
    d = request.get_json(silent=True) or {}
    l = practica.lectura(str(d.get("id", "")))
    if not l:
        return jsonify({"error": "Lectura desconocida"}), 400
    total = len(l["preguntas"])
    aciertos = max(0, min(total, to_int(d.get("aciertos")) or 0))
    segundos = max(0, min(3 * 3600, to_int(d.get("segundos")) or 0))
    practica.guardar_lectura(l["id"], aciertos, total, segundos)
    return jsonify({"ok": True, "minutos": practica.sumar_minutos("reading", segundos, pomo.enfoque_activo())})


@app.route("/practica/escucha")
def practica_escuchas():
    return render_template("escuchas.html", audios=escucha.lista(), nivel=datos.get_config()["nivel_actual"])


@app.route("/practica/escucha/<aid>")
def practica_escucha(aid):
    a = escucha.audio(aid)
    if not a:
        abort(404)
    return render_template("escucha.html", a=a)


@app.route("/api/practica/escucha/terminar", methods=["POST"])
def api_practica_escucha_terminar():
    d = request.get_json(silent=True) or {}
    total = max(0, min(20, to_int(d.get("total")) or 0))
    res = escucha.guardar(str(d.get("id", "")), to_int(d.get("aciertos")) or 0, total, to_int(d.get("escuchas")) or 1,
                          max(0, min(3 * 3600, to_int(d.get("segundos")) or 0)), pomo.enfoque_activo())
    if res is None:
        return jsonify({"error": "Audio no encontrado"}), 400
    return jsonify(res)


@app.route("/practica/pronunciacion")
def practica_pronunciacion():
    cs = habla_datos.CONTRASTES
    actual = next((c for c in cs if c["id"] == request.args.get("c")), cs[0])
    return render_template("pronunciacion.html", contrastes=cs, actual=actual)


@app.route("/practica/conversacion")
def practica_conversaciones():
    temas = {n: [t for t in habla_datos.TEMAS if t["nivel"] == n] for n in vocab.LEVELS}
    return render_template("conversaciones.html", temas=temas, nivel=datos.get_config()["nivel_actual"])


@app.route("/practica/conversacion/<tid>")
def practica_conversacion(tid):
    t = next((x for x in habla_datos.TEMAS if x["id"] == tid), None)
    if not t:
        abort(404)
    return render_template("conversacion.html", t=t)


@app.route("/practica/shadowing")
def practica_shadowing():
    return render_template("shadowing.html", niveles=vocab.LEVELS, nivel=datos.get_config()["nivel_actual"])


@app.route("/api/practica/shadowing")
def api_practica_shadowing():
    return jsonify({"frases": practica.frases_shadowing(request.args.get("nivel", ""), 10)})


@app.route("/api/practica/minutos", methods=["POST"])
def api_practica_minutos():
    """Tiempo de shadowing (speaking) que se suma al día."""
    d = request.get_json(silent=True) or {}
    hab = d.get("habilidad") if d.get("habilidad") in ("speaking", "listening") else "speaking"
    segundos = max(0, min(3 * 3600, to_int(d.get("segundos")) or 0))
    return jsonify({"minutos": practica.sumar_minutos(hab, segundos, pomo.enfoque_activo())})


@app.route("/practica/escritura")
def practica_escritura():
    nivel = request.args.get("nivel")
    if nivel not in vocab.LEVELS:
        nivel = datos.get_config()["nivel_actual"] if datos.get_config()["nivel_actual"] in vocab.LEVELS else "A2"
    return render_template("escritura.html", temas=practica.TEMAS, meta=practica.PALABRAS_META, nivel=nivel,
                           niveles=vocab.LEVELS, escritos=practica.escritos(), ia=bool(practica.clave_ia()))


@app.route("/practica/escritura/<int:eid>")
def practica_escrito(eid):
    e = practica.escrito(eid)
    if not e:
        abort(404)
    return render_template("escrito.html", e=e, ia=bool(practica.clave_ia()),
                           copiar=practica.prompt_para_copiar(e["texto"], e["tema"], e["nivel"]))


@app.route("/api/practica/escritura", methods=["POST"])
def api_practica_escritura():
    d = request.get_json(silent=True) or {}
    texto = str(d.get("texto", "")).strip()[:8000]
    tema = str(d.get("tema", "")).strip()[:300]
    nivel = d.get("nivel") if d.get("nivel") in vocab.LEVELS else "B1"
    accion = d.get("accion")
    eid = to_int(d.get("id"))
    if eid:  # volver a corregir un texto guardado
        e = practica.escrito(eid)
        if not e:
            return jsonify({"error": "Texto no encontrado"}), 404
        texto, tema, nivel = e["texto"], e["tema"], e["nivel"]
    if accion == "copiar":
        return jsonify({"prompt": practica.prompt_para_copiar(texto, tema, nivel)})
    if practica.contar_palabras(texto) < 5:
        return jsonify({"error": "Escribe al menos unas cuantas frases."}), 400
    minutos = 0
    if not eid:
        segundos = max(0, min(4 * 3600, to_int(d.get("segundos")) or 0))
        eid = practica.guardar_escrito(nivel, tema, texto, segundos)
        minutos = practica.sumar_minutos("writing", segundos, pomo.enfoque_activo())
    out = {"id": eid, "minutos": minutos, "url": url_for("practica_escrito", eid=eid)}
    if accion == "corregir":
        try:
            out["correccion"] = practica.corregir_con_ia(texto, tema, nivel)
            practica.guardar_escrito(nivel, tema, texto, 0, out["correccion"], eid=eid)
        except practica.ErrorIA as e:
            out["error_ia"] = str(e)
    return jsonify(out)


@app.route("/config/ia", methods=["POST"])
def config_ia():
    if not practica.IA_ACTIVA:
        flash("La corrección con IA está desactivada.", "ok")
    elif request.form.get("borrar"):
        practica.set_clave_ia("")
        flash("Clave de IA eliminada.", "ok")
    elif request.form.get("clave", "").strip():
        practica.set_clave_ia(request.form["clave"][:300])
        flash("Clave de IA guardada.", "ok")
    return redirect(url_for("config"))


@app.route("/practica/test")
def practica_test():
    return render_template("test_nivel.html")


@app.route("/api/practica/test")
def api_practica_test():
    return jsonify(practica.test_generar())


@app.route("/api/practica/test/evaluar", methods=["POST"])
def api_practica_test_evaluar():
    d = request.get_json(silent=True) or {}
    voc = [{"nivel": v.get("nivel") if v.get("nivel") in vocab.LEVELS else "", "si": bool(v.get("si"))}
           for v in (d.get("vocab") or []) if isinstance(v, dict)][:200]
    gram = []
    for g in [g for g in (d.get("gramatica") or []) if isinstance(g, dict)][:100]:
        i = to_int(g.get("i"))  # se corrige aquí, con la respuesta original
        if i is not None and 0 <= i < len(practica.GRAMATICA):
            nv, _, ops, ok = practica.GRAMATICA[i]
            gram.append({"nivel": nv, "ok": str(g.get("respuesta", "")) == ops[ok]})
    if not voc or not gram:
        return jsonify({"error": "Responde el test completo."}), 400
    res = practica.test_evaluar(voc, gram)
    practica.test_guardar(res)
    return jsonify(res)


@app.route("/practica/test/aplicar", methods=["POST"])
def practica_test_aplicar():
    nivel = request.form.get("nivel")
    if nivel in vocab.LEVELS:
        datos.set_config(nivel_actual=nivel)
        if request.form.get("mazo"):
            vocab.set_config(nivel_inicio=vocab.LEVELS[max(0, vocab.LEVELS.index(nivel) - 1)])
        flash(f"Tu nivel actual ahora es {nivel}.", "ok")
    return redirect(url_for("practica_inicio"))


# ---------------- Registro diario ----------------
@app.route("/registro", methods=["GET", "POST"])
def registro():
    cfg = datos.get_config()
    if request.method == "POST":
        f = to_date(request.form.get("fecha"))
        if not f:
            flash("Fecha inválida.", "error")
            return redirect(url_for("registro"))
        if f > dt.date.today():
            flash("No puedes registrar un día que todavía no llega.", "error")
            return redirect(url_for("registro"))
        e = {"fecha": f, "fase": request.form.get("fase") if request.form.get("fase") in FASES else ""}
        for k in SKILL_KEYS:
            e[k] = max(0, min(1440, to_int(request.form.get(k)) or 0))
        nuevas = to_int(request.form.get("anki_nuevas"))
        e["anki_nuevas"] = max(0, nuevas) if nuevas is not None else None
        en = to_int(request.form.get("energia"))
        e["energia"] = en if en in (1, 2, 3, 4, 5) else None
        e["notas"] = request.form.get("notas", "").strip()[:1000]
        if not datos.registro_upsert(e, version=request.form.get("version", "")):
            actual = datos.registro_get(f) or {}
            detalle = ", ".join(f"{n.split(' (')[0]} {actual.get(k) or 0}" for k, n in SKILLS if actual.get(k))
            flash("Este día cambió mientras lo editabas (por ejemplo, el Pomodoro o una sesión de Vocabulario sumaron "
                  f"minutos). No se guardó para no borrar nada. Ahora tiene: {detalle or 'sin minutos'}. "
                  "Revisa los valores y vuelve a guardar.", "error")
            return redirect(url_for("registro", fecha=f.isoformat()))
        t = stats.total(e)
        msg = f"Guardado: {t} min el {f.strftime('%d/%m/%Y')}."
        if t >= cfg["minimo_diario"]:
            msg += " ✔ Día cumplido, ¡racha a salvo!"
        flash(msg, "ok")
        return redirect(url_for("registro", fecha=f.isoformat()))

    fecha = min(to_date(request.args.get("fecha")) or dt.date.today(), dt.date.today())
    actual = datos.registro_get(fecha) or {"fecha": fecha, "fase": datos.ultima_fase()}
    recientes = list(reversed(datos.registro_all()))[:60]
    for r in recientes:
        r["total"] = stats.total(r)
    return render_template("registro.html", e=actual, recientes=recientes,
                           prev=(fecha - dt.timedelta(days=1)).isoformat(),
                           next=(fecha + dt.timedelta(days=1)).isoformat(),
                           es_hoy=(fecha == dt.date.today()), hoy_iso=dt.date.today().isoformat(),
                           minimo=cfg["minimo_diario"], meta=cfg["meta_diaria"])


@app.route("/registro/borrar", methods=["POST"])
def registro_borrar():
    f = to_date(request.form.get("fecha"))
    if f:
        datos.registro_delete(f)
        flash("Registro eliminado.", "ok")
    return redirect(url_for("registro"))


# ---------------- Hitos ----------------
@app.route("/hitos")
def hitos():
    tests = [(t["id"], t) for t in datos.tests_all()]
    logros = [(l["id"], l) for l in datos.logros_all()]
    hechos = sum(1 for _, l in logros if l["hecho"])
    return render_template("hitos.html", tests=tests, logros=logros,
                           hechos=hechos, total=len(logros), hoy=dt.date.today().isoformat())


@app.route("/hitos/test", methods=["POST"])
def test_nuevo():
    datos.test_add(
        fecha=to_date(request.form.get("fecha")) or dt.date.today(),
        test=request.form.get("test", "").strip()[:100],
        puntaje=request.form.get("puntaje", "").strip()[:30],
        nivel=request.form.get("nivel") if request.form.get("nivel") in LEVELS[1:] else "",
        habilidad=request.form.get("habilidad", "").strip()[:60],
        notas=request.form.get("notas", "").strip()[:500])
    flash("Test registrado.", "ok")
    return redirect(url_for("hitos"))


@app.route("/hitos/test/borrar", methods=["POST"])
def test_borrar():
    i = to_int(request.form.get("idx"))
    if i is not None:
        datos.test_delete(i)
        flash("Test eliminado.", "ok")
    return redirect(url_for("hitos"))


@app.route("/hitos/logro", methods=["POST"])
def logro_toggle():
    res = datos.logro_toggle(to_int(request.form.get("idx")))
    if res and res[1]:
        flash(f"🎉 ¡Logro desbloqueado! {res[0]}", "ok")
    return redirect(url_for("hitos"))


@app.route("/hitos/logro/nuevo", methods=["POST"])
def logro_nuevo():
    txt = request.form.get("logro", "").strip()[:200]
    nivel = request.form.get("nivel")
    if txt and nivel in LEVELS:
        datos.logro_add(nivel, txt)
        flash("Logro agregado.", "ok")
    return redirect(url_for("hitos"))


# ---------------- Ajustes ----------------
@app.route("/config", methods=["GET", "POST"])
def config():
    if request.method == "POST":
        meta, minimo = to_int(request.form.get("meta_diaria")), to_int(request.form.get("minimo_diario"))
        datos.set_config(
            fecha_inicio=to_date(request.form.get("fecha_inicio")),
            meta_diaria=meta if meta and 5 <= meta <= 1440 else None,
            minimo_diario=minimo if minimo and 1 <= minimo <= 1440 else None,
            nivel_actual=request.form.get("nivel_actual") if request.form.get("nivel_actual") in LEVELS else None)
        flash("Configuración guardada.", "ok")
        return redirect(url_for("config"))
    aviso = sync._cfg("sync_aviso")
    if aviso:
        flash(aviso, "ok")
        sync._set_cfg(aviso="")
    clave = practica.clave_ia()
    oculta = (clave[:7] + "…" + clave[-4:]) if len(clave) > 14 else ("•••" if clave else "")
    return render_template("config.html", c=datos.get_config(), archivo=db.DB_PATH, version=rutas.VERSION,
                           paletas=apariencia.PALETAS, ia_clave=oculta, ia_activa=practica.IA_ACTIVA,
                           sync=sync.estado())


# ---------------- Cuenta de Google y sincronización ----------------
def _sync_texto(e):
    if not e.get("ultima"):
        return "Todavía no se ha sincronizado."
    try:
        m = dt.datetime.fromisoformat(e["ultima"])
        return f"Última sincronización: {m:%d/%m/%Y %H:%M}"
    except ValueError:
        return ""


@app.context_processor
def _ctx_sync():
    e = sync.estado()
    return {"sync_on": e["conectado"], "sync_texto": _sync_texto(e)}


@app.route("/cuenta/google")
def cuenta_google():
    try:
        return redirect(sync.url_login(request.host_url.rstrip("/") + url_for("cuenta_google_listo")))
    except sync.SyncError as e:
        flash(str(e), "error")
        return redirect(url_for("config") + "#cuenta")


@app.route("/cuenta/google/listo")
def cuenta_google_listo():
    # Google vuelve aquí. La cookie de sesión es SameSite=Strict y no viaja en esta petición, así que se responde
    # con una página que redirige: esa segunda navegación ya es del propio sitio y la sesión vuelve a estar.
    if request.args.get("error"):
        msg = "Cancelaste el inicio de sesión con Google." if request.args["error"] == "access_denied" else               f"Google devolvió un error: {request.args['error']}."
        sync._set_cfg(error=msg)
    else:
        try:
            email = sync.completar_login(request.args.get("state"), request.args.get("code", ""))
            sync._set_cfg(error="", aviso=f"Conectado como {email}.")
            try:
                sync.sincronizar("inicio de sesión")
            except sync.SyncError:
                pass  # el error queda guardado y se muestra en Ajustes
        except sync.SyncError as e:
            sync._set_cfg(error=str(e))
    destino = url_for("config") + "#cuenta"
    html = (f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={destino}">'
            f'<title>Taap</title><p style="font-family:sans-serif">Volviendo a Taap… <a href="{destino}">Continuar</a></p>')
    return html


@app.route("/cuenta/salir", methods=["POST"])
def cuenta_salir():
    sync.cerrar_sesion()
    flash("Sesión de Google cerrada. Tus datos siguen en esta computadora.", "ok")
    return redirect(url_for("config") + "#cuenta")


@app.route("/config/sync", methods=["POST"])
def config_sync():
    sync.set_auto("1" in request.form.getlist("auto"))
    flash("Preferencia de sincronización guardada.", "ok")
    return redirect(url_for("config") + "#cuenta")


@app.route("/api/sync", methods=["POST"])
def api_sync():
    try:
        r = sync.sincronizar("manual")
    except sync.SyncError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({**r, "texto": _sync_texto(sync.estado())})


@app.route("/api/apariencia", methods=["POST"])
def api_apariencia():
    d = request.get_json(silent=True) or {}
    if not apariencia.guardar(d.get("paleta")):
        return jsonify({"error": "Paleta desconocida"}), 400
    return jsonify({"ok": True, "paleta": d["paleta"], "css": apariencia.css_vars(d["paleta"])})


@app.route("/exportar")
def exportar():
    """Descarga una copia de tus datos en Excel (solo para ver o respaldar: la app no lee este archivo)."""
    import io
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    wb.remove(wb.active)
    hfont, hfill = Font(name="Arial", bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F3864")
    consultas = [
        ("Registro", "SELECT * FROM registro_con_total ORDER BY fecha"),
        ("Tests", "SELECT fecha, test, puntaje, nivel, habilidad, notas FROM tests ORDER BY fecha"),
        ("Logros", "SELECT nivel, logro, hecho_en FROM logros ORDER BY id"),
        ("Vocabulario", """SELECT p.palabra, p.nivel, p.tipo, COALESCE(p.traduccion_usuario, p.traduccion) AS traduccion,
                                  g.estado, g.intervalo, g.repeticiones, g.fallos, g.proxima, g.ultima
                           FROM progreso g JOIN palabras p ON p.id = g.palabra_id ORDER BY g.proxima"""),
        ("Mis palabras", "SELECT palabra, tipo, traduccion FROM palabras WHERE propia = 1 ORDER BY orden"),
        ("Historial vocab", "SELECT * FROM historial_vocab ORDER BY fecha"),
    ]
    with db.conn() as c:
        for nombre, sql in consultas:
            cur = c.execute(sql)
            ws = wb.create_sheet(nombre)
            ws.append([d[0] for d in cur.description])
            for cell in ws[1]:
                cell.font, cell.fill = hfont, hfill
            for row in cur:
                ws.append(list(row))
            ws.freeze_panes = "A2"
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = min(50, max([10] + [len(str(x.value or "")) + 2 for x in col]))
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name=f"taap_{dt.date.today().isoformat()}.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@app.route("/guia")
def guia():
    return render_template("guia.html", s=stats.compute(datos.load()))


if __name__ == "__main__":
    url = f"http://{HOST}:{PORT}"
    print(f"\n  Taap corriendo en {url}\n  Cierra esta ventana para apagarlo.\n")
    threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    app.run(host=HOST, port=PORT, debug=False)

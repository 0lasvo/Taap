"""Pruebas automáticas de Taap. Usan una base de datos temporal: nunca tocan tus datos.

Ejecutar desde la carpeta del proyecto:   python -m unittest discover -s tests -v
"""
import datetime as dt
import os
import shutil
import sys
import tempfile
import unittest

DATOS_PRUEBA = tempfile.mkdtemp(prefix="taap_pruebas_")
os.environ["TAAP_DATOS"] = DATOS_PRUEBA                      # antes de importar la app
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as webapp  # noqa: E402  (crea la base temporal y carga el mazo)
import datos  # noqa: E402
import formas as F  # noqa: E402
import perfil  # noqa: E402
import pomodoro as pomo  # noqa: E402
import practica  # noqa: E402
import ipa  # noqa: E402
import retos  # noqa: E402
import vocab  # noqa: E402
from db import conn  # noqa: E402

HOY = dt.date.today()


def tearDownModule():
    shutil.rmtree(DATOS_PRUEBA, ignore_errors=True)


def progreso(pid):
    with conn() as c:
        return dict(c.execute("SELECT * FROM progreso WHERE palabra_id = ?", (pid,)).fetchone())


def cliente():
    perfil.guardar(nombre="Prueba")
    c = webapp.app.test_client()
    c.get("/")
    with c.session_transaction() as s:
        tok = s["csrf"]
    return c, tok


class Formas(unittest.TestCase):
    def test_verbos(self):
        self.assertEqual((F.verbo("go")["past"], F.verbo("go")["pp"]), ("went", "gone"))
        self.assertEqual(F.verbo("stop")["past"], "stopped")
        self.assertEqual(F.verbo("visit")["past"], "visited")
        self.assertEqual(F.verbo("study")["s3"], "studies")
        self.assertEqual(F.verbo("give up")["past"], "gave up")
        self.assertIsNone(F.formas("am", "verbo"))  # ya es una forma conjugada

    def test_plurales_y_comparativos(self):
        self.assertEqual(F.plural("child"), "children")
        self.assertEqual(F.plural("city"), "cities")
        self.assertIsNone(F.plural("information"))
        self.assertEqual(F.comparativo("big"), ("bigger", "the biggest"))
        self.assertIsNone(F.comparativo("absent"))

    def test_c1_sin_gramatica_incorrecta(self):
        know = dict(F.modos(F.formas("know", "verbo"))["tiempos"])
        self.assertNotIn("Presente continuo", know)          # ✗ I am knowing
        happen = dict(F.modos(F.formas("happen", "verbo"))["tiempos"])
        self.assertNotIn("Voz pasiva", happen)               # ✗ it was happened
        work = dict(F.modos(F.formas("work", "verbo"))["tiempos"])
        self.assertIn("Presente continuo", work)


class RepasoEspaciado(unittest.TestCase):
    def test_nueva(self):
        self.assertEqual(vocab.schedule(None, 3, HOY)["intervalo"], 2)

    def test_ya_la_se_vuelve(self):
        p = vocab.schedule(None, 0, HOY, "w1")
        self.assertEqual(p["estado"], "conocida")
        self.assertIsNotNone(p["proxima"])                   # antes: None (nunca volvía)
        self.assertGreaterEqual(p["intervalo"], 80)

    def test_olvido_reaprende_sin_empezar_de_cero(self):
        p = {"estado": "repaso", "intervalo": 30, "facilidad": 2.5, "repeticiones": 5, "fallos": 0,
             "proxima": HOY.isoformat(), "ultima": (HOY - dt.timedelta(days=30)).isoformat()}
        olvido = vocab.schedule(p, 1, HOY)
        self.assertEqual((olvido["intervalo"], olvido["estado"], olvido["fallos"]), (0, "aprendiendo", 1))
        self.assertIsNotNone(olvido["estabilidad"])
        iv = vocab.schedule(olvido, 3, HOY)["intervalo"]
        self.assertTrue(1 <= iv < 30, iv)

    def test_fsrs_activo_y_ordenado(self):
        self.assertEqual(vocab.ALGORITMO, "FSRS")
        p = {"estado": "repaso", "intervalo": 10, "facilidad": 2.5, "repeticiones": 3, "fallos": 0,
             "proxima": HOY.isoformat(), "ultima": (HOY - dt.timedelta(days=10)).isoformat(),
             "estabilidad": 10.0, "dificultad": 5.0}
        ivs = [vocab.schedule(p, g, HOY)["intervalo"] for g in (2, 3, 4)]
        self.assertEqual(ivs, sorted(set(ivs)))                 # Difícil < Bien < Fácil
        self.assertGreater(ivs[1], 10)

    def test_migracion_desde_sm2(self):
        viejo = {"estado": "repaso", "intervalo": 40, "facilidad": 2.5, "repeticiones": 6, "fallos": 0,
                 "proxima": HOY.isoformat(), "ultima": (HOY - dt.timedelta(days=40)).isoformat()}
        nuevo = vocab.schedule(viejo, 3, HOY)
        self.assertGreater(nuevo["intervalo"], 40)            # no pierde lo que ya sabías
        self.assertIsNotNone(nuevo["dificultad"])

    def test_repaso_tardio_cuenta(self):
        base = {"estado": "repaso", "intervalo": 10, "facilidad": 2.5, "repeticiones": 3, "fallos": 0}
        a_tiempo = vocab.schedule({**base, "proxima": HOY.isoformat()}, 3, HOY)["intervalo"]
        tarde = vocab.schedule({**base, "proxima": (HOY - dt.timedelta(days=8)).isoformat()}, 3, HOY)["intervalo"]
        self.assertGreater(tarde, a_tiempo)

    def test_variacion_estable(self):
        p = {"estado": "repaso", "intervalo": 20, "facilidad": 2.5, "repeticiones": 4, "fallos": 0, "proxima": HOY.isoformat()}
        self.assertEqual(vocab.schedule(p, 3, HOY, "w9")["intervalo"], vocab.schedule(p, 3, HOY, "w9")["intervalo"])

    def test_sesion_sin_palabras_sin_traduccion(self):
        nuevas = vocab.session()["nuevas"]
        self.assertTrue(nuevas)
        self.assertTrue(all(c["tr"] for c in nuevas))


class Pomodoro(unittest.TestCase):
    def setUp(self):
        pomo.accion("reset")
        if pomo.get()["fase"] != "trabajo":
            pomo.accion("skip")
        pomo.accion("skill", habilidad="speaking")

    def _minutos(self, fecha=HOY):
        return (datos.registro_get(fecha) or {}).get("speaking", 0) or 0

    def test_c4_bloque_fantasma_no_se_acredita(self):
        antes = self._minutos()
        pomo.accion("start")
        s = pomo._cargar()
        s["fin"] -= 3 * 24 * 3600 * 1000
        pomo._guardar(s)
        e = pomo.get()
        self.assertEqual(self._minutos(), antes)
        self.assertEqual((e["fase"], e["estado"]), ("trabajo", "idle"))

    def test_bloque_terminado_se_acredita(self):
        antes = self._minutos()
        pomo.accion("start")
        s = pomo._cargar()
        s["fin"] = pomo._ahora_ms() - 1000                   # terminó hace 1 s
        pomo._guardar(s)
        pomo.get()
        self.assertEqual(self._minutos(), antes + 25)

    def test_m1_parametros_inesperados(self):
        c, tok = cliente()
        r = c.post("/api/pomodoro/accion", json={"accion": "skill", "nombre": "x", "habilidad": "reading"},
                   headers={"X-CSRF": tok})
        self.assertEqual(r.status_code, 200)


class Registro(unittest.TestCase):
    def test_c3_no_borra_minutos_sumados_mientras_editabas(self):
        f = HOY - dt.timedelta(days=3)
        datos.registro_upsert({"fecha": f, "fase": "Fase 1", "listening": 10})
        version = datos.registro_get(f)["actualizado"]
        datos.registro_sumar(f, "listening", 25)              # el Pomodoro suma mientras el formulario está abierto
        ok = datos.registro_upsert({"fecha": f, "fase": "Fase 1", "listening": 10}, version=version)
        self.assertFalse(ok)
        self.assertEqual(datos.registro_get(f)["listening"], 35)

    def test_m6_fecha_futura(self):
        c, tok = cliente()
        manana = (HOY + dt.timedelta(days=1)).isoformat()
        c.post("/registro", data={"csrf": tok, "fecha": manana, "listening": "30", "version": ""})
        self.assertIsNone(datos.registro_get(HOY + dt.timedelta(days=1)))


class Retos(unittest.TestCase):
    def test_opciones_sin_respuestas_duplicadas(self):
        for modo in ("formas", "traduccion", "frases"):
            for q in retos.generar(modo, "nivel", "A2", 15)["preguntas"]:
                textos = [o["t"].lower() for o in q["opciones"]]
                self.assertEqual(len(textos), len(set(textos)), (modo, q["prompt"], textos))

    def test_c2_escribir_acepta_sinonimos(self):
        qs = [q for q in retos.generar("escribir", "nivel", "A1", 30)["preguntas"]]
        self.assertTrue(any(q.get("sinonimos") for q in qs))

    def test_c2_solo_fallos_fiables_penalizan(self):
        with conn() as c:
            pid = c.execute("SELECT id FROM palabras WHERE nivel = 'A1' LIMIT 1").fetchone()[0]
        vocab.answer(pid, 4)
        antes = progreso(pid)
        self.assertIsNotNone(antes["estabilidad"])            # FSRS guarda su estado en la base
        r = retos.guardar("escribir", 0, 1, 0, 60, 0, [{"id": pid, "tipo": "escribir", "ok": False}])
        despues = progreso(pid)
        self.assertEqual(r["penalizadas"], 0)
        self.assertEqual(despues["intervalo"], antes["intervalo"])   # no se reinicia
        self.assertEqual(despues["proxima"], HOY.isoformat())         # solo se adelanta a hoy
        r = retos.guardar("formas", 0, 1, 0, 60, 0, [{"id": pid, "tipo": "forma", "ok": False}])
        self.assertEqual(r["penalizadas"], 1)


class Seguridad(unittest.TestCase):
    def test_host_ajeno_rechazado(self):
        c, _ = cliente()
        self.assertEqual(c.get("/", headers={"Host": "evil.example.com"}).status_code, 403)

    def test_post_sin_csrf(self):
        c, _ = cliente()
        self.assertEqual(c.post("/api/pomodoro/accion", json={"accion": "start"}).status_code, 400)


class Paginas(unittest.TestCase):
    def test_todas_cargan(self):
        c, _ = cliente()
        for u in ["/", "/registro", "/pomodoro", "/pomodoro/mini", "/vocab", "/vocab/palabras", "/vocab/estudiar",
                  "/vocab/reglas", "/vocab/retos", "/hitos", "/guia", "/config", "/perfil", "/api/hoy", "/api/pomodoro",
                  "/vocab/palabras?estado=atascadas", "/vocab/palabras?estado=reportadas",
                  "/api/vocab/reto?modo=dictado&fuente=nivel&nivel=A2&n=8", "/api/vocab/reto?fuente=no_estudiadas&nivel=B1&n=8",
                  "/practica", "/practica/lectura", "/practica/lectura/b1-decir-no", "/practica/shadowing",
                  "/practica/escritura", "/practica/test", "/api/practica/test", "/api/practica/shadowing?nivel=B1",
                  "/api/practica/palabra?w=went", "/curso", "/gramatica", "/gramatica/a1-be", "/gramatica/c2-elipsis",
                  "/practica/escucha", "/practica/escucha/b2-noticias", "/practica/pronunciacion", "/practica/pronunciacion?c=th-s",
                  "/practica/conversacion", "/practica/conversacion/c1-cultura", "/practica/lectura/c2-memoria"]:
            self.assertEqual(c.get(u).status_code, 200, u)


class CursoNuevo(unittest.TestCase):
    def test_gramatica_y_escucha_guardan(self):
        c, tok = cliente()
        h = {"X-CSRF": tok}
        r = c.post("/api/gramatica/terminar", json={"id": "a1-be", "aciertos": 7, "total": 8, "segundos": 90}, headers=h)
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        self.assertTrue(r.get_json()["dominada"])
        self.assertEqual(c.post("/api/gramatica/terminar", json={"id": "no-existe", "aciertos": 1, "total": 2}, headers=h).status_code, 400)
        r = c.post("/api/practica/escucha/terminar", json={"id": "a1-cafe", "aciertos": 3, "total": 4, "escuchas": 2, "segundos": 40}, headers=h)
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        self.assertIn("a1-be", c.get("/gramatica").get_data(as_text=True))

    def test_contenido_consistente(self):
        import gramatica_datos, escucha_datos, habla_datos
        for l in gramatica_datos.LECCIONES:
            for e in l["ejercicios"]:
                if e["t"] == "opcion":
                    self.assertTrue(0 <= e["r"] < len(e["o"]), l["id"])
        for a in escucha_datos.AUDIOS:
            self.assertTrue(all(0 <= h < len(a["hablantes"]) for h, _ in a["lineas"]), a["id"])
            self.assertTrue(all(0 <= p["r"] < len(p["o"]) for p in a["preguntas"]), a["id"])
        self.assertTrue(all(len(p) == 2 for c in habla_datos.CONTRASTES for p in c["pares"]))


class Practica(unittest.TestCase):
    def test_ipa(self):
        self.assertEqual(ipa.de("hello"), "/həˈloʊ/")
        self.assertEqual(ipa.de("important"), "/ɪmˈpɔrtənt/")
        self.assertEqual(ipa.de("zzzx"), "")

    def test_buscar_forma_flexionada(self):
        r = practica.buscar("went")
        self.assertTrue(r["encontrada"])
        self.assertEqual(r["base"], "go")
        self.assertTrue(practica.buscar("children")["encontrada"])

    def test_lecturas_validas(self):
        ls = practica.lecturas()
        self.assertEqual({l["nivel"] for l in ls}, set(vocab.LEVELS))
        for l in ls:
            self.assertEqual(len({l["id"] for l in ls}), len(ls))
            for q in l["preguntas"]:
                self.assertTrue(0 <= q["correcta"] < len(q["opciones"]), (l["id"], q["q"]))
                self.assertEqual(len(set(q["opciones"])), len(q["opciones"]))

    def test_lectura_suma_minutos_a_reading(self):
        c, tok = cliente()
        antes = (datos.registro_get(HOY) or {}).get("reading", 0) or 0
        r = c.post("/api/practica/lectura/terminar", json={"id": "a1-vecino", "aciertos": 3, "segundos": 300},
                   headers={"X-CSRF": tok}).get_json()
        if not pomo.enfoque_activo():
            self.assertEqual((datos.registro_get(HOY) or {}).get("reading"), antes + r["minutos"])
            self.assertEqual(r["minutos"], 5)

    def test_estudiar_desde_lectura(self):
        pid = practica.buscar("neighbor")["id"]
        with conn() as c:
            c.execute("DELETE FROM progreso WHERE palabra_id = ?", (pid,))
        practica.estudiar_hoy(pid)
        self.assertEqual(progreso(pid)["proxima"], HOY.isoformat())
        self.assertEqual(vocab.answer(pid, 3)["card"]["iv"], 2)          # se trata como nueva en FSRS

    def test_test_de_ubicacion(self):
        t = practica.test_generar()
        self.assertEqual(len(t["gramatica"]), 24)
        reales = [{"nivel": v["nivel"], "si": v["nivel"] in ("A1", "A2", "B1")} for v in t["vocab"]]
        gram = [{"nivel": nv, "ok": nv in ("A1", "A2", "B1")} for nv, *_ in practica.GRAMATICA]
        self.assertEqual(practica.test_evaluar(reales, gram)["nivel"], "B1")
        tramposo = [{"nivel": v["nivel"], "si": True} for v in t["vocab"]]  # dice «sí» a todo
        self.assertEqual(practica.test_evaluar(tramposo, [{"nivel": "A1", "ok": True}])["nivel"], "A1")

    def test_api_test_corrige_en_servidor(self):
        c, tok = cliente()
        gram = [{"i": i, "respuesta": ops[ok]} for i, (_, _, ops, ok) in enumerate(practica.GRAMATICA)]
        voc = [{"nivel": nv, "si": True} for nv in vocab.LEVELS for _ in range(8)] + [{"nivel": "", "si": False}] * 12
        r = c.post("/api/practica/test/evaluar", json={"vocab": voc, "gramatica": gram}, headers={"X-CSRF": tok}).get_json()
        self.assertEqual(r["nivel"], "C2")

    def test_escritura_sin_ia_se_guarda(self):
        c, tok = cliente()
        r = c.post("/api/practica/escritura", json={"accion": "guardar", "texto": "I goed to the park yesterday with my friends.",
                                                   "tema": "Free writing", "nivel": "A2", "segundos": 120},
                   headers={"X-CSRF": tok}).get_json()
        self.assertTrue(r["id"])
        self.assertEqual(c.get(r["url"]).status_code, 200)
        p = c.post("/api/practica/escritura", json={"accion": "copiar", "id": r["id"]}, headers={"X-CSRF": tok}).get_json()
        self.assertIn("I goed to the park", p["prompt"])


if __name__ == "__main__":
    unittest.main()


class Sincronizacion(unittest.TestCase):
    """Dos «computadoras» (dos bases) sincronizando contra un Drive simulado en memoria."""

    class DriveFalso:
        def __init__(self):
            self.doc = None

        def leer(self):
            import copy
            return copy.deepcopy(self.doc)

        def escribir(self, datos):
            import copy
            self.doc = copy.deepcopy(datos)

    def setUp(self):
        import sqlite3
        import db
        import sync
        self.db, self.sync = db, sync
        self.orig = (db.DB_PATH, sync.BASE)
        d = tempfile.mkdtemp(prefix="taap_sync_", dir=DATOS_PRUEBA)
        self.dev = {}
        for n in ("A", "B"):
            ruta = os.path.join(d, f"{n}.db")
            src, out = sqlite3.connect(self.orig[0]), sqlite3.connect(ruta)
            src.backup(out); out.close(); src.close()
            self.dev[n] = (ruta, os.path.join(d, f"base_{n}.json.gz"))
        self.drive = self.DriveFalso()

    def tearDown(self):
        self.db.DB_PATH, self.sync.BASE = self.orig

    def en(self, n):
        self.db.DB_PATH, self.sync.BASE = self.dev[n]

    def sincronizar(self, n):
        self.en(n)
        return self.sync.sincronizar("prueba", almacen=self.drive)

    def test_combinar_tres_vias(self):
        s = self.sync
        base = {"registro": {"k": {"fecha": "2026-01-01", "vocab": 10, "listening": 0}}}
        local = {"registro": {"k": {"fecha": "2026-01-01", "vocab": 30, "listening": 0}}}
        remoto = {"registro": {"k": {"fecha": "2026-01-01", "vocab": 10, "listening": 20}}}
        m, sub, rec = s.combinar(local, remoto, base)
        self.assertEqual(m["registro"]["k"]["vocab"], 30)       # +20 en A
        self.assertEqual(m["registro"]["k"]["listening"], 20)   # +20 en B
        # borrado en un lado y sin cambios en el otro: se borra
        m, _, _ = s.combinar({"tests": {}}, {"tests": {"x": {"uid": "x"}}}, {"tests": {"x": {"uid": "x"}}})
        self.assertNotIn("x", m["tests"])
        # progreso cambiado en ambos: gana el repaso más reciente
        l = {"progreso": {"p": {"palabra_id": "w1", "ultima": "2026-01-05", "repeticiones": 3}}}
        r = {"progreso": {"p": {"palabra_id": "w1", "ultima": "2026-01-07", "repeticiones": 2}}}
        m, _, _ = s.combinar(l, r, {"progreso": {"p": {"palabra_id": "w1", "ultima": "2026-01-01", "repeticiones": 1}}})
        self.assertEqual(m["progreso"]["p"]["ultima"], "2026-01-07")
        # primera sincronización de una computadora nueva: en ajustes gana Drive
        m, _, _ = s.combinar({"config": {"c": {"clave": "perfil_nombre", "valor": "Nuevo"}}},
                             {"config": {"c": {"clave": "perfil_nombre", "valor": "Ana"}}}, {}, primera=True)
        self.assertEqual(m["config"]["c"]["valor"], "Ana")

    def test_dos_computadoras(self):
        dia = "2026-03-10"
        # A estudia y sincroniza
        self.en("A")
        with conn() as c:
            c.execute("INSERT OR REPLACE INTO registro (fecha, vocab) VALUES (?, 25)", (dia,))
            c.execute("INSERT INTO tests (fecha, test, nivel) VALUES (?, 'Test A', 'B1')", (dia,))
            c.execute("INSERT OR REPLACE INTO config VALUES ('perfil_nombre', 'Ana')")
        r = self.sincronizar("A")
        self.assertGreater(r["subidos"], 0)
        # B (instalación nueva con otro nombre por defecto) recibe todo; su perfil no pisa el de Drive
        self.en("B")
        with conn() as c:
            c.execute("INSERT OR REPLACE INTO config VALUES ('perfil_nombre', 'Otro')")
        r = self.sincronizar("B")
        self.assertGreater(r["recibidos"], 0)
        with conn() as c:
            self.assertEqual(c.execute("SELECT vocab FROM registro WHERE fecha = ?", (dia,)).fetchone()[0], 25)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM tests WHERE test = 'Test A'").fetchone()[0], 1)
            self.assertEqual(c.execute("SELECT valor FROM config WHERE clave = 'perfil_nombre'").fetchone()[0], "Ana")
            # B estudia el mismo día y agrega otro test
            c.execute("UPDATE registro SET listening = 15 WHERE fecha = ?", (dia,))
            c.execute("INSERT INTO tests (fecha, test) VALUES (?, 'Test B')", (dia,))
        # mientras tanto A suma más vocabulario sin haber sincronizado
        self.en("A")
        with conn() as c:
            c.execute("UPDATE registro SET vocab = 40 WHERE fecha = ?", (dia,))
        self.sincronizar("B")
        self.sincronizar("A")
        with conn() as c:
            fila = c.execute("SELECT vocab, listening FROM registro WHERE fecha = ?", (dia,)).fetchone()
            self.assertEqual((fila[0], fila[1]), (40, 15))          # se conservan los minutos de ambas
            self.assertEqual(c.execute("SELECT COUNT(*) FROM tests WHERE test IN ('Test A', 'Test B')").fetchone()[0], 2)
            # A borra el test B: tras sincronizar, desaparece también en B
            c.execute("DELETE FROM tests WHERE test = 'Test B'")
        self.sincronizar("A")
        self.sincronizar("B")
        with conn() as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM tests WHERE test = 'Test B'").fetchone()[0], 0)
            self.assertEqual(c.execute("SELECT vocab, listening FROM registro WHERE fecha = ?", (dia,)).fetchone()[:], (40, 15))
        # sin cambios: no hay nada que subir ni recibir
        r = self.sincronizar("B")
        self.assertEqual((r["subidos"], r["recibidos"]), (0, 0))

    def test_estado_sin_credenciales(self):
        e = self.sync.estado()
        self.assertFalse(e["conectado"])
        with self.assertRaises(self.sync.SyncError):
            self.sync.sincronizar("prueba")
        r = cliente()[0].get("/config")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Cuenta y sincronización", r.get_data(as_text=True))

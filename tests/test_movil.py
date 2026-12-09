"""La app del iPhone (movil/) debe programar los repasos y combinar la sincronización EXACTAMENTE igual que la PC.

Genera casos con el código de Python (vocab.schedule y sync.combinar) y los repite con el JavaScript de movil/js
usando Node. Si Node no está instalado, se omite.
"""
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
import datetime as dt

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.environ.setdefault("TAAP_DATOS", tempfile.mkdtemp(prefix="taap_test_movil_"))
import sync  # noqa: E402
import vocab  # noqa: E402

NODE = shutil.which("node")


def _url(ruta):
    return "file:///" + os.path.join(RAIZ, ruta).replace("\\", "/")


def _node(script, modulo, casos):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(casos, f, default=str)
    try:
        r = subprocess.run([NODE, os.path.join(RAIZ, "tests", script), _url(modulo), f.name], capture_output=True, text=True, encoding="utf-8", timeout=120)
    finally:
        os.unlink(f.name)
    return r.stdout + r.stderr


@unittest.skipUnless(NODE, "Node no está instalado")
class Movil(unittest.TestCase):
    def test_fsrs_igual_que_python(self):
        random.seed(11)
        casos = []
        for _ in range(150):
            cid, hoy, p, pasos = f"w{random.randint(1, 9999)}", dt.date(2026, 1, 1) + dt.timedelta(days=random.randint(0, 300)), None, []
            for paso in range(random.randint(1, 10)):
                g = random.choice([0, 1, 2, 3, 3, 4]) if p is None else random.choice([1, 2, 3, 3, 4])
                if p:
                    hoy = dt.date.fromisoformat(p["proxima"]) + dt.timedelta(days=random.randint(-2, 15))
                antes = dict(p) if p else None
                p = vocab.schedule(p, g, hoy, cid)
                pasos.append({"antes": antes, "g": g, "hoy": hoy.isoformat(), "despues": p})
            casos.append({"cid": cid, "pasos": pasos})
        salida = _node("movil_fsrs.mjs", "movil/js/repaso.js", casos)
        total = sum(len(c["pasos"]) for c in casos)
        self.assertIn(f"{total} / {total} pasos idénticos", salida, salida[-2000:])

    def test_sync_igual_que_python(self):
        random.seed(5)

        def fila(t, k):
            if t == "progreso":
                return {"palabra_id": k, "estado": "repaso", "intervalo": random.randint(0, 30), "repeticiones": random.randint(0, 5),
                        "fallos": random.randint(0, 2), "ultima": "2026-12-%02d" % random.randint(1, 28)}
            if t == "registro":
                return {"fecha": k, "vocab": random.randint(0, 60), "gramatica": random.randint(0, 20), "palabras_nuevas": random.choice([None, 0, 4]),
                        "notas": random.choice(["", "x"]), "actualizado": "2026-12-09T1%d" % random.randint(0, 9)}
            if t == "logros":
                return {"nivel": "A2", "logro": k, "hecho_en": random.choice([None, "2026-12-01"])}
            return {"clave": k, "valor": str(random.randint(1, 9))}

        def doc():
            return {t: {json.dumps([f"k{i}"]): fila(t, f"k{i}") for i in range(5) if random.random() < 0.7}
                    for t in ("config", "registro", "progreso", "logros")}

        def mutar(d):
            d = json.loads(json.dumps(d))
            for t in d:
                for k in list(d[t]):
                    r = random.random()
                    if r < 0.15:
                        del d[t][k]
                    elif r < 0.4:
                        d[t][k] = fila(t, json.loads(k)[0])
            return d
        casos = []
        for _ in range(200):
            base = doc()
            local, remoto, primera = mutar(base), mutar(base), random.random() < 0.2
            comb, s, r = sync.combinar(local, remoto, base, primera)
            casos.append({"local": local, "remoto": remoto, "base": base, "primera": primera, "comb": comb, "s": s, "r": r})
        salida = _node("movil_sync.mjs", "movil/js/sincro.js", casos)
        self.assertIn("200 / 200 combinaciones idénticas", salida, salida[-2000:])


if __name__ == "__main__":
    unittest.main()

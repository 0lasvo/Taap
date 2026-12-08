"""Genera ejemplos.json: hasta 3 frases de ejemplo (inglés + español) por palabra, usando distintas formas
de la palabra (pasado, gerundio, plural…) para mostrar cómo se emplea.

Fuente: Tatoeba (https://tatoeba.org), licencia CC BY 2.0 FR. Descarga en una carpeta:
  https://downloads.tatoeba.org/exports/per_language/spa/spa-eng_links.tsv.bz2
  https://downloads.tatoeba.org/exports/per_language/spa/spa_sentences.tsv.bz2
  https://downloads.tatoeba.org/exports/per_language/eng/eng_sentences.tsv.bz2
Uso: python herramientas/generar_ejemplos.py <carpeta_con_los_bz2>
"""
import bz2
import json
import os
import re
import sys
from collections import defaultdict

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import formas as F  # noqa: E402

TOKEN = re.compile(r"[a-z]+(?:'[a-z]+)?")
MAX_POR_TOKEN = 600
POR_PALABRA = 3


def leer(ruta):
    with bz2.open(ruta, "rt", encoding="utf-8", errors="replace") as f:
        for linea in f:
            yield linea.rstrip("\n").split("\t")


def cargar_pares(carpeta):
    links = {}
    for spa, eng in leer(os.path.join(carpeta, "spa-eng_links.tsv.bz2")):
        links.setdefault(int(eng), int(spa))
    spa_ids = set(links.values())
    es = {int(i): t for i, _, t in leer(os.path.join(carpeta, "spa_sentences.tsv.bz2")) if int(i) in spa_ids}
    pares = []
    for i, _, t in leer(os.path.join(carpeta, "eng_sentences.tsv.bz2")):
        i = int(i)
        if i not in links or links[i] not in es:
            continue
        en, sp = t.strip(), es[links[i]].strip()
        n = len(en.split())
        if not (3 <= n <= 13) or len(en) > 85 or len(sp) > 110 or not re.match(r"^[A-Z\"']", en):
            continue
        if re.search(r"[^\x20-\x7E’]", en):  # solo ASCII en inglés: evita frases raras
            continue
        pares.append((en, sp))
    pares.sort(key=lambda p: (len(p[0]), p[0]))  # las cortas primero: son las mejores para aprender
    vistos, unicos = set(), []
    for en, sp in pares:
        if en.lower() not in vistos:
            vistos.add(en.lower())
            unicos.append((en, sp))
    return unicos


def indexar(pares):
    idx = defaultdict(list)
    for k, (en, _) in enumerate(pares):
        for tok in set(TOKEN.findall(en.lower())):
            lst = idx[tok]
            if len(lst) < MAX_POR_TOKEN:
                lst.append(k)
    return idx


def formas_de(palabra, tipo):
    """Lista de (forma, etiqueta) para buscar en las frases."""
    w = palabra.strip().lower()
    f = F.formas(palabra, tipo) or {}
    out = [(w, "base")]
    if f.get("t") == "verbo":
        igual = f["past"] == f["pp"]
        for k, et in (("s3", "3ª persona"), ("past", "pasado / participio" if igual else "pasado"),
                      ("pp", "pasado / participio" if igual else "participio"), ("ing", "gerundio")):
            for v in f[k].split("/"):
                out.append((v.lower(), et))
    elif f.get("t") == "sustantivo" and f.get("pl"):
        out.append((f["pl"].lower(), "plural"))
    elif f.get("t") == "adjetivo" and f.get("comp") and not f["comp"].startswith("more"):
        out.append((f["comp"].split("/")[0].lower(), "comparativo"))
        out.append((f["sup"].split("/")[0].replace("the ", "").lower(), "superlativo"))
    vistos, res = set(), []
    for v, et in out:
        if v not in vistos:
            vistos.add(v)
            res.append((v, et))
    return res


def buscar(pares, idx, forma):
    toks = forma.split()
    cands = idx.get(toks[0], [])
    if len(toks) == 1:
        return cands
    patron = re.compile(r"\b" + r"\s+".join(map(re.escape, toks)) + r"\b")
    return [k for k in cands if patron.search(pares[k][0].lower())]


def main(carpeta):
    pares = cargar_pares(carpeta)
    print("pares útiles:", len(pares))
    idx = indexar(pares)
    palabras = []
    for nombre in ("vocab_base.json", "vocab_extra.json"):
        ruta = os.path.join(RAIZ, nombre)
        if os.path.exists(ruta):
            palabras += json.load(open(ruta, encoding="utf-8"))
    uso = defaultdict(int)  # para no repetir la misma frase en muchas palabras
    salida = {}
    for e in palabras:
        if len(e["w"]) < 2:
            continue
        elegidos, usadas = [], set()
        por_forma = [(v, et, buscar(pares, idx, v)) for v, et in formas_de(e["w"], e.get("pos", ""))]
        ronda = 0
        while len(elegidos) < POR_PALABRA and any(len(c) > ronda for _, _, c in por_forma) and ronda < 40:
            for v, et, cands in por_forma:
                if len(elegidos) >= POR_PALABRA:
                    break
                for k in cands[ronda * 3:(ronda + 1) * 3]:
                    if k in usadas or uso[k] >= 2:
                        continue
                    if et != "base" and any(x[2] == et for x in elegidos):
                        break
                    elegidos.append((pares[k][0], pares[k][1], et if et != "base" else ""))
                    usadas.add(k)
                    uso[k] += 1
                    break
            ronda += 1
        if elegidos:
            salida[e["id"]] = elegidos
    with open(os.path.join(RAIZ, "ejemplos.json"), "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, separators=(",", ":"))
    print(f"palabras con ejemplos: {len(salida)} de {len(palabras)}")


if __name__ == "__main__":
    main(sys.argv[1])

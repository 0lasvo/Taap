"""Genera ipa.json (pronunciación en IPA, inglés de EE. UU.) para las palabras del mazo a partir de CMUdict.

Uso:  python herramientas/generar_ipa.py RUTA/cmudict.dict
CMUdict: Copyright (C) 1993-2015 Carnegie Mellon University (licencia BSD, ver LICENCIA_CMUDICT.txt).
Se ejecuta una sola vez; la app solo lee ipa.json.
"""
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

VOCALES = {"AA": "ɑ", "AE": "æ", "AO": "ɔ", "AW": "aʊ", "AY": "aɪ", "EH": "ɛ", "EY": "eɪ", "IH": "ɪ",
           "IY": "i", "OW": "oʊ", "OY": "ɔɪ", "UH": "ʊ", "UW": "u"}
CONS = {"B": "b", "CH": "tʃ", "D": "d", "DH": "ð", "F": "f", "G": "ɡ", "HH": "h", "JH": "dʒ", "K": "k", "L": "l",
        "M": "m", "N": "n", "NG": "ŋ", "P": "p", "R": "r", "S": "s", "SH": "ʃ", "T": "t", "TH": "θ", "V": "v",
        "W": "w", "Y": "j", "Z": "z", "ZH": "ʒ"}
def _ataques():
    """Ataques de sílaba posibles en inglés (para poner la marca de acento antes de la sílaba correcta)."""
    simples = "P B T D K G F V TH DH S Z SH ZH HH CH JH M N L R W Y".split()
    dobles = ("P L|B L|K L|G L|F L|S L|P R|B R|T R|D R|K R|G R|F R|TH R|SH R|T W|D W|K W|G W|S W|TH W|"
              "S P|S T|S K|S M|S N|S F|P Y|B Y|K Y|F Y|V Y|M Y|HH Y|S P L|S P R|S T R|S K R|S K W|S K L")
    return {(s,) for s in simples} | {tuple(d.split()) for d in dobles.split("|")}


ATAQUES = _ataques()


def a_ipa(fonemas):
    """['HH', 'AH0', 'L', 'OW1'] → 'həˈloʊ'"""
    sil = []  # (consonantes previas, vocal ARPAbet, acento)
    cons = []
    for f in fonemas:
        m = re.fullmatch(r"([A-Z]+)([012])?", f)
        base, acento = m.group(1), m.group(2)
        if acento is not None:
            sil.append([cons, base, acento])
            cons = []
        else:
            cons.append(base)
    coda = cons
    if not sil:
        return None
    varias = len(sil) > 1
    prim = [i for i, x in enumerate(sil) if x[2] == "1"]
    for i, x in enumerate(sil):  # acento secundario pegado al principal: los diccionarios no lo marcan (important)
        if x[2] == "2" and any(abs(i - j) == 1 for j in prim):
            x[2] = "0" if x[1] not in ("AH", "ER") else "2"
    out = []
    for i, (cs, v, ac) in enumerate(sil):
        # dividir las consonantes entre la coda anterior y el ataque de esta sílaba (máximo ataque válido)
        corte = len(cs)
        if i > 0:
            for k in range(len(cs) + 1):
                if k == len(cs) or tuple(cs[k:]) in ATAQUES:
                    corte = k
                    break
            out.append("".join(CONS[c] for c in cs[:corte]))
            ataque = cs[corte:]
        else:
            ataque = cs
        marca = ("ˈ" if ac == "1" else "ˌ" if ac == "2" and not any(abs(i - j) == 1 for j in prim) else "") if varias else ""
        if v == "AH":
            voc = "ʌ" if ac in "12" else "ə"
        elif v == "ER":
            voc = "ɝ" if ac in "12" else "ɚ"
        else:
            voc = VOCALES[v]
        out.append(marca + "".join(CONS[c] for c in ataque) + voc)
    out.append("".join(CONS[c] for c in coda))
    return "".join(out)


def cargar_cmu(ruta):
    d = {}
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            linea = linea.split("#")[0].strip()
            if not linea:
                continue
            w, *fon = linea.split()
            w = re.sub(r"\(\d+\)$", "", w)
            d.setdefault(w.lower(), fon)  # la primera variante es la más común
    return d


def main(ruta):
    cmu = cargar_cmu(ruta)
    palabras = set()
    for archivo in ("vocab_base.json", "vocab_extra.json"):
        for e in json.load(open(os.path.join(RAIZ, archivo), encoding="utf-8")):
            palabras.add(e["w"].lower())
    # también las formas (went, children, bigger) y cada palabra de los ejemplos y las lecturas
    sys.path.insert(0, RAIZ)
    import formas
    extra = set()
    for archivo in ("vocab_base.json", "vocab_extra.json"):
        for e in json.load(open(os.path.join(RAIZ, archivo), encoding="utf-8")):
            f = json.loads(formas.to_json(e["w"], e.get("pos", "")) or "{}")
            for k in ("s3", "past", "pp", "ing", "pl", "comp", "sup"):
                for v in str(f.get(k) or "").split("/"):
                    extra.add(v.replace("the ", "").strip().lower())
    for ejs in json.load(open(os.path.join(RAIZ, "ejemplos.json"), encoding="utf-8")).values():
        for en, _, _ in ejs:
            extra |= {t.lower() for t in re.findall(r"[A-Za-z']+", en)}
    for l in json.load(open(os.path.join(RAIZ, "lecturas.json"), encoding="utf-8")):
        extra |= {t.lower() for t in re.findall(r"[A-Za-z']+", l["texto"])}
    palabras |= {w for w in extra if w and " " not in w and w in cmu}
    out, faltan = {}, []
    for w in sorted(palabras):
        partes = [p for p in re.split(r"[\s\-]+", w.replace("(", "").replace(")", "")) if p]
        trozos = [a_ipa(cmu[p]) if p in cmu else None for p in partes]
        if partes and all(trozos):
            out[w] = " ".join(trozos)
        else:
            faltan.append(w)
    datos = {"_fuente": "CMU Pronouncing Dictionary, Copyright (C) 1993-2015 Carnegie Mellon University. "
                        "Convertido a IPA (inglés de EE. UU.). Licencia en LICENCIA_CMUDICT.txt.", **out}
    with open(os.path.join(RAIZ, "ipa.json"), "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(out)} palabras con IPA; {len(faltan)} sin datos (p. ej. {', '.join(faltan[:15])})")


if __name__ == "__main__":
    main(sys.argv[1])

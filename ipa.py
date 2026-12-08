"""Pronunciación en IPA (inglés de EE. UU.) a partir de CMUdict. Ver herramientas/generar_ipa.py."""
import json
import os

import rutas

_IPA = None


def _datos():
    global _IPA
    if _IPA is None:
        ruta = os.path.join(rutas.RECURSOS, "ipa.json")
        try:
            with open(ruta, encoding="utf-8") as f:
                _IPA = json.load(f)
        except (OSError, ValueError):
            _IPA = {}
    return _IPA


def de(palabra):
    """'/həˈloʊ/' o '' si no está en el diccionario."""
    w = (palabra or "").strip().lower()
    v = _datos().get(w) if w and not w.startswith("_") else None
    return f"/{v}/" if v else ""

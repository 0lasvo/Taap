"""Paletas de color de Taap. Todas siguen el mismo estilo neo-brutalista: lienzo monocromático, bordes y sombras
duras, y acentos SOLO en componentes con texto negro encima. Cada paleta define los colores con rol:

  primario → CTA principal e ítem activo de navegación   aviso  → pendiente / en revisión / secundario destacado
  exito    → completado / activo                         error  → acciones destructivas y errores
  extra1, extra2 → colores de apoyo para las gráficas
"""
from db import conn

PALETAS = {
    "gumroad": {"nombre": "Gumroad", "primario": "#FF90E8", "aviso": "#FFDE43", "exito": "#23A094", "error": "#FF5C5C",
                "extra1": "#90A8ED", "extra2": "#F1A066"},
    "lima": {"nombre": "Lima eléctrica", "primario": "#C6F432", "aviso": "#FFB443", "exito": "#2EC4A6", "error": "#FF6B6B",
             "extra1": "#A78BFA", "extra2": "#7DD3FC"},
    "oceano": {"nombre": "Océano", "primario": "#7DD3FC", "aviso": "#FDE047", "exito": "#34D399", "error": "#FB7185",
               "extra1": "#C4B5FD", "extra2": "#FDBA74"},
    "lavanda": {"nombre": "Lavanda", "primario": "#B8A4FF", "aviso": "#FFD166", "exito": "#06D6A0", "error": "#EF476F",
                "extra1": "#8ECAE6", "extra2": "#FFAFCC"},
    "mandarina": {"nombre": "Mandarina", "primario": "#FF9F43", "aviso": "#FEE440", "exito": "#2EC4B6", "error": "#FF595E",
                  "extra1": "#9B5DE5", "extra2": "#00BBF9"},
    "menta": {"nombre": "Menta", "primario": "#7CF5C4", "aviso": "#FFE66D", "exito": "#3BB273", "error": "#FF6F59",
              "extra1": "#F7A1C4", "extra2": "#8AB6F9"},
    "pastel": {"nombre": "Pastel sobrio", "primario": "#E2D4F0", "aviso": "#FCE7A2", "exito": "#9ED9B8", "error": "#F4A6A6",
               "extra1": "#B9D4F1", "extra2": "#F6C9A8"},
}
DEFECTO = "gumroad"


def _rgb(h):
    h = h.lstrip("#")
    return ", ".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))


def actual():
    with conn() as c:
        r = c.execute("SELECT valor FROM config WHERE clave = 'apariencia_paleta'").fetchone()
    return r["valor"] if r and r["valor"] in PALETAS else DEFECTO


def guardar(paleta):
    if paleta not in PALETAS:
        return False
    with conn() as c:
        c.execute("INSERT OR REPLACE INTO config VALUES ('apariencia_paleta', ?)", (paleta,))
    return True


def colores(paleta=None):
    return PALETAS.get(paleta or actual(), PALETAS[DEFECTO])


def css_vars(paleta=None):
    """Variables CSS de la paleta (se inyectan en <head>, después de style.css)."""
    p = colores(paleta)
    return (f"--pink: {p['primario']}; --yellow: {p['aviso']}; --teal: {p['exito']}; --coral: {p['error']}; "
            f"--extra1: {p['extra1']}; --extra2: {p['extra2']}; --accent-rgb: {_rgb(p['primario'])}; "
            f"--bs-primary-rgb: {_rgb(p['primario'])}; --bs-success-rgb: {_rgb(p['exito'])}; "
            f"--bs-warning-rgb: {_rgb(p['aviso'])}; --bs-danger-rgb: {_rgb(p['error'])};")

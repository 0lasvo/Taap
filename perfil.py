"""Perfil de quien usa Taap: nombre, edad y avatar (guardados en la tabla config)."""
import base64
import re

from db import conn

# Avatares prediseñados (estilo neo-brutalista): ícono negro sobre un color de acento, en un cuadro con borde.
# Colores con rol de la paleta activa (ver apariencia.py): los avatares cambian junto con la paleta.
ROSA, AMARILLO, CIAN, CORAL, AZUL, NARANJA, BLANCO = ("var(--pink)", "var(--yellow)", "var(--teal)", "var(--coral)",
                                                    "var(--extra1)", "var(--extra2)", "#FFFFFF")
AVATARES = [
    ("rayo", "bi-lightning-charge-fill", ROSA), ("estrella", "bi-star-fill", AMARILLO), ("cohete", "bi-rocket-takeoff-fill", CIAN),
    ("corazon", "bi-heart-fill", CORAL), ("libro", "bi-book-fill", AZUL), ("cafe", "bi-cup-hot-fill", NARANJA),
    ("musica", "bi-music-note-beamed", ROSA), ("mundo", "bi-globe-americas", CIAN), ("fuego", "bi-fire", AMARILLO),
    ("luna", "bi-moon-stars-fill", AZUL), ("sol", "bi-brightness-high-fill", NARANJA), ("gema", "bi-gem", CORAL),
    ("audifonos", "bi-headphones", BLANCO), ("planta", "bi-flower1", CIAN), ("control", "bi-controller", ROSA),
    ("chat", "bi-chat-quote-fill", AMARILLO),
]
# Avatares de la versión anterior (emojis) → equivalente nuevo
ANTIGUOS = dict(zip(["fox", "owl", "cat", "panda", "koala", "frog", "octo", "whale", "lion", "bee", "rocket", "star",
                     "book", "coffee", "plant", "tea"], [a[0] for a in AVATARES]))
POR_ID = {a[0]: a for a in AVATARES}
MAX_FOTO = 90_000  # bytes del data URL (la app reduce la foto a 160×160 antes de enviarla)
_FOTO = re.compile(r"^data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$")


def get():
    with conn() as c:
        raw = {r["clave"]: r["valor"] for r in c.execute("SELECT clave, valor FROM config WHERE clave LIKE 'perfil_%'")}
    nombre = (raw.get("perfil_nombre") or "").strip()
    edad = raw.get("perfil_edad")
    avatar = raw.get("perfil_avatar") or AVATARES[0][0]
    avatar = ANTIGUOS.get(avatar, avatar)
    return {"nombre": nombre, "edad": int(edad) if edad and edad.isdigit() else None, "avatar": avatar,
            "iniciales": "".join(p[0] for p in nombre.split()[:2]).upper() or "?", "completo": bool(nombre)}


def avatar_info(avatar):
    """Datos para dibujar el avatar: foto, ícono preset o iniciales."""
    if avatar and avatar.startswith("data:image/"):
        return {"tipo": "foto", "src": avatar}
    if avatar == "iniciales":
        return {"tipo": "iniciales", "color": AMARILLO}
    a = POR_ID.get(ANTIGUOS.get(avatar, avatar)) or AVATARES[0]
    return {"tipo": "icono", "icono": a[1], "color": a[2]}


def foto_valida(data_url):
    if not data_url or len(data_url) > MAX_FOTO or not _FOTO.match(data_url):
        return False
    try:
        base64.b64decode(data_url.split(",", 1)[1], validate=True)
        return True
    except ValueError:
        return False


def guardar(nombre=None, edad=None, avatar=None):
    vals = {}
    if nombre is not None:
        vals["perfil_nombre"] = nombre.strip()[:40]
    if edad is not None:
        vals["perfil_edad"] = str(edad) if isinstance(edad, int) and 5 <= edad <= 120 else ""
    if avatar is not None and (avatar in POR_ID or avatar == "iniciales" or foto_valida(avatar)):  # noqa: E501
        vals["perfil_avatar"] = avatar
    with conn() as c:
        c.executemany("INSERT OR REPLACE INTO config VALUES (?, ?)", list(vals.items()))

"""Genera static/icon.png y static/app.ico (cuadro índigo con un temporizador) sin librerías externas."""
import math
import os
import struct
import zlib

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def pixel(x, y, n):
    """Color RGBA del píxel (x, y) en un ícono de n×n, con antialias por supermuestreo."""
    acc = [0, 0, 0, 0]
    k = 3
    for sx in range(k):
        for sy in range(k):
            px, py = (x + (sx + .5) / k) / n, (y + (sy + .5) / k) / n
            c = muestra(px, py)
            for i in range(4):
                acc[i] += c[i]
    return tuple(round(v / (k * k)) for v in acc)


def _redondeado(u, v, x0, y0, x1, y1, r):
    """¿(u, v) cae dentro del rectángulo redondeado?"""
    if not (x0 <= u <= x1 and y0 <= v <= y1):
        return False
    dx = max(x0 + r - u, 0, u - (x1 - r))
    dy = max(y0 + r - v, 0, v - (y1 - r))
    return dx * dx + dy * dy <= r * r


def _segmento(u, v, ax, ay, bx, by):
    px, py = bx - ax, by - ay
    t = max(0.0, min(1.0, ((u - ax) * px + (v - ay) * py) / (px * px + py * py)))
    return math.hypot(u - (ax + t * px), v - (ay + t * py))


def muestra(u, v):
    """Logo neo-brutalista: tarjeta rosa con borde negro, sombra dura y una taza de café."""
    negro, rosa, blanco = (0, 0, 0, 255), (255, 144, 232, 255), (255, 255, 255, 255)
    X0, Y0, X1, Y1, R, B, SH = .03, .03, .88, .88, .09, .055, .09
    if not _redondeado(u, v, X0, Y0, X1, Y1, R):
        return negro if _redondeado(u, v, X0 + SH, Y0 + SH, X1 + SH, Y1 + SH, R) else (0, 0, 0, 0)
    if not _redondeado(u, v, X0 + B, Y0 + B, X1 - B, Y1 - B, max(.01, R - B)):
        return negro  # borde de la tarjeta
    T = .045  # grosor del trazo
    # Plato
    if _redondeado(u, v, .17, .715, .71, .765, .025):
        return negro
    # Asa (anillo a la derecha de la taza)
    d = math.hypot(u - .605, v - .525)
    if u > .58 and .075 - T / 2 <= d <= .075 + T / 2 + .012:
        return negro
    # Cuerpo de la taza: borde negro, interior blanco y una franja de café arriba
    if _redondeado(u, v, .22, .36, .61, .70, .07) and v >= .36:
        if not _redondeado(u, v, .22 + T, .36 + T, .61 - T, .70 - T, .035):
            return negro
        if v < .36 + T + .055:
            return (110, 64, 32, 255)  # café
        return blanco
    # Vapor: tres líneas onduladas sobre la taza
    for x0 in (.31, .415, .52):
        if .14 <= v <= .315:
            xc = x0 + .022 * math.sin((v - .14) / .175 * 2 * math.pi)
            if abs(u - xc) <= .018:
                return negro
    return rosa


def png(n):
    filas = b"".join(b"\x00" + b"".join(struct.pack("4B", *pixel(x, y, n)) for x in range(n)) for y in range(n))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(filas, 9)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    tam = [256, 64, 48, 32, 16]
    imgs = [png(n) for n in tam]
    with open(os.path.join(RAIZ, "static", "icon.png"), "wb") as f:
        f.write(imgs[1])
    cab = struct.pack("<HHH", 0, 1, len(tam))
    off = 6 + 16 * len(tam)
    dirs = b""
    for n, im in zip(tam, imgs):
        dirs += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(im), off)
        off += len(im)
    with open(os.path.join(RAIZ, "static", "app.ico"), "wb") as f:
        f.write(cab + dirs + b"".join(imgs))
    print("Ícono generado: static/app.ico y static/icon.png")

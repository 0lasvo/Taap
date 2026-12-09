"""Sincronización de tu progreso entre computadoras mediante tu cuenta de Google.

- Inicio de sesión: OAuth 2.0 de Google para apps de escritorio (con PKCE). Google redirige de vuelta a
  Taap (http://127.0.0.1:PUERTO/cuenta/google/listo). Solo se pide permiso para la carpeta oculta de la
  app en tu Google Drive (drive.appdata) y para ver tu correo: Taap no puede ver tus otros archivos.
- Almacenamiento: un archivo comprimido (taap_sync.json.gz) en esa carpeta oculta de tu Drive.
- Combinación de 3 vías por registro: se compara tu copia local, la de Drive y la «base» (cómo quedó todo
  en la última sincronización de esta computadora). Si solo cambió un lado, gana ese lado; si cambiaron
  los dos, hay reglas por tabla (en el progreso gana el repaso más reciente; en el registro diario se
  suman los minutos que agregó cada computadora). Lo borrado se borra en ambos lados.
- La sesión (refresh token) se guarda cifrada con DPAPI de Windows: solo tu usuario de Windows la lee.
- Sin dependencias externas: solo la biblioteca estándar de Python.
"""
import base64
import ctypes
import datetime as dt
import gzip
import hashlib
import json
import os
import secrets
import socket
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import db
import rutas
from db import conn

INSTANCE = os.path.join(rutas.DATOS, "instance")
SESION = os.path.join(INSTANCE, "google_sesion.bin")
BASE = os.path.join(db.DATA_DIR, "sync_base.json.gz")
CLIENTE = "google_client.json"
ARCHIVO_REMOTO = "taap_sync.json.gz"
SCOPES = "openid email https://www.googleapis.com/auth/drive.appdata"
TIMEOUT = 20
FORMATO = 1

# ------------------------------------------------------------------ qué se sincroniza
# tabla -> (columnas clave, consulta de exportación)
UID = ("tests", "respuestas", "sesiones_vocab", "retos", "lecturas_hechas", "escritos", "gramatica_hecha", "escuchas_hechas")
CONFIG_LOCAL = {"ejemplos_version", "formas_version", "vocab_base_version", "pomodoro_estado", "ia_clave"}
TABLAS = {
    "config": (("clave",), "SELECT clave, valor FROM config"),
    "palabras_propias": (("id",), "SELECT id, palabra, alternativas, tipo, nivel, traduccion, traduccion_usuario, "
                                  "revisada, orden, frase_usuario FROM palabras WHERE propia = 1"),
    "palabras_usuario": (("id",), "SELECT id, traduccion_usuario, frase_usuario FROM palabras "
                                  "WHERE propia = 0 AND (traduccion_usuario IS NOT NULL OR frase_usuario IS NOT NULL)"),
    "ejemplos_ocultos": (("palabra_id", "en"), "SELECT palabra_id, en FROM ejemplos WHERE oculto = 1"),
    "registro": (("fecha",), "SELECT * FROM registro"),
    "progreso": (("palabra_id",), "SELECT * FROM progreso"),
    "logros": (("nivel", "logro"), "SELECT nivel, logro, hecho_en FROM logros"),
    "pomodoros": (("id",), "SELECT * FROM pomodoros"),
    **{t: (("uid",), f"SELECT * FROM {t}") for t in UID},
}
ORDEN = list(TABLAS)  # las palabras propias van antes que el progreso (clave foránea)
NUMERICAS_REGISTRO = list(db.SKILL_KEYS) + ["palabras_nuevas"]


class SyncError(Exception):
    pass


def migrar():
    """Columna uid (identificador global) en las tablas con id numérico, para que dos computadoras no choquen."""
    with conn() as c:
        for t in UID:
            cols = [r["name"] for r in c.execute(f"PRAGMA table_info({t})")]
            if "uid" not in cols:
                c.execute(f"ALTER TABLE {t} ADD COLUMN uid TEXT")
            c.execute(f"UPDATE {t} SET uid = lower(hex(randomblob(8))) WHERE uid IS NULL")
            c.execute(f"CREATE UNIQUE INDEX IF NOT EXISTS ux_{t}_uid ON {t}(uid)")
            c.execute(f"""CREATE TRIGGER IF NOT EXISTS tg_{t}_uid AFTER INSERT ON {t} WHEN NEW.uid IS NULL
                          BEGIN UPDATE {t} SET uid = lower(hex(randomblob(8))) WHERE rowid = NEW.rowid; END""")


# ------------------------------------------------------------------ exportar / combinar / aplicar
def _clave(row, cols):
    return json.dumps([row[c] for c in cols], ensure_ascii=False)


def exportar(c):
    out = {}
    for t, (claves, sql) in TABLAS.items():
        filas = {}
        for r in c.execute(sql):
            d = dict(r)
            d.pop("id", None) if t in UID else None
            if t == "config" and (d["clave"] in CONFIG_LOCAL or d["clave"].startswith("sync_")):
                continue
            filas[_clave(d, claves)] = d
        out[t] = filas
    return out


def _resolver(t, l, r, b, primera=False):
    """Ambos lados cambiaron el mismo registro desde la última sincronización.
    `primera`: es la primera sincronización de esta computadora y Drive ya tiene datos: en ajustes y
    perfil gana Drive (una instalación nueva no debe pisar tu perfil con sus valores por defecto)."""
    if l is None:
        return r
    if r is None:
        return l
    if t == "progreso":  # gana el repaso más reciente; a igualdad, el que lleva más repasos
        return max((l, r), key=lambda x: (x.get("ultima") or "", x.get("repeticiones") or 0, x.get("fallos") or 0))
    if t == "registro":  # cada computadora sumó minutos al mismo día: se suman las diferencias
        b = b or {}
        m = dict(l)
        for k in NUMERICAS_REGISTRO:
            lv, rv, bv = l.get(k) or 0, r.get(k) or 0, b.get(k) or 0
            v = lv + rv - bv
            m[k] = max(0, min(1440, v)) if k != "palabras_nuevas" else max(0, v)
        if l.get("notas") == b.get("notas"):
            m["notas"] = r.get("notas", "")
        m["actualizado"] = max(l.get("actualizado") or "", r.get("actualizado") or "")
        return m
    if t == "logros":  # un logro marcado en cualquier lado queda marcado
        return l if l.get("hecho_en") else r
    return r if primera else l


def combinar(local, remoto, base, primera=False):
    """Combinación de 3 vías. Devuelve (combinado, subidos, recibidos)."""
    comb, subidos, recibidos = {}, 0, 0
    for t in ORDEN:
        L, R, B = local.get(t, {}), remoto.get(t, {}), base.get(t, {})
        M = {}
        for k in set(L) | set(R):
            lv, rv, bv = L.get(k), R.get(k), B.get(k)
            if lv == rv:
                m = lv
            elif lv == bv:
                m = rv
            elif rv == bv:
                m = lv
            else:
                m = _resolver(t, lv, rv, bv, primera)
            if m is not None:
                M[k] = m
            subidos += m != rv
            recibidos += m != lv
        comb[t] = M
    return comb, subidos, recibidos


def _upsert(c, tabla, claves, fila):
    cols = list(fila)
    donde = " AND ".join(f"{k} IS ?" for k in claves)
    sets = ", ".join(f"{k} = ?" for k in cols)
    cur = c.execute(f"UPDATE {tabla} SET {sets} WHERE {donde}", [fila[k] for k in cols] + [fila[k] for k in claves])
    if cur.rowcount == 0:
        c.execute(f"INSERT INTO {tabla} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                  [fila[k] for k in cols])


def aplicar(c, local, comb):
    """Lleva a la base local los cambios de `comb` respecto de `local`. Devuelve lo que no se pudo aplicar."""
    import formas as F
    omitidos = []
    for t in ORDEN:
        claves = TABLAS[t][0]
        L, M = local.get(t, {}), comb.get(t, {})
        for k, fila in M.items():
            if L.get(k) == fila:
                continue
            if t == "config":
                c.execute("INSERT OR REPLACE INTO config VALUES (?, ?)", (fila["clave"], fila["valor"]))
            elif t == "palabras_propias":
                _upsert(c, "palabras", ("id",), {**fila, "propia": 1, "formas": F.to_json(fila["palabra"], fila["tipo"]) or ""})
            elif t == "palabras_usuario":
                c.execute("UPDATE palabras SET traduccion_usuario = ?, frase_usuario = ? WHERE id = ?",
                          (fila["traduccion_usuario"], fila["frase_usuario"], fila["id"]))
            elif t == "ejemplos_ocultos":
                c.execute("UPDATE ejemplos SET oculto = 1 WHERE palabra_id = ? AND en = ?", (fila["palabra_id"], fila["en"]))
            elif t in ("progreso", "respuestas") and not c.execute(
                    "SELECT 1 FROM palabras WHERE id = ?", (fila["palabra_id"],)).fetchone():
                omitidos.append((t, k))  # palabra que no existe en esta versión del mazo
                continue
            else:
                _upsert(c, t, claves, fila)
        for k, fila in L.items():
            if k in M:
                continue
            if t == "palabras_usuario":
                c.execute("UPDATE palabras SET traduccion_usuario = NULL, frase_usuario = NULL WHERE id = ?", (fila["id"],))
            elif t == "ejemplos_ocultos":
                c.execute("UPDATE ejemplos SET oculto = 0 WHERE palabra_id = ? AND en = ?", (fila["palabra_id"], fila["en"]))
            elif t == "palabras_propias":
                c.execute("DELETE FROM palabras WHERE id = ? AND propia = 1", (fila["id"],))
            elif t == "config":
                c.execute("DELETE FROM config WHERE clave = ?", (fila["clave"],))
            else:
                donde = " AND ".join(f"{x} IS ?" for x in claves)
                c.execute(f"DELETE FROM {t} WHERE {donde}", [fila[x] for x in claves])
    return omitidos


def _leer_gz(ruta):
    try:
        with gzip.open(ruta, "rt", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _guardar_base(datos):
    tmp = BASE + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False)
    os.replace(tmp, BASE)


def _respaldo_previo():
    """Copia de la base antes de sincronizar (se guardan las últimas 5)."""
    os.makedirs(db.BACKUP_DIR, exist_ok=True)
    dst = os.path.join(db.BACKUP_DIR, f"antes_sync_{dt.datetime.now():%Y-%m-%d_%H%M%S}.db")
    src, out = sqlite3.connect(db.DB_PATH), sqlite3.connect(dst)
    try:
        src.backup(out)
    finally:
        out.close(); src.close()
    viejos = sorted(f for f in os.listdir(db.BACKUP_DIR) if f.startswith("antes_sync_"))
    for f in viejos[:-5]:
        os.remove(os.path.join(db.BACKUP_DIR, f))


# ------------------------------------------------------------------ sesión cifrada (DPAPI)
class _BLOB(ctypes.Structure):
    _fields_ = [("cbData", ctypes.c_uint32), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _dpapi(datos, cifrar):
    if os.name != "nt":
        return datos
    crypt = ctypes.windll.crypt32
    buf = ctypes.create_string_buffer(datos, len(datos))  # debe vivir mientras dure la llamada
    ent = _BLOB(len(datos), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    sal = _BLOB()
    fn = crypt.CryptProtectData if cifrar else crypt.CryptUnprotectData
    ok = fn(ctypes.byref(ent), "Taap" if cifrar else None, None, None, None, 0x1, ctypes.byref(sal))  # UI_FORBIDDEN
    if not ok:
        raise SyncError("No se pudo leer la sesión guardada. Vuelve a iniciar sesión con Google.")
    try:
        return ctypes.string_at(sal.pbData, sal.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(sal.pbData)


def sesion():
    if not os.path.exists(SESION):
        return None
    try:
        return json.loads(_dpapi(open(SESION, "rb").read(), False).decode("utf-8"))
    except (SyncError, ValueError, OSError):
        return None


def _guardar_sesion(datos):
    os.makedirs(INSTANCE, exist_ok=True)
    with open(SESION, "wb") as f:
        f.write(_dpapi(json.dumps(datos).encode("utf-8"), True))


def cerrar_sesion():
    for ruta in (SESION, BASE):
        if os.path.exists(ruta):
            os.remove(ruta)
    with conn() as c:
        c.execute("DELETE FROM config WHERE clave IN ('sync_ultima', 'sync_resultado', 'sync_error')")


# ------------------------------------------------------------------ OAuth de Google
def cliente():
    """Credenciales OAuth de la app (tipo «app de escritorio»). Google no las considera secretas en este tipo."""
    for carpeta in (INSTANCE, rutas.RECURSOS):
        ruta = os.path.join(carpeta, CLIENTE)
        if os.path.exists(ruta):
            try:
                d = json.load(open(ruta, encoding="utf-8"))
                d = d.get("installed") or d.get("web") or d
                if d.get("client_id") and d.get("client_secret"):
                    return d
            except (OSError, ValueError):
                pass
    return None


_pendientes = {}  # state -> (code_verifier, redirect_uri, momento)


def url_login(redirect_uri):
    cfg = cliente()
    if not cfg:
        raise SyncError("Falta configurar las credenciales de Google (google_client.json).")
    verifier = secrets.token_urlsafe(64)
    state = secrets.token_urlsafe(24)
    ahora = time.time()
    for k in [k for k, v in _pendientes.items() if ahora - v[2] > 900]:
        _pendientes.pop(k, None)
    _pendientes[state] = (verifier, redirect_uri, ahora)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    q = {"client_id": cfg["client_id"], "redirect_uri": redirect_uri, "response_type": "code", "scope": SCOPES,
         "code_challenge": challenge, "code_challenge_method": "S256", "state": state,
         "access_type": "offline", "prompt": "consent select_account"}
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(q)


def _post(url, datos):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(datos).encode(), method="POST",
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            err = json.load(e)
        except ValueError:
            err = {}
        if err.get("error") == "invalid_grant":
            raise SyncError("Tu sesión de Google caducó o se revocó. Vuelve a iniciar sesión.") from None
        raise SyncError(f"Google rechazó la solicitud ({e.code}: {err.get('error_description') or err.get('error') or ''}).") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise SyncError("No hay conexión con Google. Revisa tu internet e inténtalo de nuevo.") from None


def completar_login(state, code):
    pend = _pendientes.pop(state or "", None)
    if not pend:
        raise SyncError("El inicio de sesión expiró o no se inició desde Taap. Inténtalo de nuevo.")
    verifier, redirect_uri, _ = pend
    cfg = cliente()
    tok = _post("https://oauth2.googleapis.com/token", {
        "client_id": cfg["client_id"], "client_secret": cfg["client_secret"], "code": code,
        "code_verifier": verifier, "grant_type": "authorization_code", "redirect_uri": redirect_uri})
    if not tok.get("refresh_token"):
        raise SyncError("Google no entregó un permiso permanente. Vuelve a intentarlo.")
    email = ""
    try:
        carga = tok["id_token"].split(".")[1]
        email = json.loads(base64.urlsafe_b64decode(carga + "=" * (-len(carga) % 4))).get("email", "")
    except (KeyError, IndexError, ValueError):
        pass
    anterior = sesion()
    if anterior and anterior.get("email") and anterior["email"] != email and os.path.exists(BASE):
        os.remove(BASE)  # otra cuenta: la base de la última sincronización ya no aplica
    _guardar_sesion({"refresh_token": tok["refresh_token"], "email": email})
    return email


def _access_token(s):
    cfg = cliente()
    if not cfg:
        raise SyncError("Falta configurar las credenciales de Google (google_client.json).")
    tok = _post("https://oauth2.googleapis.com/token", {
        "client_id": cfg["client_id"], "client_secret": cfg["client_secret"],
        "refresh_token": s["refresh_token"], "grant_type": "refresh_token"})
    return tok["access_token"]


# ------------------------------------------------------------------ Google Drive (carpeta oculta de la app)
class Drive:
    API = "https://www.googleapis.com"

    def __init__(self, token):
        self.token = token

    def _req(self, metodo, url, datos=None, tipo=None):
        h = {"Authorization": f"Bearer {self.token}"}
        if tipo:
            h["Content-Type"] = tipo
        req = urllib.request.Request(url, data=datos, method=metodo, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT * 3) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise SyncError("Google Drive no dio permiso. Cierra sesión y vuelve a iniciarla.") from None
            raise SyncError(f"Error de Google Drive ({e.code}). Inténtalo más tarde.") from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise SyncError("No hay conexión con Google Drive. Revisa tu internet.") from None

    def _buscar(self):
        q = urllib.parse.urlencode({"spaces": "appDataFolder", "q": f"name = '{ARCHIVO_REMOTO}'",
                                    "fields": "files(id, modifiedTime)", "orderBy": "modifiedTime desc"})
        fs = json.loads(self._req("GET", f"{self.API}/drive/v3/files?{q}")).get("files", [])
        return fs[0]["id"] if fs else None

    def leer(self):
        fid = self._buscar()
        if not fid:
            return None
        return json.loads(gzip.decompress(self._req("GET", f"{self.API}/drive/v3/files/{fid}?alt=media")).decode("utf-8"))

    def escribir(self, datos):
        cuerpo = gzip.compress(json.dumps(datos, ensure_ascii=False).encode("utf-8"))
        fid = self._buscar()
        if fid:
            self._req("PATCH", f"{self.API}/upload/drive/v3/files/{fid}?uploadType=media", cuerpo, "application/gzip")
            return
        limite = "taap" + secrets.token_hex(8)
        meta = json.dumps({"name": ARCHIVO_REMOTO, "parents": ["appDataFolder"]}).encode()
        multi = (f"--{limite}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode() + meta +
                 f"\r\n--{limite}\r\nContent-Type: application/gzip\r\n\r\n".encode() + cuerpo + f"\r\n--{limite}--".encode())
        self._req("POST", f"{self.API}/upload/drive/v3/files?uploadType=multipart", multi,
                  f"multipart/related; boundary={limite}")


# ------------------------------------------------------------------ sincronizar
_candado = threading.Lock()


def _cfg(clave, defecto=""):
    with conn() as c:
        r = c.execute("SELECT valor FROM config WHERE clave = ?", (clave,)).fetchone()
    return r["valor"] if r else defecto


def _set_cfg(**vals):
    with conn() as c:
        c.executemany("INSERT OR REPLACE INTO config VALUES (?, ?)", [(f"sync_{k}", str(v)) for k, v in vals.items()])


def estado():
    s = sesion()
    return {"configurado": cliente() is not None, "conectado": bool(s), "email": (s or {}).get("email", ""),
            "auto": _cfg("sync_auto", "1") == "1", "ultima": _cfg("sync_ultima"), "resultado": _cfg("sync_resultado"),
            "error": _cfg("sync_error"), "ocupado": _candado.locked()}


def set_auto(activo):
    _set_cfg(auto="1" if activo else "0")


def sincronizar(motivo="manual", almacen=None):
    """Sincroniza ahora. Devuelve {"subidos", "recibidos", "ultima"}; lanza SyncError si algo falla."""
    if not _candado.acquire(timeout=1):
        raise SyncError("Ya hay una sincronización en curso.")
    try:
        if almacen is None:
            s = sesion()
            if not s:
                raise SyncError("Inicia sesión con Google para sincronizar.")
            almacen = Drive(_access_token(s))
        remoto_doc = almacen.leer() or {}
        if remoto_doc and remoto_doc.get("formato", FORMATO) > FORMATO:
            raise SyncError("Los datos en Drive son de una versión más nueva de Taap. Actualiza Taap en esta computadora.")
        remoto = remoto_doc.get("tablas", {})
        base_doc = _leer_gz(BASE)
        base = (base_doc or {}).get("tablas", {})
        _respaldo_previo()
        omitidos = []
        with conn() as c:
            local = exportar(c)
            comb, subidos, recibidos = combinar(local, remoto, base, primera=base_doc is None and bool(remoto))
            if recibidos:
                omitidos = aplicar(c, local, comb)
        if subidos or not remoto_doc:
            almacen.escribir({"formato": FORMATO, "tablas": comb, "dispositivo": socket.gethostname(),
                              "momento": dt.datetime.now().isoformat(timespec="seconds")})
        base_nueva = {t: dict(v) for t, v in comb.items()}
        for t, k in omitidos:  # lo que no existe aquí no cuenta como «borrado» en la próxima sincronización
            base_nueva[t].pop(k, None)
        _guardar_base({"tablas": base_nueva})
        ahora = dt.datetime.now().isoformat(timespec="seconds")
        _set_cfg(ultima=ahora, error="", resultado=json.dumps(
            {"subidos": subidos, "recibidos": recibidos, "motivo": motivo}, ensure_ascii=False))
        return {"subidos": subidos, "recibidos": recibidos, "ultima": ahora}
    except SyncError as e:
        _set_cfg(error=str(e))
        raise
    finally:
        _candado.release()


def automatica(motivo):
    """Sincronización al abrir o cerrar Taap (si está activada y hay sesión). Nunca lanza excepciones."""
    try:
        if estado()["auto"] and sesion() and cliente():
            return sincronizar(motivo)
    except Exception as e:  # noqa: BLE001 — una falla de red no debe impedir abrir o cerrar la app
        print("Sincronización automática fallida:", e)
    return None

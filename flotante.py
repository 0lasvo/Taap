"""Ventana flotante nativa del Pomodoro (tkinter): sin barra de título ni botones de Windows.

Estilo neo-brutalista: tarjeta con borde de 2 px y sombra dura de 3 px (la zona fuera de la tarjeta es
transparente gracias a -transparentcolor). Siempre encima, no aparece en la barra de tareas.

Uso del mouse:
- clic  = iniciar / pausar          - arrastrar = mover
- rueda = cambiar tamaño (mínimo → compacto → detalle)
- clic derecho = menú (guardar, saltar, tamaño, tema, siempre visible, abrir Taap, cerrar)
Todo esto también se controla desde la sección Pomodoro de la app.

Solo el hilo de tkinter toca la ventana: el servidor web le manda órdenes con enviar() (cola thread-safe).
"""
import ctypes
import queue
import threading
import time
import tkinter as tk
import tkinter.font as tkfont

import apariencia
import pomodoro as pomo

TRANSPARENTE = "#FF00FE"   # color clave: nunca se usa en el dibujo
TAMANOS = {"minimo": (118, 46), "compacto": (244, 82), "detalle": (244, 226)}
ORDEN = ["minimo", "compacto", "detalle"]
SOMBRA = 3
TEMAS = {
    "claro": {"surface": "#FFFFFF", "ink": "#000000", "muted": "#4A4A4A", "track": "#EAEAEA", "shadow": "#000000"},
    "oscuro": {"surface": "#141414", "ink": "#FFFFFF", "muted": "#A3A3A3", "track": "#2A2A2A", "shadow": "#FFFFFF"},
}
ROSA, CIAN = "#FF90E8", "#23A094"


def _area_trabajo():
    """Rectángulo del escritorio sin la barra de tareas (en píxeles reales)."""
    try:
        r = (ctypes.c_long * 4)()
        ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0)  # SPI_GETWORKAREA
        return r[0], r[1], r[2], r[3]
    except (AttributeError, OSError):
        return None


class Flotante:
    def __init__(self, root, abrir_app=None, resumen_hoy=None):
        self.root = root
        self.abrir_app = abrir_app
        self.resumen_hoy = resumen_hoy or pomo.resumen_hoy
        self.q = queue.Queue()
        self.win = None
        self.cv = None
        self._abierta = False
        self._hecho = threading.Event()
        self.k = max(1.0, root.winfo_fpixels("1i") / 96.0)  # escala por DPI
        self.sh = self._px(SOMBRA)
        self.hover = False
        self.arrastre = None
        self.aviso_visto = None
        self.hoy = None
        self.hoy_t = 0
        self.zonas = {}
        self.paleta, self.paleta_t = None, 0
        fam = set(tkfont.families(root))
        self.f_icono = "Segoe Fluent Icons" if "Segoe Fluent Icons" in fam else "Segoe MDL2 Assets"

    # ---------- API para otros hilos ----------
    def enviar(self, accion, valor=None):
        self._hecho.clear()
        self.q.put((accion, valor))

    def esperar(self, seg):
        self._hecho.wait(seg)

    def abierta(self):
        return self._abierta

    # ---------- Bucle (lo llama el hilo de tkinter cada 250 ms) ----------
    def procesar(self):
        try:
            while True:
                acc, val = self.q.get_nowait()
                self._ejecutar(acc, val)
        except queue.Empty:
            pass
        self._hecho.set()
        if self.win:
            self.pintar()

    def _ejecutar(self, acc, val):
        if acc == "abrir":
            self.abrir()
        elif acc == "cerrar":
            self.cerrar()
        elif acc == "alternar":
            self.cerrar() if self.win else self.abrir()
        elif acc == "tamano" and val in TAMANOS:
            pomo.set_flotante(tamano=val)
            self._aplicar_geometria()
        elif acc == "esquina":
            self._a_esquina(str(val or "inf-der"))
        elif acc == "encima":
            pomo.set_flotante(encima=bool(val))
            if self.win:
                self.win.attributes("-topmost", bool(val))
        elif acc == "tema" and val in TEMAS:
            pomo.set_flotante(tema=val)

    # ---------- Ventana ----------
    def abrir(self):
        if self.win:
            self.win.deiconify()
            self.win.lift()
            return
        w = tk.Toplevel(self.root)
        w.overrideredirect(True)          # sin barra de título ni botones
        w.configure(bg=TRANSPARENTE)
        try:
            w.attributes("-transparentcolor", TRANSPARENTE)
        except tk.TclError:
            pass
        w.attributes("-topmost", pomo.flotante().get("encima", True))
        cv = tk.Canvas(w, bg=TRANSPARENTE, highlightthickness=0, bd=0, cursor="hand2")
        cv.pack(fill="both", expand=True)
        cv.bind("<ButtonPress-1>", self._press)
        cv.bind("<B1-Motion>", self._mover)
        cv.bind("<ButtonRelease-1>", self._soltar)
        cv.bind("<Button-3>", self._menu)
        cv.bind("<MouseWheel>", self._rueda)
        cv.bind("<Enter>", lambda e: self._hover(True))
        cv.bind("<Leave>", lambda e: self._hover(False))
        self.win, self.cv = w, cv
        self._abierta = True
        self._aplicar_geometria()
        self.pintar()

    def cerrar(self):
        if self.win:
            self.win.destroy()
        self.win = self.cv = None
        self._abierta = False

    def _px(self, v):
        return int(round(v * self.k))

    def _tam(self):
        w, h = TAMANOS.get(pomo.flotante().get("tamano"), TAMANOS["compacto"])
        return self._px(w) + self.sh, self._px(h) + self.sh

    def _aplicar_geometria(self):
        if not self.win:
            return
        w, h = self._tam()
        f = pomo.flotante()
        x, y = f.get("x"), f.get("y")
        if x is None or y is None:
            a = _area_trabajo() or (0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight() - 48)
            x, y = a[2] - w - self._px(18), a[3] - h - self._px(18)
        self.win.geometry(f"{w}x{h}+{int(x)}+{int(y)}")

    def _a_esquina(self, esquina):
        w, h = self._tam()
        a = _area_trabajo() or (0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight() - 48)
        m = self._px(18)
        x = a[0] + m if "izq" in esquina else a[2] - w - m
        y = a[1] + m if "sup" in esquina else a[3] - h - m
        pomo.set_flotante(x=x, y=y)
        self._aplicar_geometria()

    # ---------- Dibujo ----------
    def _hover(self, v):
        self.hover = v
        self.pintar()

    def pintar(self):
        cv = self.cv
        if not cv:
            return
        s = pomo.get()
        f = s["flotante"]
        t = TEMAS.get(f.get("tema"), TEMAS["claro"])
        if s.get("aviso") and s["aviso"].get("n") != self.aviso_visto:
            if self.aviso_visto is not None and s["cfg"].get("sonido", True):
                try:
                    import winsound
                    winsound.MessageBeep(0x40)
                except (ImportError, RuntimeError):
                    pass
            self.aviso_visto = s["aviso"]["n"]
        if time.time() - self.hoy_t > 5:
            try:
                self.hoy = self.resumen_hoy()
            except Exception:  # noqa: BLE001
                self.hoy = None
            self.hoy_t = time.time()

        W, H = self._tam()
        cw, ch = W - self.sh, H - self.sh
        p = self._px
        tam = f.get("tamano", "compacto")
        rest = pomo.restante(s)
        mm = f"{int((rest + 999) // 1000) // 60:02d}:{int((rest + 999) // 1000) % 60:02d}"
        if time.time() - self.paleta_t > 3:  # la paleta elegida en Ajustes
            try:
                self.paleta = apariencia.colores()
            except Exception:  # noqa: BLE001
                self.paleta = None
            self.paleta_t = time.time()
        pal = self.paleta or {"primario": ROSA, "exito": CIAN}
        color = pal["primario"] if s["fase"] == "trabajo" else pal["exito"]
        tinta_t = t["muted"] if s["estado"] == "idle" or (s["estado"] == "pause" and int(time.time() * 1.25) % 2) else t["ink"]

        cv.delete("all")
        self.zonas = {}
        cv.create_rectangle(self.sh, self.sh, W, H, fill=t["shadow"], outline="")          # sombra dura
        cv.create_rectangle(0, 0, cw, ch, fill=t["surface"], outline=t["ink"], width=p(2))  # tarjeta
        prog = 1 - (rest / s["duracion"] if s["duracion"] else 0)

        if tam == "minimo":  # solo el tiempo
            cv.create_text(cw / 2, ch / 2, text=mm, fill=tinta_t, font=("Segoe UI Black", -p(24)))
            return

        b = p(2)
        # Fila superior: marca de color + habilidad + total de hoy
        cv.create_rectangle(p(12), p(12), p(21), p(21), fill=color, outline=t["ink"], width=1)
        etiqueta = pomo.SKILL_NOMBRES.get(s["habilidad"], "") if s["fase"] == "trabajo" else pomo.FASES[s["fase"]]
        extra = f" · {self.hoy['total']}/{self.hoy['meta']} min" if self.hoy else ""
        cv.create_text(p(28), p(16.5), text=(etiqueta + extra).upper(), anchor="w", fill=t["muted"],
                       font=("Segoe UI Semibold", -p(10)))
        # Tiempo
        cv.create_text(p(11), p(46), text=mm, anchor="w", fill=tinta_t, font=("Segoe UI Black", -p(30)))
        # Barra de progreso
        y0 = p(70)
        cv.create_rectangle(p(12), y0, cw - p(12), y0 + p(5), fill=t["track"], outline="")
        if prog > 0:
            cv.create_rectangle(p(12), y0, p(12) + (cw - p(24)) * prog, y0 + p(5), fill=color, outline="")
        # Controles: solo al pasar el mouse
        if self.hover:
            iconos = [("toggle", "" if s["estado"] == "run" else ""), ("guardar", ""), ("skip", "")]
            x = cw - p(12)
            for nombre, glifo in reversed(iconos):
                x0 = x - p(24)
                activo = not (nombre == "guardar" and not (s["fase"] == "trabajo" and s["estado"] != "idle"))
                cv.create_rectangle(x0, p(32), x, p(58), fill=t["surface"], outline=t["ink"] if activo else t["track"], width=p(1.5))
                cv.create_text((x0 + x) / 2, p(45), text=glifo, fill=t["ink"] if activo else t["track"], font=(self.f_icono, -p(11)))
                if activo:
                    self.zonas[nombre] = (x0, p(32), x, p(58))
                x = x0 - p(5)

        if tam == "detalle" and self.hoy:
            y = p(92)
            cv.create_line(b, y - p(8), cw - b, y - p(8), fill=t["track"])
            cv.create_text(p(12), y, text="HOY", anchor="w", fill=t["muted"], font=("Segoe UI Semibold", -p(9)))
            activos = [x for x in self.hoy["skills"] if x["min"] > 0] or self.hoy["skills"][:4]
            mx = max([x["min"] for x in activos] + [1])
            for i, x in enumerate(activos[:7]):
                yy = y + p(18) + i * p(17)
                cv.create_text(p(12), yy, text=x["name"], anchor="w", fill=t["ink"], font=("Segoe UI", -p(10)))
                cv.create_rectangle(p(86), yy - p(3), cw - p(46), yy + p(3), fill=t["track"], outline="")
                if x["min"]:
                    cv.create_rectangle(p(86), yy - p(3), p(86) + (cw - p(132)) * x["min"] / mx, yy + p(3), fill=color, outline="")
                cv.create_text(cw - p(12), yy, text=str(x["min"]), anchor="e", fill=t["ink"], font=("Segoe UI Semibold", -p(10)))

    # ---------- Mouse ----------
    def _press(self, e):
        self.arrastre = (e.x_root, e.y_root, self.win.winfo_x(), self.win.winfo_y(), False)

    def _mover(self, e):
        if not self.arrastre:
            return
        x0, y0, wx, wy, movido = self.arrastre
        dx, dy = e.x_root - x0, e.y_root - y0
        if movido or abs(dx) + abs(dy) > 4:
            self.arrastre = (x0, y0, wx, wy, True)
            self.win.geometry(f"+{wx + dx}+{wy + dy}")

    def _soltar(self, e):
        if not self.arrastre:
            return
        movido = self.arrastre[4]
        self.arrastre = None
        if movido:
            pomo.set_flotante(x=self.win.winfo_x(), y=self.win.winfo_y())
            return
        for nombre, (x0, y0, x1, y1) in self.zonas.items():
            if x0 <= e.x <= x1 and y0 <= e.y <= y1:
                pomo.accion(nombre)
                self.pintar()
                return
        pomo.accion("toggle")
        self.pintar()

    def _rueda(self, e):
        i = ORDEN.index(pomo.flotante().get("tamano", "compacto"))
        i = min(len(ORDEN) - 1, i + 1) if e.delta > 0 else max(0, i - 1)
        pomo.set_flotante(tamano=ORDEN[i])
        self._aplicar_geometria()
        self.pintar()

    def _menu(self, e):
        s = pomo.get()
        f = s["flotante"]
        m = tk.Menu(self.win, tearoff=0)
        m.add_command(label="Pausar" if s["estado"] == "run" else "Iniciar", command=lambda: pomo.accion("toggle"))
        m.add_command(label="Terminar y guardar minutos", command=lambda: pomo.accion("guardar"),
                      state="normal" if s["fase"] == "trabajo" and s["estado"] != "idle" else "disabled")
        m.add_command(label="Saltar al siguiente bloque", command=lambda: pomo.accion("skip"))
        hab = tk.Menu(m, tearoff=0)
        v_hab = tk.StringVar(value=s["habilidad"])
        for k, n in pomo.SKILL_NOMBRES.items():
            hab.add_radiobutton(label=n, variable=v_hab, value=k, command=lambda k=k: pomo.accion("skill", habilidad=k))
        m.add_cascade(label="Habilidad", menu=hab)
        m.add_separator()
        tm = tk.Menu(m, tearoff=0)
        v_tam = tk.StringVar(value=f.get("tamano"))
        for k, n in (("minimo", "Mínimo (solo el tiempo)"), ("compacto", "Compacto"), ("detalle", "Con detalle de hoy")):
            tm.add_radiobutton(label=n, variable=v_tam, value=k, command=lambda k=k: self._ejecutar("tamano", k))
        m.add_cascade(label="Tamaño", menu=tm)
        es = tk.Menu(m, tearoff=0)
        for k, n in (("sup-izq", "Arriba a la izquierda"), ("sup-der", "Arriba a la derecha"),
                     ("inf-izq", "Abajo a la izquierda"), ("inf-der", "Abajo a la derecha")):
            es.add_command(label=n, command=lambda k=k: self._ejecutar("esquina", k))
        m.add_cascade(label="Mover a", menu=es)
        v_tema = tk.StringVar(value=f.get("tema"))
        te = tk.Menu(m, tearoff=0)
        te.add_radiobutton(label="Claro", variable=v_tema, value="claro", command=lambda: self._ejecutar("tema", "claro"))
        te.add_radiobutton(label="Oscuro", variable=v_tema, value="oscuro", command=lambda: self._ejecutar("tema", "oscuro"))
        m.add_cascade(label="Tema", menu=te)
        v_enc = tk.BooleanVar(value=f.get("encima", True))
        m.add_checkbutton(label="Siempre visible", variable=v_enc, command=lambda: self._ejecutar("encima", v_enc.get()))
        m.add_separator()
        if self.abrir_app:
            m.add_command(label="Abrir Taap", command=self.abrir_app)
        m.add_command(label="Cerrar ventana flotante", command=self.cerrar)
        try:
            m.tk_popup(e.x_root, e.y_root)
        finally:
            m.grab_release()

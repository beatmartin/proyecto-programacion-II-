"""Utilidades para que la interfaz se adapte al tamaño de la ventana."""
import tkinter as tk
from tkinter import ttk

COLOR_FONDO = "#f4f6f8"


def columnas_que_caben(ancho, ancho_minimo, opciones):
    """Mayor cantidad de columnas (entre ``opciones``) que cabe en ``ancho`` píxeles."""
    validas = list(filter(lambda n: n * ancho_minimo <= ancho, opciones))
    return max(validas) if validas else min(opciones)


class PaginaDesplazable(ttk.Frame):
    """Página con barras de desplazamiento. Los widgets se agregan en ``self.contenido``."""

    def __init__(self, parent, ancho_minimo=440, padding=12):
        super().__init__(parent)
        self.ancho_minimo = ancho_minimo
        self._pendiente = None
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self.lienzo = tk.Canvas(
            self, background=COLOR_FONDO, highlightthickness=0, width=1, height=1,
            xscrollincrement=20, yscrollincrement=20,
        )
        barra_vertical = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.lienzo.yview)
        self.barra_horizontal = ttk.Scrollbar(self, orient=tk.HORIZONTAL, command=self.lienzo.xview)
        self.lienzo.configure(yscrollcommand=barra_vertical.set, xscrollcommand=self.barra_horizontal.set)

        self.lienzo.grid(row=0, column=0, sticky="nsew")
        barra_vertical.grid(row=0, column=1, sticky="ns")
        self.barra_horizontal.grid(row=1, column=0, sticky="ew")
        self.barra_horizontal.grid_remove()

        self.contenido = ttk.Frame(self.lienzo, padding=padding)
        self._ventana = self.lienzo.create_window((0, 0), window=self.contenido, anchor="nw")
        self.lienzo.bind("<Configure>", lambda _e: self.actualizar())

    def actualizar(self):
        """Recalcula el área desplazable cuando termina de reacomodarse el contenido."""
        if self._pendiente is not None:
            self.after_cancel(self._pendiente)
        self._pendiente = self.after(30, self._ajustar)

    def _ajustar(self):
        self._pendiente = None
        ancho_visible = self.lienzo.winfo_width()
        ancho = max(ancho_visible, self.ancho_minimo)
        # El contenido ocupa todo el alto visible; si necesita más, se puede bajar.
        alto = max(self.lienzo.winfo_height(), self.contenido.winfo_reqheight())
        self.lienzo.itemconfigure(self._ventana, width=ancho, height=alto)
        self.lienzo.configure(scrollregion=(0, 0, ancho, alto))
        if ancho_visible < self.ancho_minimo:
            self.barra_horizontal.grid()
        else:
            self.barra_horizontal.grid_remove()
            self.lienzo.xview_moveto(0)


def hacer_adaptable(contenedor, widgets, ancho_minimo, opciones, al_cambiar, separacion=10):
    """Reparte ``widgets`` en más o menos columnas según el ancho de ``contenedor``."""
    estado = {"columnas": 0}

    def repartir(columnas):
        estado["columnas"] = columnas
        filas = (len(widgets) + columnas - 1) // columnas
        for indice, widget in enumerate(widgets):
            fila, columna = divmod(indice, columnas)
            widget.grid(
                row=fila, column=columna, sticky="nsew",
                padx=(0 if columna == 0 else separacion, 0),
                pady=(0 if fila == 0 else separacion, 0),
            )
        for columna in range(len(widgets)):
            usada = columna < columnas
            contenedor.columnconfigure(columna, weight=1 if usada else 0, uniform="adaptable" if usada else "")
        for fila in range(len(widgets)):
            contenedor.rowconfigure(fila, weight=1 if fila < filas else 0)

    def al_redimensionar(evento):
        columnas = columnas_que_caben(evento.width, ancho_minimo, opciones)
        if columnas != estado["columnas"]:
            repartir(columnas)
            al_cambiar()

    repartir(min(opciones))
    contenedor.bind("<Configure>", al_redimensionar)


def ajustar_texto(etiqueta, al_cambiar):
    """Hace que un texto largo salte de línea en vez de cortarse."""

    def al_redimensionar(evento):
        etiqueta.configure(wraplength=max(evento.width - 4, 100))
        al_cambiar()

    etiqueta.configure(wraplength=320)
    etiqueta.bind("<Configure>", al_redimensionar)


def crear_tabla(contenedor, columnas, filas_visibles=8):
    """Tabla con barras vertical y horizontal.

    ``columnas`` es {id: (título, ancho, alineación)}. Devuelve (marco, tabla);
    el marco es lo que se debe ubicar con pack o grid.
    """
    marco = ttk.Frame(contenedor)
    marco.rowconfigure(0, weight=1)
    marco.columnconfigure(0, weight=1)

    tabla = ttk.Treeview(marco, columns=tuple(columnas), show="headings", height=filas_visibles)
    for columna, (titulo, ancho, alineacion) in columnas.items():
        tabla.heading(columna, text=titulo)
        tabla.column(columna, width=ancho, minwidth=ancho, anchor=alineacion, stretch=True)

    barra_vertical = ttk.Scrollbar(marco, orient=tk.VERTICAL, command=tabla.yview)
    barra_horizontal = ttk.Scrollbar(marco, orient=tk.HORIZONTAL, command=tabla.xview)
    tabla.configure(yscrollcommand=barra_vertical.set, xscrollcommand=barra_horizontal.set)

    tabla.grid(row=0, column=0, sticky="nsew")
    barra_vertical.grid(row=0, column=1, sticky="ns")
    barra_horizontal.grid(row=1, column=0, sticky="ew")
    return marco, tabla


def activar_rueda_del_raton(ventana):
    """La rueda baja la página; con Shift la mueve hacia los lados."""

    def desplazar(evento):
        widget = evento.widget
        if not isinstance(widget, tk.Misc) or isinstance(widget, ttk.Combobox):
            return
        # Una tabla con más filas de las visibles se desplaza sola.
        if isinstance(widget, ttk.Treeview) and tuple(widget.yview()) != (0.0, 1.0):
            return
        while widget is not None and not isinstance(widget, PaginaDesplazable):
            widget = widget.master
        if widget is None:
            return
        sube = evento.num == 4 or (evento.num != 5 and evento.delta > 0)
        pasos = -2 if sube else 2
        if evento.state & 0x1:
            widget.lienzo.xview_scroll(pasos, "units")
        else:
            widget.lienzo.yview_scroll(pasos, "units")

    # Linux usa Button-4 y Button-5; Windows y macOS usan MouseWheel.
    for secuencia in ("<Button-4>", "<Button-5>", "<MouseWheel>"):
        ventana.bind_all(secuencia, desplazar)

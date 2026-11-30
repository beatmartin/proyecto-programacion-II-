import tkinter as tk
from tkinter import ttk

from processing.filtros import filtrar_historial_estadias, filtrar_pagos_por_periodo
from processing.reportes import formatear_filas_estadias, formatear_filas_pagos
from ui.entradas import parsear_rango_fechas
from ui.mensajes import mostrar_error
from ui.responsivo import PaginaDesplazable, crear_tabla, hacer_adaptable


class TabHistorial(PaginaDesplazable):
    """Historial de estadías y pagos con búsqueda por patente, modalidad y fechas."""

    def __init__(self, parent, estacionamiento_service):
        super().__init__(parent)
        self.estacionamiento_service = estacionamiento_service
        self._construir_widgets()

    def _construir_widgets(self):
        self._construir_filtros()
        self._construir_tablas()

    def _construir_filtros(self):
        # --- Barra de Búsqueda y Filtros ---
        frame_filtros = ttk.LabelFrame(self.contenido, text="Filtros de Búsqueda", padding=10)
        frame_filtros.pack(fill=tk.X, pady=(0, 10))
        barra = ttk.Frame(frame_filtros)
        barra.pack(fill=tk.X)

        grupos = [ttk.Frame(barra) for _ in range(5)]

        ttk.Label(grupos[0], text="Patente:").pack(anchor=tk.W)
        self.ent_patente = ttk.Entry(grupos[0], width=12)
        self.ent_patente.pack(fill=tk.X)

        ttk.Label(grupos[1], text="Modalidad:").pack(anchor=tk.W)
        self.cmb_modalidad = ttk.Combobox(
            grupos[1],
            values=["Todas", "Por minuto", "Diaria", "Mensual"],
            state="readonly",
            width=12,
        )
        self.cmb_modalidad.current(0)
        self.cmb_modalidad.pack(fill=tk.X)

        ttk.Label(grupos[2], text="Desde (YYYY-MM-DD):").pack(anchor=tk.W)
        self.ent_desde = ttk.Entry(grupos[2], width=12)
        self.ent_desde.pack(fill=tk.X)

        ttk.Label(grupos[3], text="Hasta (YYYY-MM-DD):").pack(anchor=tk.W)
        self.ent_hasta = ttk.Entry(grupos[3], width=12)
        self.ent_hasta.pack(fill=tk.X)

        ttk.Button(
            grupos[4],
            text="Filtrar",
            width=8,
            style="Accent.TButton",
            command=self.aplicar_filtros,
        ).pack(side=tk.LEFT, anchor=tk.S, padx=(0, 6))

        ttk.Button(
            grupos[4],
            text="Limpiar",
            width=8,
            command=self._limpiar_filtros,
        ).pack(side=tk.LEFT, anchor=tk.S)

        hacer_adaptable(barra, grupos, ancho_minimo=200, opciones=(1, 2, 3, 5), al_cambiar=self.actualizar)

    def _construir_tablas(self):
        # --- Sub-pestañas para Estadías y Pagos ---
        sub_notebook = ttk.Notebook(self.contenido)
        sub_notebook.pack(fill=tk.BOTH, expand=True)

        frame_estadias = ttk.Frame(sub_notebook, padding=8)
        frame_pagos = ttk.Frame(sub_notebook, padding=8)

        sub_notebook.add(frame_estadias, text="  Historial de Estadías  ")
        sub_notebook.add(frame_pagos, text="  Historial de Pagos  ")

        marco_estadias, self.tree_estadias = crear_tabla(
            frame_estadias,
            {
                "id": ("ID", 50, tk.CENTER),
                "patente": ("Patente", 95, tk.CENTER),
                "ingreso": ("Ingreso", 150, tk.CENTER),
                "salida": ("Salida", 150, tk.CENTER),
                "modalidad": ("Modalidad", 110, tk.CENTER),
                "estado": ("Estado", 100, tk.CENTER),
                "monto": ("Cobro Estadía", 125, tk.CENTER),
            },
            filas_visibles=10,
        )
        marco_estadias.pack(fill=tk.BOTH, expand=True)

        marco_pagos, self.tree_pagos = crear_tabla(
            frame_pagos,
            {
                "id": ("ID", 50, tk.CENTER),
                "fecha_pago": ("Fecha Registro Pago", 170, tk.CENTER),
                "patente": ("Patente", 100, tk.CENTER),
                "origen": ("Concepto", 140, tk.CENTER),
                "modalidad": ("Modalidad", 115, tk.CENTER),
                "monto": ("Monto Pagado", 125, tk.CENTER),
            },
            filas_visibles=10,
        )
        marco_pagos.pack(fill=tk.BOTH, expand=True)

    def _limpiar_filtros(self):
        self.ent_patente.delete(0, tk.END)
        self.cmb_modalidad.current(0)
        self.ent_desde.delete(0, tk.END)
        self.ent_hasta.delete(0, tk.END)
        self.aplicar_filtros()

    def aplicar_filtros(self):
        self.tree_estadias.delete(*self.tree_estadias.get_children())
        self.tree_pagos.delete(*self.tree_pagos.get_children())

        try:
            fecha_inicio, fecha_fin = parsear_rango_fechas(self.ent_desde.get(), self.ent_hasta.get())
            estadias = self.estacionamiento_service.listar_historial_estadias()
            pagos = self.estacionamiento_service.listar_pagos()
        except Exception as exc:
            mostrar_error("Error al consultar historial", exc)
            return

        criterios = {
            "patente": self.ent_patente.get(),
            "modalidad": self.cmb_modalidad.get(),
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
        }
        for fila in formatear_filas_estadias(filtrar_historial_estadias(estadias, **criterios)):
            self.tree_estadias.insert("", tk.END, values=fila)
        for fila in formatear_filas_pagos(filtrar_pagos_por_periodo(pagos, **criterios)):
            self.tree_pagos.insert("", tk.END, values=fila)
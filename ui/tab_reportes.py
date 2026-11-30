import tkinter as tk
from tkinter import ttk

from processing.reportes import (
    calcular_resumen_recaudacion,
    formatear_clp,
    generar_filas_desglose_recaudacion,
)
from ui.entradas import parsear_rango_fechas
from ui.mensajes import mostrar_error
from ui.responsivo import PaginaDesplazable, crear_tabla, hacer_adaptable


class TabReportes(PaginaDesplazable):
    """Recaudación total y por modalidad, filtrada por la fecha de registro del pago."""

    def __init__(self, parent, estacionamiento_service):
        super().__init__(parent)
        self.estacionamiento_service = estacionamiento_service
        self._construir_widgets()

    def _construir_widgets(self):
        self._construir_periodo()
        self._construir_tarjetas()
        self._construir_desglose()

    def _construir_periodo(self):
        # --- Filtro por Período ---
        frame_periodo = ttk.LabelFrame(
            self.contenido, text="Período de Recaudación (Fecha de Registro de Pago)", padding=10
        )
        frame_periodo.pack(fill=tk.X, pady=(0, 12))
        barra = ttk.Frame(frame_periodo)
        barra.pack(fill=tk.X)

        grupos = [ttk.Frame(barra) for _ in range(3)]

        ttk.Label(grupos[0], text="Desde (YYYY-MM-DD):").pack(anchor=tk.W)
        self.ent_desde = ttk.Entry(grupos[0], width=12)
        self.ent_desde.pack(fill=tk.X)

        ttk.Label(grupos[1], text="Hasta (YYYY-MM-DD):").pack(anchor=tk.W)
        self.ent_hasta = ttk.Entry(grupos[1], width=12)
        self.ent_hasta.pack(fill=tk.X)

        ttk.Button(
            grupos[2],
            text="Calcular Recaudación",
            style="Accent.TButton",
            command=self.generar_reporte,
        ).pack(side=tk.LEFT, anchor=tk.S, padx=(0, 6))

        ttk.Button(
            grupos[2],
            text="Todo el Historial",
            command=self._limpiar_periodo,
        ).pack(side=tk.LEFT, anchor=tk.S)

        hacer_adaptable(barra, grupos, ancho_minimo=310, opciones=(1, 2, 3), al_cambiar=self.actualizar)

    def _construir_tarjetas(self):
        # --- Tarjetas de Resumen ---
        cards_frame = ttk.Frame(self.contenido)
        cards_frame.pack(fill=tk.X, pady=(0, 12))

        self.var_total = tk.StringVar(value="$0")
        self.var_minuto = tk.StringVar(value="$0")
        self.var_diaria = tk.StringVar(value="$0")
        self.var_mensual = tk.StringVar(value="$0")

        tarjetas = [
            ("TOTAL RECAUDADO", self.var_total),
            ("MODALIDAD POR MINUTO", self.var_minuto),
            ("MODALIDAD DIARIA", self.var_diaria),
            ("SUSCRIPCIONES MENSUALES", self.var_mensual),
        ]
        cards = []
        for titulo, variable in tarjetas:
            card = tk.Frame(cards_frame, bg="#ffffff", bd=1, relief=tk.SOLID, padx=14, pady=12)
            ttk.Label(card, text=titulo, style="CardTitle.TLabel").pack(anchor=tk.W)
            ttk.Label(card, textvariable=variable, style="CardValue.TLabel").pack(anchor=tk.W, pady=(6, 0))
            cards.append(card)

        hacer_adaptable(cards_frame, cards, ancho_minimo=215, opciones=(1, 2, 4), al_cambiar=self.actualizar)

    def _construir_desglose(self):
        # --- Tabla de Distribución por Modalidad ---
        frame_desglose = ttk.LabelFrame(self.contenido, text="Distribución de Ingresos por Modalidad", padding=10)
        frame_desglose.pack(fill=tk.BOTH, expand=True)

        marco, self.tree_reporte = crear_tabla(
            frame_desglose,
            {
                "modalidad": ("Modalidad de Pago", 160, tk.W),
                "cantidad": ("Cantidad de Pagos", 150, tk.CENTER),
                "recaudado": ("Monto Recaudado (CLP)", 190, tk.E),
                "porcentaje": ("Participación (%)", 150, tk.CENTER),
            },
            filas_visibles=4,
        )
        marco.pack(fill=tk.BOTH, expand=True)

    def _limpiar_periodo(self):
        self.ent_desde.delete(0, tk.END)
        self.ent_hasta.delete(0, tk.END)
        self.generar_reporte()

    def generar_reporte(self):
        self.tree_reporte.delete(*self.tree_reporte.get_children())

        try:
            fecha_inicio, fecha_fin = parsear_rango_fechas(self.ent_desde.get(), self.ent_hasta.get())
            pagos = self.estacionamiento_service.listar_pagos()
        except Exception as exc:
            mostrar_error("Error al generar reporte", exc)
            return

        resumen = calcular_resumen_recaudacion(pagos, fecha_inicio=fecha_inicio, fecha_fin=fecha_fin)
        self.var_total.set(formatear_clp(resumen["total"]))
        self.var_minuto.set(formatear_clp(resumen["minuto"]))
        self.var_diaria.set(formatear_clp(resumen["diaria"]))
        self.var_mensual.set(formatear_clp(resumen["mensual"]))

        for fila in generar_filas_desglose_recaudacion(resumen):
            self.tree_reporte.insert("", tk.END, values=fila)
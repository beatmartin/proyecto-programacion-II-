from datetime import datetime
import tkinter as tk
from tkinter import ttk
from ui.tab_operaciones import TabOperaciones
from ui.tab_vehiculos import TabVehiculos
from ui.tab_historial import TabHistorial
from ui.tab_reportes import TabReportes
from ui.responsivo import activar_rueda_del_raton

# Bajo este ancho de ventana las pestañas usan nombres cortos.
ANCHO_PESTANAS_CORTAS = 820
TITULOS_LARGOS = (
    "Operaciones (Ingreso / Salida)",
    "Vehículos y Suscripciones",
    "Historial y Consultas",
    "Reportes de Recaudación",
)
TITULOS_CORTOS = ("Operaciones", "Vehículos", "Historial", "Reportes")


class EstacionamientoApp(tk.Tk):
    """Ventana principal: organiza las cuatro pestañas y las refresca tras cada operación."""

    def __init__(self, vehiculo_service, estacionamiento_service, suscripcion_service):
        super().__init__()
        self.vehiculo_service = vehiculo_service
        self.estacionamiento_service = estacionamiento_service
        self.suscripcion_service = suscripcion_service

        self.title("Sistema de Gestión y Cobro de Estacionamiento")
        ancho = min(1100, self.winfo_screenwidth() - 40)
        alto = min(720, self.winfo_screenheight() - 80)
        self.geometry(f"{ancho}x{alto}")
        self.minsize(480, 360)

        self._configurar_estilos()
        self._construir_interfaz()

    def _configurar_estilos(self):
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure("TFrame", background="#f4f6f8")
        style.configure("TLabelframe", background="#f4f6f8", font=("Segoe UI", 10, "bold"))
        style.configure("TLabelframe.Label", background="#f4f6f8", foreground="#1f2937")
        style.configure("TLabel", background="#f4f6f8", foreground="#1f2937", font=("Segoe UI", 10))
        style.configure("Header.TLabel", font=("Segoe UI", 14, "bold"), foreground="#0f172a")
        style.configure("Subheader.TLabel", font=("Segoe UI", 9), foreground="#475569")
        style.configure("CardTitle.TLabel", font=("Segoe UI", 9, "bold"), foreground="#475569", background="#ffffff")
        style.configure("CardValue.TLabel", font=("Segoe UI", 15, "bold"), foreground="#0f172a", background="#ffffff")
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"))
        style.configure("Treeview", rowheight=26, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

    def _construir_interfaz(self):
        header_frame = ttk.Frame(self, padding=(16, 12, 16, 6))
        header_frame.pack(fill=tk.X)

        ttk.Label(
            header_frame,
            text="Gestión y Cobro de Estacionamiento",
            style="Header.TLabel",
        ).pack(anchor=tk.W)
        ttk.Label(
            header_frame,
            text="Control de ingresos, salidas, suscripciones mensuales y recaudación",
            style="Subheader.TLabel",
        ).pack(anchor=tk.W)

        # La barra de estado se ubica antes que las pestañas para que no se oculte.
        self.status_var = tk.StringVar(value="Sistema listo.")
        status_bar = ttk.Label(
            self,
            textvariable=self.status_var,
            relief=tk.SUNKEN,
            anchor=tk.W,
            padding=(10, 4),
            font=("Segoe UI", 9),
        )
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=(6, 8))

        self.tab_operaciones = TabOperaciones(
            self.notebook,
            estacionamiento_service=self.estacionamiento_service,
            on_cambio_estado=self.refrescar_vistas,
        )
        self.tab_vehiculos = TabVehiculos(
            self.notebook,
            vehiculo_service=self.vehiculo_service,
            suscripcion_service=self.suscripcion_service,
            on_cambio_estado=self.refrescar_vistas,
        )
        self.tab_historial = TabHistorial(
            self.notebook,
            estacionamiento_service=self.estacionamiento_service,
        )
        self.tab_reportes = TabReportes(
            self.notebook,
            estacionamiento_service=self.estacionamiento_service,
        )

        pestanas = (self.tab_operaciones, self.tab_vehiculos, self.tab_historial, self.tab_reportes)
        for pestana, titulo in zip(pestanas, TITULOS_LARGOS):
            self.notebook.add(pestana, text=f"  {titulo}  ")

        self._pestanas_cortas = False
        self.bind("<Configure>", self._ajustar_titulos)
        activar_rueda_del_raton(self)

        self.refrescar_vistas()

    def _ajustar_titulos(self, evento):
        """Acorta los nombres de las pestañas cuando la ventana es angosta."""
        if evento.widget is not self:
            return
        cortas = evento.width < ANCHO_PESTANAS_CORTAS
        if cortas == self._pestanas_cortas:
            return
        self._pestanas_cortas = cortas
        for indice, titulo in enumerate(TITULOS_CORTOS if cortas else TITULOS_LARGOS):
            self.notebook.tab(indice, text=f"  {titulo}  ")

    def refrescar_vistas(self):
        """Recarga todas las tablas para que reflejen la última operación."""
        self.tab_operaciones.cargar_vehiculos_activos()
        self.tab_vehiculos.cargar_datos()
        self.tab_historial.aplicar_filtros()
        self.tab_reportes.generar_reporte()
        self.status_var.set(f"Datos actualizados a las {datetime.now():%H:%M:%S}.")
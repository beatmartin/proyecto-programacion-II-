from datetime import datetime
import tkinter as tk
from tkinter import ttk

from processing.filtros import filtrar_suscripciones_vigentes
from processing.reportes import (
    formatear_clp,
    formatear_fecha,
    formatear_filas_suscripciones,
    formatear_filas_vehiculos,
)
from ui.entradas import campo_obligatorio, parsear_fecha_hora, texto_ahora
from ui.mensajes import mostrar_error, mostrar_info


class TabVehiculos(ttk.Frame):
    """Registro y consulta de vehículos, y contratación de suscripciones mensuales."""

    def __init__(self, parent, vehiculo_service, suscripcion_service, on_cambio_estado):
        super().__init__(parent, padding=12)
        self.vehiculo_service = vehiculo_service
        self.suscripcion_service = suscripcion_service
        self.on_cambio_estado = on_cambio_estado
        self._construir_widgets()

    # ------------------------------------------------------------------ widgets

    def _construir_widgets(self):
        top_container = ttk.Frame(self)
        top_container.pack(fill=tk.X, pady=(0, 12))
        top_container.columnconfigure(0, weight=1)
        top_container.columnconfigure(1, weight=1)

        self._construir_formulario_vehiculo(top_container)
        self._construir_formulario_suscripcion(top_container)
        self._construir_tablas()

    def _construir_formulario_vehiculo(self, contenedor):
        frame = ttk.LabelFrame(contenedor, text="Registrar / Consultar Vehículo", padding=12)
        frame.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        frame.columnconfigure(1, weight=1)

        ttk.Label(frame, text="Patente:").grid(row=0, column=0, sticky=tk.W, pady=4)
        self.ent_patente = ttk.Entry(frame)
        self.ent_patente.grid(row=0, column=1, sticky="ew", padx=(8, 4), pady=4)
        ttk.Button(frame, text="Buscar", width=8, command=self._consultar_vehiculo).grid(row=0, column=2, pady=4)

        ttk.Label(frame, text="Responsable:").grid(row=1, column=0, sticky=tk.W, pady=4)
        self.ent_responsable = ttk.Entry(frame)
        self.ent_responsable.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(8, 0), pady=4)

        ttk.Label(frame, text="Contacto (Tel/Email):").grid(row=2, column=0, sticky=tk.W, pady=4)
        self.ent_contacto = ttk.Entry(frame)
        self.ent_contacto.grid(row=2, column=1, columnspan=2, sticky="ew", padx=(8, 0), pady=4)

        ttk.Button(frame, text="Guardar Vehículo", style="Accent.TButton", command=self._registrar_vehiculo).grid(
            row=3, column=0, columnspan=3, sticky="ew", pady=(10, 0)
        )

    def _construir_formulario_suscripcion(self, contenedor):
        frame = ttk.LabelFrame(contenedor, text="Contratar Suscripción Mensual (30 días)", padding=12)
        frame.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        frame.columnconfigure(1, weight=1)

        ttk.Label(frame, text="Patente Vehículo:").grid(row=0, column=0, sticky=tk.W, pady=4)
        self.ent_patente_sus = ttk.Entry(frame)
        self.ent_patente_sus.grid(row=0, column=1, columnspan=2, sticky="ew", padx=(8, 0), pady=4)

        ttk.Label(frame, text="Fecha/Hora Inicio:").grid(row=1, column=0, sticky=tk.W, pady=4)
        self.ent_inicio_sus = ttk.Entry(frame)
        self.ent_inicio_sus.grid(row=1, column=1, sticky="ew", padx=(8, 4), pady=4)
        ttk.Button(frame, text="Ahora", width=7, command=self._fijar_ahora_suscripcion).grid(row=1, column=2, pady=4)

        ttk.Label(
            frame,
            text="* Vigencia: 30 días consecutivos desde inicio (inclusive) hasta término (exclusive).",
            style="Subheader.TLabel",
        ).grid(row=2, column=0, columnspan=3, sticky=tk.W, pady=(4, 10))

        ttk.Button(
            frame,
            text="Contratar Suscripción y Registrar Pago",
            style="Accent.TButton",
            command=self._contratar_suscripcion,
        ).grid(row=3, column=0, columnspan=3, sticky="ew")
        self._fijar_ahora_suscripcion()

    def _construir_tablas(self):
        contenedor = ttk.Frame(self)
        contenedor.pack(fill=tk.BOTH, expand=True)
        contenedor.columnconfigure(0, weight=1)
        contenedor.columnconfigure(1, weight=1)
        contenedor.rowconfigure(0, weight=1)

        self.tree_vehiculos = self._crear_tabla(
            contenedor,
            "Vehículos Registrados",
            {"patente": ("Patente", 100, tk.CENTER), "responsable": ("Responsable", 160, tk.W),
             "contacto": ("Contacto", 150, tk.W)},
            columna=0,
        )
        self.tree_vehiculos.bind("<<TreeviewSelect>>", self._seleccionar_vehiculo)

        self.tree_suscripciones = self._crear_tabla(
            contenedor,
            "Suscripciones Vigentes (Hoy)",
            {"patente": ("Patente", 95, tk.CENTER), "inicio": ("Inicio", 125, tk.CENTER),
             "termino": ("Término", 125, tk.CENTER), "monto": ("Monto", 95, tk.E)},
            columna=1,
        )

    @staticmethod
    def _crear_tabla(contenedor, titulo, columnas, columna):
        frame = ttk.LabelFrame(contenedor, text=titulo, padding=8)
        frame.grid(row=0, column=columna, sticky="nsew", padx=(0, 6) if columna == 0 else (6, 0))
        tree = ttk.Treeview(frame, columns=tuple(columnas), show="headings")
        for col, (texto, ancho, alineacion) in columnas.items():
            tree.heading(col, text=texto)
            tree.column(col, width=ancho, anchor=alineacion)
        tree.pack(fill=tk.BOTH, expand=True)
        return tree

    # ---------------------------------------------------------------- acciones

    def _fijar_ahora_suscripcion(self):
        self.ent_inicio_sus.delete(0, tk.END)
        self.ent_inicio_sus.insert(0, texto_ahora())

    def _seleccionar_vehiculo(self, _event):
        seleccion = self.tree_vehiculos.selection()
        if not seleccion:
            return
        valores = self.tree_vehiculos.item(seleccion[0], "values")
        if valores:
            self.ent_patente_sus.delete(0, tk.END)
            self.ent_patente_sus.insert(0, valores[0])

    def _registrar_vehiculo(self):
        try:
            patente = campo_obligatorio(self.ent_patente.get(), "Patente").upper()
            vehiculo = self.vehiculo_service.registrar_vehiculo(
                patente=patente,
                responsable=campo_obligatorio(self.ent_responsable.get(), "Responsable"),
                contacto=campo_obligatorio(self.ent_contacto.get(), "Contacto"),
            )
        except Exception as exc:
            mostrar_error("Error al registrar vehículo", exc)
            return

        for entry in (self.ent_patente, self.ent_responsable, self.ent_contacto):
            entry.delete(0, tk.END)
        mostrar_info("Vehículo registrado", f"Vehículo {vehiculo.patente} guardado correctamente.")
        self.on_cambio_estado()

    def _consultar_vehiculo(self):
        try:
            patente = campo_obligatorio(self.ent_patente.get(), "Patente")
            vehiculo = self.vehiculo_service.buscar_por_patente(patente)
        except Exception as exc:
            mostrar_error("Error de búsqueda", exc)
            return

        if vehiculo is None:
            mostrar_info("Sin resultados", f"No existe un vehículo registrado con patente {patente.upper()}.")
            return
        self.ent_responsable.delete(0, tk.END)
        self.ent_responsable.insert(0, vehiculo.responsable)
        self.ent_contacto.delete(0, tk.END)
        self.ent_contacto.insert(0, vehiculo.contacto)

    def _contratar_suscripcion(self):
        try:
            patente = campo_obligatorio(self.ent_patente_sus.get(), "Patente Vehículo").upper()
            fecha_inicio = parsear_fecha_hora(self.ent_inicio_sus.get(), "Fecha/Hora Inicio")
            suscripcion = self.suscripcion_service.contratar_suscripcion(patente=patente, fecha_inicio=fecha_inicio)
        except Exception as exc:
            mostrar_error("Error en suscripción", exc)
            return

        self.ent_patente_sus.delete(0, tk.END)
        self._fijar_ahora_suscripcion()
        mostrar_info(
            "Suscripción contratada",
            f"Suscripción mensual registrada para {patente}.\n"
            f"Vigente hasta: {formatear_fecha(suscripcion.fecha_termino)}\n"
            f"Pago registrado: {formatear_clp(suscripcion.monto)}",
        )
        self.on_cambio_estado()

    def cargar_datos(self):
        self.tree_vehiculos.delete(*self.tree_vehiculos.get_children())
        self.tree_suscripciones.delete(*self.tree_suscripciones.get_children())
        try:
            vehiculos = self.vehiculo_service.listar_vehiculos()
            vigentes = filtrar_suscripciones_vigentes(self.suscripcion_service.listar_suscripciones(), datetime.now())
        except Exception as exc:
            mostrar_error("Error al cargar vehículos y suscripciones", exc)
            return

        for fila in formatear_filas_vehiculos(vehiculos):
            self.tree_vehiculos.insert("", tk.END, values=fila)
        for fila in formatear_filas_suscripciones(vigentes):
            self.tree_suscripciones.insert("", tk.END, values=fila)

import tkinter as tk
from tkinter import ttk

from processing.reportes import formatear_clp, formatear_filas_vehiculos_activos
from ui.entradas import campo_obligatorio, parsear_fecha_hora, texto_ahora
from ui.mensajes import mostrar_error, mostrar_info
from ui.responsivo import PaginaDesplazable, ajustar_texto, crear_tabla, hacer_adaptable

MODALIDADES_INGRESO = {"Por minuto": "minuto", "Diaria": "diaria"}


class TabOperaciones(PaginaDesplazable):
    """Registro de ingresos y salidas, y tabla de vehículos dentro del recinto."""

    def __init__(self, parent, estacionamiento_service, on_cambio_estado):
        super().__init__(parent)
        self.estacionamiento_service = estacionamiento_service
        self.on_cambio_estado = on_cambio_estado
        self._construir_widgets()

    # ------------------------------------------------------------------ widgets

    def _construir_widgets(self):
        formularios = ttk.Frame(self.contenido)
        formularios.pack(fill=tk.X, pady=(0, 12))

        hacer_adaptable(
            formularios,
            [self._construir_formulario_ingreso(formularios), self._construir_formulario_salida(formularios)],
            ancho_minimo=420,
            opciones=(1, 2),
            al_cambiar=self.actualizar,
        )
        self._construir_tabla_activos()

    def _construir_formulario_ingreso(self, contenedor):
        frame = ttk.LabelFrame(contenedor, text="Registrar Ingreso de Vehículo", padding=12)
        frame.columnconfigure(1, weight=1)

        ttk.Label(frame, text="Patente:").grid(row=0, column=0, sticky=tk.W, pady=4)
        self.ent_patente_ingreso = ttk.Entry(frame, width=12)
        self.ent_patente_ingreso.grid(row=0, column=1, columnspan=2, sticky="ew", padx=(8, 0), pady=4)

        ttk.Label(frame, text="Modalidad:").grid(row=1, column=0, sticky=tk.W, pady=4)
        self.cmb_modalidad = ttk.Combobox(frame, values=list(MODALIDADES_INGRESO), state="readonly", width=12)
        self.cmb_modalidad.current(0)
        self.cmb_modalidad.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(8, 0), pady=4)

        ttk.Label(frame, text="Fecha/Hora Ingreso:").grid(row=2, column=0, sticky=tk.W, pady=4)
        self.ent_fecha_ingreso = ttk.Entry(frame, width=12)
        self.ent_fecha_ingreso.grid(row=2, column=1, sticky="ew", padx=(8, 4), pady=4)
        ttk.Button(frame, text="Ahora", width=7, command=lambda: self._fijar_ahora(self.ent_fecha_ingreso)).grid(
            row=2, column=2, pady=4
        )

        nota = ttk.Label(
            frame,
            text="* Si posee suscripción mensual vigente, se aplicará automáticamente.",
            style="Subheader.TLabel",
        )
        nota.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(4, 8))
        ajustar_texto(nota, self.actualizar)

        ttk.Button(frame, text="Registrar Ingreso", style="Accent.TButton", command=self._registrar_ingreso).grid(
            row=4, column=0, columnspan=3, sticky="ew"
        )
        self._fijar_ahora(self.ent_fecha_ingreso)
        return frame

    def _construir_formulario_salida(self, contenedor):
        frame = ttk.LabelFrame(contenedor, text="Registrar Salida y Cobro", padding=12)
        frame.columnconfigure(1, weight=1)

        ttk.Label(frame, text="Patente:").grid(row=0, column=0, sticky=tk.W, pady=4)
        self.ent_patente_salida = ttk.Entry(frame, width=12)
        self.ent_patente_salida.grid(row=0, column=1, columnspan=2, sticky="ew", padx=(8, 0), pady=4)

        ttk.Label(frame, text="Fecha/Hora Salida:").grid(row=1, column=0, sticky=tk.W, pady=4)
        self.ent_fecha_salida = ttk.Entry(frame, width=12)
        self.ent_fecha_salida.grid(row=1, column=1, sticky="ew", padx=(8, 4), pady=4)
        ttk.Button(frame, text="Ahora", width=7, command=lambda: self._fijar_ahora(self.ent_fecha_salida)).grid(
            row=1, column=2, pady=4
        )

        self.lbl_resultado_salida = ttk.Label(
            frame,
            text="Seleccione un vehículo de la tabla o ingrese su patente.",
            style="Subheader.TLabel",
        )
        self.lbl_resultado_salida.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(10, 14))
        ajustar_texto(self.lbl_resultado_salida, self.actualizar)

        ttk.Button(
            frame, text="Finalizar Estadía y Cobrar", style="Accent.TButton", command=self._registrar_salida
        ).grid(row=3, column=0, columnspan=3, sticky="ew")
        self._fijar_ahora(self.ent_fecha_salida)
        return frame

    def _construir_tabla_activos(self):
        frame = ttk.LabelFrame(self.contenido, text="Vehículos Actualmente en el Estacionamiento", padding=10)
        frame.pack(fill=tk.BOTH, expand=True)

        marco, self.tree_activos = crear_tabla(
            frame,
            {
                "patente": ("Patente", 120, tk.CENTER),
                "fecha_ingreso": ("Fecha y Hora de Ingreso", 210, tk.CENTER),
                "modalidad": ("Modalidad Asignada", 180, tk.CENTER),
            },
        )
        marco.pack(fill=tk.BOTH, expand=True)
        self.tree_activos.bind("<<TreeviewSelect>>", self._al_seleccionar_fila)

    # ---------------------------------------------------------------- acciones

    @staticmethod
    def _fijar_ahora(entry):
        entry.delete(0, tk.END)
        entry.insert(0, texto_ahora())

    def _al_seleccionar_fila(self, _event):
        seleccion = self.tree_activos.selection()
        if not seleccion:
            return
        valores = self.tree_activos.item(seleccion[0], "values")
        if valores:
            self.ent_patente_salida.delete(0, tk.END)
            self.ent_patente_salida.insert(0, valores[0])
            self._fijar_ahora(self.ent_fecha_salida)

    def _registrar_ingreso(self):
        try:
            patente = campo_obligatorio(self.ent_patente_ingreso.get(), "Patente").upper()
            modalidad = MODALIDADES_INGRESO[self.cmb_modalidad.get()]
            fecha_ingreso = parsear_fecha_hora(self.ent_fecha_ingreso.get(), "Fecha/Hora Ingreso")

            estadia = self.estacionamiento_service.registrar_ingreso(
                patente=patente, modalidad=modalidad, fecha_ingreso=fecha_ingreso
            )
        except Exception as exc:
            mostrar_error("Error al registrar ingreso", exc)
            return

        self.ent_patente_ingreso.delete(0, tk.END)
        self._fijar_ahora(self.ent_fecha_ingreso)
        mostrar_info(
            "Ingreso registrado",
            f"Vehículo {patente} ingresado correctamente.\nModalidad aplicada: {estadia.modalidad.capitalize()}",
        )
        self.on_cambio_estado()

    def _registrar_salida(self):
        try:
            patente = campo_obligatorio(self.ent_patente_salida.get(), "Patente").upper()
            fecha_salida = parsear_fecha_hora(self.ent_fecha_salida.get(), "Fecha/Hora Salida")

            resultado = self.estacionamiento_service.registrar_salida(patente=patente, fecha_salida=fecha_salida)
        except Exception as exc:
            mostrar_error("Error al registrar salida", exc)
            return

        resumen = (
            f"Salida {patente} | Modalidad: {resultado['modalidad'].capitalize()} | "
            f"Duración: {resultado['duracion']} | Total cobrado: {formatear_clp(resultado['monto'])}"
        )
        self.lbl_resultado_salida.config(text=resumen)
        self.actualizar()
        self.ent_patente_salida.delete(0, tk.END)
        mostrar_info("Salida registrada", resumen)
        self.on_cambio_estado()

    def cargar_vehiculos_activos(self):
        self.tree_activos.delete(*self.tree_activos.get_children())
        try:
            activos = self.estacionamiento_service.listar_vehiculos_dentro()
        except Exception as exc:
            mostrar_error("Error de consulta", exc)
            return
        for fila in formatear_filas_vehiculos_activos(activos):
            self.tree_activos.insert("", tk.END, values=fila)

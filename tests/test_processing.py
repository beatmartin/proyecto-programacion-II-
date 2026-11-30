"""Pruebas de las funciones puras de processing/ y de la lectura de formularios (ui/entradas.py).

Los registros se simulan con diccionarios: las funciones puras no necesitan
base de datos ni interfaz.
"""

import copy
import unittest
from datetime import datetime, timedelta

from processing.filtros import (
    filtrar_historial_estadias,
    filtrar_pagos_por_periodo,
    filtrar_suscripciones_vigentes,
)
from processing.reportes import (
    calcular_resumen_recaudacion,
    formatear_clp,
    formatear_filas_pagos,
    generar_filas_desglose_recaudacion,
    sumar_montos,
)
from ui.entradas import campo_obligatorio, parsear_fecha_hora, parsear_rango_fechas

T0 = datetime(2026, 11, 1, 10, 0, 0)

PAGOS = [
    {"id": 1, "monto": 60, "modalidad": "minuto", "fecha_pago": T0, "estadia_id": 1, "patente": "ABCD12"},
    {"id": 2, "monto": 24000, "modalidad": "diaria", "fecha_pago": T0 + timedelta(days=1), "estadia_id": 2,
     "patente": "BBCD12"},
    {"id": 3, "monto": 45000, "modalidad": "mensual", "fecha_pago": T0 + timedelta(days=2), "suscripcion_id": 1,
     "patente": "CBCD12"},
    # Cobro de $0 al cerrar una estadía cubierta por la suscripción anterior.
    {"id": 4, "monto": 0, "modalidad": "mensual", "fecha_pago": T0 + timedelta(days=3), "estadia_id": 3,
     "patente": "CBCD12"},
]


class TestSuscripcionesVigentes(unittest.TestCase):
    SUSCRIPCION = {"fecha_inicio": T0, "fecha_termino": T0 + timedelta(days=30)}

    def test_inicio_inclusive(self):
        self.assertEqual(len(filtrar_suscripciones_vigentes([self.SUSCRIPCION], T0)), 1)

    def test_termino_exclusive(self):
        self.assertEqual(filtrar_suscripciones_vigentes([self.SUSCRIPCION], T0 + timedelta(days=30)), [])

    def test_exige_fecha_de_referencia(self):
        with self.assertRaises(ValueError):
            filtrar_suscripciones_vigentes([self.SUSCRIPCION], "hoy")


class TestFiltros(unittest.TestCase):
    ESTADIAS = [
        {"id": 1, "patente": "ABCD12", "modalidad": "minuto", "fecha_ingreso": T0},
        {"id": 2, "patente": "BBCD12", "modalidad": "diaria", "fecha_ingreso": T0 + timedelta(days=5)},
    ]

    def test_filtra_por_patente_parcial_sin_importar_mayusculas(self):
        resultado = filtrar_historial_estadias(self.ESTADIAS, patente="abcd")
        self.assertEqual([e["id"] for e in resultado], [1])

    def test_busqueda_de_patente_ignora_guiones_y_espacios(self):
        for texto in ("abcd-12", " ABCD 12 "):
            resultado = filtrar_historial_estadias(self.ESTADIAS, patente=texto)
            self.assertEqual([e["id"] for e in resultado], [1])

    def test_por_minuto_y_minuto_son_la_misma_modalidad(self):
        self.assertEqual(len(filtrar_historial_estadias(self.ESTADIAS, modalidad="Por minuto")), 1)
        self.assertEqual(len(filtrar_historial_estadias(self.ESTADIAS, modalidad="Minuto")), 1)

    def test_filtra_pagos_por_fecha_de_registro(self):
        resultado = filtrar_pagos_por_periodo(PAGOS, fecha_inicio=T0 + timedelta(days=1), fecha_fin=T0 + timedelta(days=2))
        self.assertEqual([p["id"] for p in resultado], [2, 3])


class TestRecaudacion(unittest.TestCase):
    def test_suma_con_reduce(self):
        self.assertEqual(sumar_montos(PAGOS), 69060)

    def test_mensual_se_cuenta_una_sola_vez(self):
        resumen = calcular_resumen_recaudacion(PAGOS)
        self.assertEqual(resumen["mensual"], 45000)
        self.assertEqual(resumen["cantidad_mensual"], 1)
        self.assertEqual(resumen["total"], 60 + 24000 + 45000)
        self.assertEqual(resumen["cantidad_total"], 3)

    def test_periodo(self):
        resumen = calcular_resumen_recaudacion(PAGOS, fecha_inicio=T0, fecha_fin=T0 + timedelta(hours=1))
        self.assertEqual((resumen["total"], resumen["minuto"]), (60, 60))

    def test_porcentajes(self):
        filas = generar_filas_desglose_recaudacion(calcular_resumen_recaudacion(PAGOS))
        self.assertEqual(filas[2], ("Mensual", 1, "$45.000", "65.2%"))

    def test_sin_pagos(self):
        filas = generar_filas_desglose_recaudacion(calcular_resumen_recaudacion([]))
        self.assertTrue(all(fila[3] == "0.0%" for fila in filas))

    def test_funciones_puras_no_modifican_sus_argumentos(self):
        original = copy.deepcopy(PAGOS)
        calcular_resumen_recaudacion(PAGOS, fecha_inicio=T0)
        formatear_filas_pagos(PAGOS)
        self.assertEqual(PAGOS, original)

    def test_mismo_resultado_con_los_mismos_argumentos(self):
        self.assertEqual(calcular_resumen_recaudacion(PAGOS), calcular_resumen_recaudacion(PAGOS))


class TestFormato(unittest.TestCase):
    def test_clp(self):
        self.assertEqual(formatear_clp(45000), "$45.000")
        self.assertEqual(formatear_clp(None), "$0")

    def test_concepto_de_pago(self):
        conceptos = {fila[0]: fila[3] for fila in formatear_filas_pagos(PAGOS)}
        self.assertEqual(conceptos, {1: "Estadía", 2: "Estadía", 3: "Suscripción", 4: "Estadía cubierta"})


class TestEntradasDeFormulario(unittest.TestCase):
    def test_fecha_hora_con_y_sin_segundos(self):
        self.assertEqual(parsear_fecha_hora("2026-11-01 10:00"), T0)
        self.assertEqual(parsear_fecha_hora(" 2026-11-01 10:00:00 "), T0)

    def test_fecha_hora_invalida_explica_el_formato(self):
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD HH:MM"):
            parsear_fecha_hora("01/11/2026", "Fecha/Hora Ingreso")

    def test_fecha_hora_vacia(self):
        with self.assertRaisesRegex(ValueError, "Fecha/Hora Salida"):
            parsear_fecha_hora("   ", "Fecha/Hora Salida")

    def test_rango_vacio_no_limita(self):
        self.assertEqual(parsear_rango_fechas("", ""), (None, None))

    def test_rango_incluye_el_dia_completo(self):
        inicio, fin = parsear_rango_fechas("2026-11-01", "2026-11-01")
        self.assertEqual((inicio.hour, fin.hour, fin.minute), (0, 23, 59))

    def test_rango_invertido(self):
        with self.assertRaisesRegex(ValueError, "posterior"):
            parsear_rango_fechas("2026-11-05", "2026-11-01")

    def test_rango_con_fecha_invalida(self):
        with self.assertRaisesRegex(ValueError, "Desde"):
            parsear_rango_fechas("2026-13-01", "")

    def test_campo_obligatorio(self):
        with self.assertRaisesRegex(ValueError, "Responsable"):
            campo_obligatorio("  ", "Responsable")


if __name__ == "__main__":
    unittest.main()

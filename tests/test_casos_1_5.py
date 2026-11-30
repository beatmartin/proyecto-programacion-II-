"""Casos de verificacion 1 al 5 (dominio POO y reglas de cobro).

Cada caso reproduce un ejemplo de seed.py con fechas fijas, usando los servicios
reales sobre una base SQLite temporal, para comprobar el cobro de punta a punta.
"""
import unittest
from datetime import datetime, timedelta

from domain import Diaria, Estadia, Mensual, PorMinuto, Suscripcion
from processing.reportes import calcular_resumen_recaudacion
from tests.test_casos_8_9 import BaseDatosTemporal

T0 = datetime(2026, 11, 1, 10, 0, 0)


class TestCaso1PorMinuto(BaseDatosTemporal):
    """Estadia de 1 min 10 s por minuto: la fraccion se redondea a 2 minutos ($60)."""

    def test_fraccion_de_minuto_se_cobra_completa(self):
        self.vehiculos.registrar_vehiculo("ABCD14", "Jorge Nunez", "+56958276675")
        self.estacionamiento.registrar_ingreso("ABCD14", modalidad="minuto", fecha_ingreso=T0)
        salida = self.estacionamiento.registrar_salida(
            "ABCD14", fecha_salida=T0 + timedelta(minutes=1, seconds=10)
        )
        self.assertEqual(salida["monto"], 60)
        self.assertEqual(salida["modalidad"], "minuto")

        pagos = self.estacionamiento.listar_pagos()
        self.assertEqual([p.monto for p in pagos], [60])

    def test_regla_en_el_dominio(self):
        self.assertEqual(PorMinuto().calcular_monto(T0, T0 + timedelta(minutes=1, seconds=10)), 60)


class TestCaso2Diaria(BaseDatosTemporal):
    """Diaria: 24 h exactas = 1 dia ($12.000); 24 h 1 min = 2 dias ($24.000)."""

    def test_24_horas_exactas_y_24_horas_un_minuto(self):
        self.vehiculos.registrar_vehiculo("BGDA23", "Maite Diaz", "mdiaz@uct.cl")

        self.estacionamiento.registrar_ingreso("BGDA23", modalidad="diaria", fecha_ingreso=T0)
        exacto = self.estacionamiento.registrar_salida("BGDA23", fecha_salida=T0 + timedelta(hours=24))
        self.assertEqual(exacto["monto"], 12000)

        ingreso2 = T0 + timedelta(days=3)
        self.estacionamiento.registrar_ingreso("BGDA23", modalidad="diaria", fecha_ingreso=ingreso2)
        pasado = self.estacionamiento.registrar_salida(
            "BGDA23", fecha_salida=ingreso2 + timedelta(hours=24, minutes=1)
        )
        self.assertEqual(pasado["monto"], 24000)

    def test_regla_en_el_dominio(self):
        self.assertEqual(Diaria().calcular_monto(T0, T0 + timedelta(hours=24)), 12000)
        self.assertEqual(Diaria().calcular_monto(T0, T0 + timedelta(hours=24, minutes=1)), 24000)


class TestCaso3SuscripcionVigente(BaseDatosTemporal):
    """Con suscripcion vigente se asigna Mensual solo y la salida cuesta $0."""

    def test_ingreso_usa_mensual_y_salida_cobra_cero(self):
        self.vehiculos.registrar_vehiculo("CDEF34", "Patricio Morales", "+56912349876")
        self.suscripciones.contratar_suscripcion("CDEF34", fecha_inicio=T0 - timedelta(days=5))

        # Se pide "minuto", pero la suscripcion vigente manda.
        estadia = self.estacionamiento.registrar_ingreso("CDEF34", modalidad="minuto", fecha_ingreso=T0)
        self.assertEqual(estadia.modalidad, "mensual")

        salida = self.estacionamiento.registrar_salida("CDEF34", fecha_salida=T0 + timedelta(hours=6))
        self.assertEqual(salida["monto"], 0)

    def test_los_45000_se_pagan_solo_al_contratar(self):
        self.vehiculos.registrar_vehiculo("CDEF34", "Patricio Morales", "+56912349876")
        self.suscripciones.contratar_suscripcion("CDEF34", fecha_inicio=T0 - timedelta(days=5))
        self.estacionamiento.registrar_ingreso("CDEF34", fecha_ingreso=T0)
        self.estacionamiento.registrar_salida("CDEF34", fecha_salida=T0 + timedelta(hours=6))

        resumen = calcular_resumen_recaudacion(self.estacionamiento.listar_pagos())
        self.assertEqual((resumen["mensual"], resumen["cantidad_mensual"], resumen["total"]), (45000, 1, 45000))


class TestCaso4SuscripcionVenceConVehiculoDentro(BaseDatosTemporal):
    """Si la estadia empezo con la suscripcion vigente y esta vence adentro, sigue en $0."""

    def test_estadia_iniciada_en_vigencia_cobra_cero_aunque_venza(self):
        self.vehiculos.registrar_vehiculo("DWTR45", "Ana Torres", "ana.torres@mail.com")
        self.suscripciones.contratar_suscripcion("DWTR45", fecha_inicio=T0)
        termino = T0 + timedelta(days=30)

        estadia = self.estacionamiento.registrar_ingreso(
            "DWTR45", fecha_ingreso=termino - timedelta(hours=1)
        )
        self.assertEqual(estadia.modalidad, "mensual")

        salida = self.estacionamiento.registrar_salida("DWTR45", fecha_salida=termino + timedelta(hours=1))
        self.assertEqual(salida["monto"], 0)

    def test_vigencia_es_inicio_inclusive_y_termino_exclusive(self):
        s = Suscripcion("DWTR45", T0)
        self.assertTrue(s.cubre_ingreso(T0))
        self.assertFalse(s.cubre_ingreso(T0 + timedelta(days=30)))

    def test_ingreso_despues_del_vencimiento_vuelve_a_cobrar(self):
        self.vehiculos.registrar_vehiculo("DWTR45", "Ana Torres", "ana.torres@mail.com")
        self.suscripciones.contratar_suscripcion("DWTR45", fecha_inicio=T0)
        ingreso = T0 + timedelta(days=30)  # el instante de termino ya no esta cubierto

        estadia = self.estacionamiento.registrar_ingreso("DWTR45", modalidad="minuto", fecha_ingreso=ingreso)
        self.assertEqual(estadia.modalidad, "minuto")
        salida = self.estacionamiento.registrar_salida("DWTR45", fecha_salida=ingreso + timedelta(minutes=10))
        self.assertEqual(salida["monto"], 300)


class TestCaso5EstadiaActiva(BaseDatosTemporal):
    """Una estadia sin salida figura dentro del recinto, sin monto ni pago hasta cerrarla."""

    def test_estadia_activa_no_tiene_monto_ni_pago(self):
        self.vehiculos.registrar_vehiculo("EF1635", "Luis Soto", "56908701761")
        self.estacionamiento.registrar_ingreso("EF1635", modalidad="minuto", fecha_ingreso=T0)

        dentro = self.estacionamiento.listar_vehiculos_dentro()
        self.assertEqual(len(dentro), 1)
        self.assertIsNone(dentro[0].fecha_salida)
        self.assertIsNone(dentro[0].monto_cobrado)
        self.assertEqual(self.estacionamiento.listar_pagos(), [])

    def test_no_se_puede_ingresar_dos_veces_y_luego_se_cobra_al_salir(self):
        self.vehiculos.registrar_vehiculo("EF1635", "Luis Soto", "56908701761")
        self.estacionamiento.registrar_ingreso("EF1635", modalidad="minuto", fecha_ingreso=T0)
        with self.assertRaises(ValueError):
            self.estacionamiento.registrar_ingreso("EF1635", modalidad="minuto", fecha_ingreso=T0)

        salida = self.estacionamiento.registrar_salida("EF1635", fecha_salida=T0 + timedelta(minutes=18))
        self.assertEqual(salida["monto"], 18 * 30)
        self.assertEqual(self.estacionamiento.listar_vehiculos_dentro(), [])

    def test_dominio_estadia_activa(self):
        e = Estadia("EF1635", T0, "minuto")
        self.assertTrue(e.activa)
        self.assertIsNone(e.monto)
        # Consultar el monto parcial no cierra la estadia.
        self.assertEqual(e.calcular_monto(T0 + timedelta(minutes=18)), 540)
        self.assertTrue(e.activa)


if __name__ == "__main__":
    unittest.main()

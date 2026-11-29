import os
import tempfile
import unittest
from datetime import datetime, timedelta

from sqlalchemy import create_engine

from database.connection import Base, SessionLocal
from processing.reportes import calcular_resumen_recaudacion
from services.estacionamiento_service import EstacionamientoService
from services.suscripcion_service import SuscripcionService
from services.vehiculo_service import VehiculoService
from ui.entradas import campo_obligatorio, parsear_fecha_hora, parsear_rango_fechas

T0 = datetime(2026, 11, 1, 10, 0, 0)


class BaseDatosTemporal(unittest.TestCase):
    def setUp(self):
        import database.models  # noqa: F401  (registra las tablas en Base.metadata)

        carpeta = tempfile.mkdtemp()
        self.ruta_bd = os.path.join(carpeta, "prueba.db")
        self.engine = create_engine(f"sqlite:///{self.ruta_bd}")
        Base.metadata.create_all(self.engine)
        SessionLocal.configure(bind=self.engine)

        self.vehiculos = VehiculoService()
        self.estacionamiento = EstacionamientoService()
        self.suscripciones = SuscripcionService()

    def tearDown(self):
        self.engine.dispose()


class TestCaso8RecaudacionMensualUnaVez(BaseDatosTemporal):
    def test_estadias_cubiertas_no_suman_ni_cuentan(self):
        self.vehiculos.registrar_vehiculo("ABCD12", "Ana", "ana@mail.cl")
        self.suscripciones.contratar_suscripcion("ABCD12", fecha_inicio=T0)

        for dia in (1, 2, 3):
            ingreso = T0 + timedelta(days=dia)
            self.estacionamiento.registrar_ingreso("ABCD12", fecha_ingreso=ingreso)
            salida = self.estacionamiento.registrar_salida("ABCD12", fecha_salida=ingreso + timedelta(hours=5))
            self.assertEqual(salida["monto"], 0)

        resumen = calcular_resumen_recaudacion(self.estacionamiento.listar_pagos())
        self.assertEqual(resumen["mensual"], 45000)
        self.assertEqual(resumen["cantidad_mensual"], 1)
        self.assertEqual(resumen["total"], 45000)

    def test_total_es_la_suma_de_las_tres_modalidades(self):
        self.vehiculos.registrar_vehiculo("ABCD12", "Ana", "ana@mail.cl")
        self.vehiculos.registrar_vehiculo("BCDF34", "Luis", "+56911112222")
        self.suscripciones.contratar_suscripcion("ABCD12", fecha_inicio=T0)

        self.estacionamiento.registrar_ingreso("BCDF34", modalidad="minuto", fecha_ingreso=T0)
        self.estacionamiento.registrar_salida("BCDF34", fecha_salida=T0 + timedelta(minutes=1, seconds=10))
        self.estacionamiento.registrar_ingreso("BCDF34", modalidad="diaria", fecha_ingreso=T0 + timedelta(days=1))
        self.estacionamiento.registrar_salida("BCDF34", fecha_salida=T0 + timedelta(days=2))
        self.estacionamiento.registrar_ingreso("ABCD12", fecha_ingreso=T0 + timedelta(hours=1))
        self.estacionamiento.registrar_salida("ABCD12", fecha_salida=T0 + timedelta(hours=2))

        resumen = calcular_resumen_recaudacion(self.estacionamiento.listar_pagos())
        self.assertEqual((resumen["minuto"], resumen["diaria"], resumen["mensual"]), (60, 12000, 45000))
        self.assertEqual(resumen["total"], 57060)
        self.assertEqual(resumen["cantidad_total"], 3)


class TestCaso9DatosIncorrectos(BaseDatosTemporal):
    """Cada dato incorrecto produce un ValueError con un mensaje legible (la UI lo muestra
    con mostrar_error) y la base de datos queda sin cambios."""

    def assertMensaje(self, operacion, texto_esperado):
        with self.assertRaises(ValueError) as ctx:
            operacion()
        self.assertIn(texto_esperado, str(ctx.exception))

    def test_patente_vacia_o_invalida(self):
        self.assertMensaje(lambda: campo_obligatorio("", "Patente"), "obligatorio")
        self.assertMensaje(lambda: self.vehiculos.registrar_vehiculo("123", "Ana", "a@a.cl"), "Patente invalida")
        self.assertEqual(self.vehiculos.listar_vehiculos(), [])

    def test_patente_duplicada(self):
        self.vehiculos.registrar_vehiculo("ABCD12", "Ana", "a@a.cl")
        self.assertMensaje(lambda: self.vehiculos.registrar_vehiculo("abcd-12", "Otra", "b@b.cl"), "Ya existe")
        self.assertEqual(len(self.vehiculos.listar_vehiculos()), 1)

    def test_vehiculo_no_registrado(self):
        self.assertMensaje(lambda: self.estacionamiento.registrar_ingreso("ZZZZ99"), "no está registrado")

    def test_salida_sin_estadia_activa(self):
        self.vehiculos.registrar_vehiculo("ABCD12", "Ana", "a@a.cl")
        self.assertMensaje(lambda: self.estacionamiento.registrar_salida("ABCD12"), "no tiene una estadía activa")

    def test_salida_anterior_al_ingreso(self):
        self.vehiculos.registrar_vehiculo("ABCD12", "Ana", "a@a.cl")
        self.estacionamiento.registrar_ingreso("ABCD12", fecha_ingreso=T0)
        self.assertMensaje(
            lambda: self.estacionamiento.registrar_salida("ABCD12", fecha_salida=T0 - timedelta(minutes=5)),
            "anterior",
        )
        self.assertEqual(len(self.estacionamiento.listar_vehiculos_dentro()), 1)
        self.assertEqual(self.estacionamiento.listar_pagos(), [])

    def test_suscripcion_superpuesta(self):
        self.vehiculos.registrar_vehiculo("ABCD12", "Ana", "a@a.cl")
        self.suscripciones.contratar_suscripcion("ABCD12", fecha_inicio=T0)
        self.assertMensaje(
            lambda: self.suscripciones.contratar_suscripcion("ABCD12", fecha_inicio=T0 + timedelta(days=10)),
            "superpone",
        )
        self.assertEqual(len(self.estacionamiento.listar_pagos()), 1)

    def test_fechas_mal_escritas_en_formularios(self):
        self.assertMensaje(lambda: parsear_fecha_hora("mañana", "Fecha/Hora Ingreso"), "YYYY-MM-DD HH:MM")
        self.assertMensaje(lambda: parsear_rango_fechas("2026/11/01", ""), "YYYY-MM-DD")


if __name__ == "__main__":
    unittest.main()

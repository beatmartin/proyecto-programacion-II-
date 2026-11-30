import unittest
from datetime import datetime, timedelta

from domain import (
    Diaria, Estadia, Mensual, ModalidadCobro, Pago, PorMinuto, Suscripcion, Vehiculo,
)

T0 = datetime(2026, 11, 1, 10, 0, 0)


class TestCobroPorMinuto(unittest.TestCase):
    def test_minutos_exactos(self):
        self.assertEqual(PorMinuto().calcular_monto(T0, T0 + timedelta(minutes=45)), 45 * 30)

    def test_fraccion_se_redondea_hacia_arriba(self):
        self.assertEqual(PorMinuto().calcular_monto(T0, T0 + timedelta(minutes=10, seconds=1)), 11 * 30)

    def test_minimo_un_minuto(self):
        self.assertEqual(PorMinuto().calcular_monto(T0, T0), 30)
        self.assertEqual(PorMinuto().calcular_monto(T0, T0 + timedelta(seconds=5)), 30)


class TestCobroDiaria(unittest.TestCase):
    def test_un_dia_exacto(self):
        self.assertEqual(Diaria().calcular_monto(T0, T0 + timedelta(hours=24)), 12000)

    def test_fraccion_cobra_dia_completo(self):
        self.assertEqual(Diaria().calcular_monto(T0, T0 + timedelta(hours=24, minutes=1)), 24000)

    def test_minimo_un_dia(self):
        self.assertEqual(Diaria().calcular_monto(T0, T0 + timedelta(hours=2)), 12000)

    def test_tres_dias_exactos(self):
        self.assertEqual(Diaria().calcular_monto(T0, T0 + timedelta(days=3)), 36000)


class TestMensual(unittest.TestCase):
    def test_estadia_cubierta_cuesta_cero(self):
        self.assertEqual(Mensual().calcular_monto(T0, T0 + timedelta(days=5)), 0)

    def test_monto_de_contratacion(self):
        self.assertEqual(Mensual().monto_suscripcion(), 45000)

    def test_suscripcion_dura_30_dias(self):
        s = Suscripcion("ABCD12", T0)
        self.assertEqual(s.fecha_termino, T0 + timedelta(days=30))
        self.assertEqual(s.monto, 45000)

    def test_vigencia_y_cobertura_por_inicio_de_estadia(self):
        s = Suscripcion("ABCD12", T0)
        self.assertTrue(s.cubre_ingreso(T0 + timedelta(days=29, hours=23)))
        self.assertFalse(s.cubre_ingreso(T0 + timedelta(days=30)))
        self.assertFalse(s.cubre_ingreso(T0 - timedelta(seconds=1)))

    def test_superposicion(self):
        a = Suscripcion("ABCD12", T0)
        b = Suscripcion("ABCD12", T0 + timedelta(days=10))
        c = Suscripcion("ABCD12", T0 + timedelta(days=30))
        otra_patente = Suscripcion("WXYZ99", T0 + timedelta(days=10))
        self.assertTrue(a.se_superpone_con(b))
        self.assertFalse(a.se_superpone_con(c))
        self.assertFalse(a.se_superpone_con(otra_patente))


class TestPolimorfismo(unittest.TestCase):
    def test_estadia_delega_en_la_modalidad(self):
        for nombre, esperado in (("minuto", 60), ("diaria", 12000), ("mensual", 0)):
            e = Estadia("ABCD12", T0, nombre)
            self.assertEqual(e.finalizar(T0 + timedelta(minutes=2)), esperado)
            self.assertEqual(e.monto, esperado)

    def test_clase_abstracta_no_se_instancia(self):
        with self.assertRaises(TypeError):
            ModalidadCobro()

    def test_fabrica(self):
        self.assertIsInstance(ModalidadCobro.desde_nombre("Por minuto"), PorMinuto)
        with self.assertRaises(ValueError):
            ModalidadCobro.desde_nombre("semanal")


class TestValidaciones(unittest.TestCase):
    def test_patente_normalizada_y_validada(self):
        self.assertEqual(Vehiculo("abcd-12", "Ana", "123").patente, "ABCD12")
        self.assertEqual(Vehiculo("ab1234", "Ana", "123").patente, "AB1234")
        for mala in ("", "123", "ABC", "ABCDE1", None):
            with self.assertRaises(ValueError):
                Vehiculo(mala, "Ana", "123")

    def test_setters_validan(self):
        v = Vehiculo("ABCD12", "Ana", "123")
        with self.assertRaises(ValueError):
            v.responsable = "  "
        with self.assertRaises(ValueError):
            v.contacto = ""

    def test_encapsulamiento(self):
        v = Vehiculo("ABCD12", "Ana", "123")
        with self.assertRaises(AttributeError):
            v.id = 5
        self.assertFalse(hasattr(v, "__patente"))

    def test_salida_anterior_al_ingreso(self):
        e = Estadia("ABCD12", T0, "minuto")
        with self.assertRaises(ValueError):
            e.finalizar(T0 - timedelta(minutes=1))

    def test_no_se_finaliza_dos_veces(self):
        e = Estadia("ABCD12", T0, "minuto")
        e.finalizar(T0 + timedelta(minutes=1))
        with self.assertRaises(ValueError):
            e.finalizar(T0 + timedelta(minutes=2))

    def test_pago_asociado_a_una_sola_cosa(self):
        with self.assertRaises(ValueError):
            Pago(100, T0, "minuto", "ABCD12")
        with self.assertRaises(ValueError):
            Pago(100, T0, "minuto", "ABCD12", estadia_id=1, suscripcion_id=1)
        with self.assertRaises(ValueError):
            Pago(-1, T0, "minuto", "ABCD12", estadia_id=1)
        self.assertEqual(Pago(0, T0, "mensual", "ABCD12", estadia_id=1).tipo, "estadia")

    def test_estadia_valida_el_monto_recibido(self):
        salida = T0 + timedelta(minutes=1)
        for malo in (-500, "abc", 12.5, True):
            with self.assertRaises(ValueError):
                Estadia("ABCD12", T0, "minuto", fecha_salida=salida, monto=malo)
        self.assertEqual(Estadia("ABCD12", T0, "minuto", fecha_salida=salida, monto=0).monto, 0)
        self.assertEqual(Estadia("ABCD12", T0, "minuto", fecha_salida=salida, monto=30).monto, 30)


class TestCompatibilidadConProcessing(unittest.TestCase):
    def test_processing_lee_los_objetos_de_dominio(self):
        from processing.filtros import filtrar_historial_estadias, filtrar_suscripciones_vigentes
        from processing.reportes import calcular_resumen_recaudacion

        e = Estadia("ABCD12", T0, "minuto", fecha_salida=T0 + timedelta(minutes=10))
        self.assertEqual(len(filtrar_historial_estadias([e], patente="abcd")), 1)
        s = Suscripcion("ABCD12", T0)
        self.assertEqual(len(filtrar_suscripciones_vigentes([s], T0 + timedelta(days=1))), 1)
        pagos = [
            Pago(300, T0, "minuto", "ABCD12", estadia_id=1),
            Pago(45000, T0, "mensual", "ABCD12", suscripcion_id=1),
        ]
        r = calcular_resumen_recaudacion(pagos)
        self.assertEqual((r["total"], r["minuto"], r["mensual"]), (45300, 300, 45000))


if __name__ == "__main__":
    unittest.main()

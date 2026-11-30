from datetime import datetime, timedelta

from domain.modalidad_cobro import Mensual
from domain.vehiculo import normalizar_patente


class Suscripcion:
    """Suscripcion mensual de 30 dias consecutivos para una patente."""

    def __init__(self, patente, fecha_inicio, monto=None, fecha_termino=None, id=None):
        self.__id = id
        self.patente = patente
        self.fecha_inicio = fecha_inicio
        self.__fecha_termino = (
            fecha_termino
            if fecha_termino is not None
            else fecha_inicio + timedelta(days=Mensual.DURACION_DIAS)
        )
        self.monto = Mensual().monto_suscripcion() if monto is None else monto
        if self.__fecha_termino <= self.__fecha_inicio:
            raise ValueError("La fecha de termino debe ser posterior a la de inicio.")

    @property
    def id(self):
        return self.__id

    @property
    def patente(self):
        return self.__patente

    @patente.setter
    def patente(self, valor):
        self.__patente = normalizar_patente(valor)

    @property
    def fecha_inicio(self):
        return self.__fecha_inicio

    @fecha_inicio.setter
    def fecha_inicio(self, valor):
        if not isinstance(valor, datetime):
            raise ValueError("fecha_inicio debe ser datetime.")
        self.__fecha_inicio = valor
        self.__fecha_termino = valor + timedelta(days=Mensual.DURACION_DIAS)

    @property
    def fecha_termino(self):
        return self.__fecha_termino

    @property
    def monto(self):
        return self.__monto

    @monto.setter
    def monto(self, valor):
        if not isinstance(valor, int) or isinstance(valor, bool) or valor <= 0:
            raise ValueError("El monto de la suscripcion debe ser un entero mayor a 0.")
        self.__monto = valor

    @property
    def modalidad(self):
        return Mensual.NOMBRE

    def esta_vigente(self, fecha_referencia):
        """Vigente en [inicio, termino). Misma regla que processing.filtros."""
        return self.__fecha_inicio <= fecha_referencia < self.__fecha_termino

    def cubre_ingreso(self, fecha_ingreso):
        """Una estadia queda cubierta si se inicia durante la vigencia."""
        return self.esta_vigente(fecha_ingreso)

    def se_superpone_con(self, otra):
        """True si ambos periodos comparten algun instante (misma patente).
        La usa la capa de persistencia para bloquear suscripciones superpuestas."""
        return (
            self.__patente == otra.patente
            and self.__fecha_inicio < otra.fecha_termino
            and otra.fecha_inicio < self.__fecha_termino
        )

    def __repr__(self):
        return (
            f"Suscripcion(patente={self.__patente!r}, "
            f"{self.__fecha_inicio:%Y-%m-%d} a {self.__fecha_termino:%Y-%m-%d})"
        )

from datetime import datetime

from domain.modalidad_cobro import ModalidadCobro
from domain.vehiculo import normalizar_patente


class Pago:
    """Pago asociado a exactamente una estadia o una suscripcion."""

    def __init__(self, monto, fecha_pago, modalidad, patente,
                 estadia_id=None, suscripcion_id=None, id=None):
        if (estadia_id is None) == (suscripcion_id is None):
            raise ValueError("Un pago debe asociarse a una estadia o a una suscripcion, no a ambas ni a ninguna.")
        self.__id = id
        self.__estadia_id = estadia_id
        self.__suscripcion_id = suscripcion_id
        self.monto = monto
        self.fecha_pago = fecha_pago
        self.modalidad = modalidad
        self.patente = patente

    @property
    def id(self):
        return self.__id

    @property
    def estadia_id(self):
        return self.__estadia_id

    @property
    def suscripcion_id(self):
        return self.__suscripcion_id

    @property
    def tipo(self):
        return "suscripcion" if self.__suscripcion_id is not None else "estadia"

    @property
    def monto(self):
        return self.__monto

    @monto.setter
    def monto(self, valor):
        if not isinstance(valor, int) or isinstance(valor, bool) or valor < 0:
            raise ValueError("El monto del pago debe ser un entero mayor o igual a 0.")
        self.__monto = valor

    @property
    def fecha_pago(self):
        return self.__fecha_pago

    @fecha_pago.setter
    def fecha_pago(self, valor):
        if not isinstance(valor, datetime):
            raise ValueError("fecha_pago debe ser datetime.")
        self.__fecha_pago = valor

    @property
    def modalidad(self):
        return self.__modalidad

    @modalidad.setter
    def modalidad(self, valor):
        self.__modalidad = ModalidadCobro.desde_nombre(valor).nombre

    @property
    def patente(self):
        return self.__patente

    @patente.setter
    def patente(self, valor):
        self.__patente = normalizar_patente(valor)

    def __repr__(self):
        return f"Pago({self.__monto}, {self.__modalidad}, {self.tipo}, {self.__patente!r})"

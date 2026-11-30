from datetime import datetime

from domain.modalidad_cobro import ModalidadCobro
from domain.vehiculo import normalizar_patente


class Estadia:
    """Permanencia de un vehiculo. Delega el calculo del cobro en la
    ModalidadCobro asignada (polimorfismo)."""

    def __init__(self, patente, fecha_ingreso, modalidad, fecha_salida=None, monto=None, id=None):
        self.__id = id
        self.patente = patente
        self.fecha_ingreso = fecha_ingreso
        self.modalidad_cobro = modalidad
        self.__fecha_salida = None
        self.__monto = None
        if fecha_salida is not None:
            self.__fecha_salida = self._validar_salida(fecha_salida)
            self.__monto = (
                self._validar_monto(monto)
                if monto is not None
                else self.__modalidad.calcular_monto(self.__fecha_ingreso, fecha_salida)
            )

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
    def fecha_ingreso(self):
        return self.__fecha_ingreso

    @fecha_ingreso.setter
    def fecha_ingreso(self, valor):
        if not isinstance(valor, datetime):
            raise ValueError("fecha_ingreso debe ser datetime.")
        salida = getattr(self, "_Estadia__fecha_salida", None)
        if salida is not None and valor > salida:
            raise ValueError("La fecha de ingreso no puede ser posterior a la de salida.")
        self.__fecha_ingreso = valor

    @property
    def modalidad_cobro(self):
        """Objeto ModalidadCobro asignado."""
        return self.__modalidad

    @modalidad_cobro.setter
    def modalidad_cobro(self, valor):
        if isinstance(valor, str):
            valor = ModalidadCobro.desde_nombre(valor)
        if not isinstance(valor, ModalidadCobro):
            raise ValueError("La modalidad debe ser una ModalidadCobro o su nombre.")
        self.__modalidad = valor

    @property
    def modalidad(self):
        """Nombre en texto ('minuto', 'diaria', 'mensual'); lo consume processing/."""
        return self.__modalidad.nombre

    @property
    def fecha_salida(self):
        return self.__fecha_salida

    @property
    def monto(self):
        return self.__monto

    @property
    def activa(self):
        return self.__fecha_salida is None

    @staticmethod
    def _validar_monto(valor):
        if not isinstance(valor, int) or isinstance(valor, bool) or valor < 0:
            raise ValueError("El monto de la estadia debe ser un entero mayor o igual a 0.")
        return valor

    def _validar_salida(self, fecha_salida):
        if not isinstance(fecha_salida, datetime):
            raise ValueError("fecha_salida debe ser datetime.")
        if fecha_salida < self.__fecha_ingreso:
            raise ValueError("La fecha de salida no puede ser anterior a la de ingreso.")
        return fecha_salida

    def calcular_monto(self, fecha_salida):
        """Monto que se cobraria si saliera en fecha_salida (no modifica la estadia)."""
        self._validar_salida(fecha_salida)
        return self.__modalidad.calcular_monto(self.__fecha_ingreso, fecha_salida)

    def finalizar(self, fecha_salida):
        """Cierra la estadia y devuelve el monto cobrado."""
        if not self.activa:
            raise ValueError("La estadia ya fue finalizada.")
        monto = self.calcular_monto(fecha_salida)
        self.__fecha_salida = fecha_salida
        self.__monto = monto
        return monto

    @property
    def duracion(self):
        if self.__fecha_salida is None:
            return None
        return self.__fecha_salida - self.__fecha_ingreso

    def __repr__(self):
        estado = "activa" if self.activa else "finalizada"
        return f"Estadia(patente={self.__patente!r}, {self.modalidad}, {estado})"

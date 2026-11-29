from abc import ABC, abstractmethod
from datetime import datetime, timedelta


class ModalidadCobro(ABC):
    """Clase abstracta de la jerarquia de cobro.

    Cada subclase implementa calcular_monto() con su propia regla.
    El resto del sistema solo depende de esta interfaz (polimorfismo).
    """

    NOMBRE = ""
    TARIFA = 0

    @property
    def nombre(self):
        return self.NOMBRE

    @property
    def tarifa(self):
        return self.TARIFA

    @abstractmethod
    def calcular_monto(self, fecha_ingreso, fecha_salida):
        """Devuelve el monto en CLP (entero) para una estadia."""

    @staticmethod
    def _validar_rango(fecha_ingreso, fecha_salida):
        if not isinstance(fecha_ingreso, datetime) or not isinstance(fecha_salida, datetime):
            raise ValueError("Las fechas de ingreso y salida deben ser datetime.")
        if fecha_salida < fecha_ingreso:
            raise ValueError("La fecha de salida no puede ser anterior a la de ingreso.")

    @staticmethod
    def _bloques_hacia_arriba(duracion, unidad):
        """Cantidad de bloques de 'unidad' en 'duracion', redondeando hacia
        arriba con aritmetica entera (sin errores de punto flotante)."""
        bloques, resto = divmod(duracion, unidad)
        if resto > timedelta(0):
            bloques += 1
        return max(bloques, 1)

    @staticmethod
    def desde_nombre(nombre):
        """Fabrica: 'minuto' | 'diaria' | 'mensual' -> instancia."""
        clave = str(nombre).strip().lower()
        if clave in ("minuto", "por minuto"):
            return PorMinuto()
        if clave == "diaria":
            return Diaria()
        if clave == "mensual":
            return Mensual()
        raise ValueError(f"Modalidad de cobro desconocida: {nombre!r}")

    def __repr__(self):
        return f"{self.__class__.__name__}(tarifa={self.TARIFA})"


class PorMinuto(ModalidadCobro):
    """$30 por minuto. Toda fraccion se redondea hacia arriba (minimo 1 minuto)."""

    NOMBRE = "minuto"
    TARIFA = 30

    def calcular_monto(self, fecha_ingreso, fecha_salida):
        self._validar_rango(fecha_ingreso, fecha_salida)
        minutos = self._bloques_hacia_arriba(fecha_salida - fecha_ingreso, timedelta(minutes=1))
        return minutos * self.TARIFA


class Diaria(ModalidadCobro):
    """$12.000 por bloque de 24 horas desde el ingreso. Toda fraccion adicional
    se cobra como dia completo (minimo 1 dia)."""

    NOMBRE = "diaria"
    TARIFA = 12000

    def calcular_monto(self, fecha_ingreso, fecha_salida):
        self._validar_rango(fecha_ingreso, fecha_salida)
        dias = self._bloques_hacia_arriba(fecha_salida - fecha_ingreso, timedelta(hours=24))
        return dias * self.TARIFA


class Mensual(ModalidadCobro):
    """Suscripcion de 30 dias a $45.000. Se paga al contratar; cada estadia
    iniciada durante la vigencia cuesta $0 al salir."""

    NOMBRE = "mensual"
    TARIFA = 45000
    DURACION_DIAS = 30

    def calcular_monto(self, fecha_ingreso, fecha_salida):
        self._validar_rango(fecha_ingreso, fecha_salida)
        return 0

    def monto_suscripcion(self):
        """Monto fijo que se paga al contratar la suscripcion."""
        return self.TARIFA

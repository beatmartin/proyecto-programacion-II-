import re

_PATRON_PATENTE = re.compile(r"^(?:[A-Z]{4}\d{2}|[A-Z]{2}\d{4})$")


def normalizar_patente(valor):
    """Devuelve la patente en mayusculas y sin espacios/guiones, o lanza ValueError.
    Acepta formato nuevo (ABCD12) y antiguo (AB1234)."""
    if not isinstance(valor, str):
        raise ValueError("La patente debe ser texto.")
    patente = valor.strip().upper().replace("-", "").replace(" ", "")
    if not _PATRON_PATENTE.match(patente):
        raise ValueError("Patente invalida. Use formato ABCD12 o AB1234.")
    return patente


class Vehiculo:
    def __init__(self, patente, responsable, contacto, id=None):
        self.__id = id
        self.patente = patente
        self.responsable = responsable
        self.contacto = contacto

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
    def responsable(self):
        return self.__responsable

    @responsable.setter
    def responsable(self, valor):
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError("El responsable no puede estar vacio.")
        self.__responsable = valor.strip()

    @property
    def contacto(self):
        return self.__contacto

    @contacto.setter
    def contacto(self, valor):
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError("El contacto no puede estar vacio.")
        self.__contacto = valor.strip()

    def __repr__(self):
        return f"Vehiculo(patente={self.__patente!r}, responsable={self.__responsable!r})"

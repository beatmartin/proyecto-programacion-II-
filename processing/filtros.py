from datetime import datetime

FORMATOS_FECHA = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d")
MODALIDADES_MINUTO = ("minuto", "por minuto")


# =============================================================================
# LECTURA DE REGISTROS (sin efectos secundarios)
# =============================================================================

def obtener_valor(registro, *claves, default=None):
    """Devuelve el primer valor no nulo encontrado entre las ``claves``.

    Cada clave puede ser un atributo simple (``"monto"``) o una ruta con puntos
    (``"estadia.vehiculo.patente"``). Funciona con objetos y con diccionarios.
    """
    for clave in claves:
        actual = registro
        encontrado = True
        for parte in clave.split("."):
            if isinstance(actual, dict) and parte in actual:
                actual = actual[parte]
            elif hasattr(actual, parte):
                actual = getattr(actual, parte)
            else:
                encontrado = False
                break
        if encontrado and actual is not None:
            return actual
    return default


def normalizar_fecha(valor):
    """Convierte ``valor`` en ``datetime`` (acepta datetime o texto); si no puede, devuelve None."""
    if isinstance(valor, datetime):
        return valor
    if isinstance(valor, str):
        for fmt in FORMATOS_FECHA:
            try:
                return datetime.strptime(valor.strip(), fmt)
            except ValueError:
                continue
    return None


def modalidad_de(registro):
    """Nombre de la modalidad en minúsculas ('minuto', 'diaria', 'mensual')."""
    return str(obtener_valor(registro, "modalidad", "tipo_modalidad", default="")).strip().lower()


def patente_de(registro):
    """Patente asociada a un vehículo, estadía, suscripción o pago."""
    return str(
        obtener_valor(
            registro,
            "patente",
            "vehiculo.patente",
            "estadia.patente",
            "estadia.vehiculo.patente",
            "suscripcion.patente",
            "suscripcion.vehiculo.patente",
            default="",
        )
    ).upper()


def es_pago_de_suscripcion(pago):
    """True si el pago se originó al contratar una suscripción mensual."""
    return obtener_valor(pago, "suscripcion_id", "suscripcion") is not None


# =============================================================================
# FILTROS (filter + lambda)
# =============================================================================

def _cumple_filtros(registro, fecha, patente, modalidad, fecha_inicio, fecha_fin):
    """Regla común de búsqueda por patente, modalidad y rango de fechas."""
    if patente and patente not in patente_de(registro):
        return False
    if modalidad and modalidad != "todas" and modalidad_de(registro) not in _sinonimos(modalidad):
        return False
    if fecha_inicio and (fecha is None or fecha < fecha_inicio):
        return False
    if fecha_fin and (fecha is None or fecha > fecha_fin):
        return False
    return True


def _sinonimos(modalidad):
    return MODALIDADES_MINUTO if modalidad in MODALIDADES_MINUTO else (modalidad,)


def _normalizar_busqueda(patente):
    """Texto buscado en el mismo formato que las patentes guardadas (sin espacios ni guiones)."""
    return patente.strip().upper().replace("-", "").replace(" ", "")


def filtrar_suscripciones_vigentes(suscripciones, fecha_referencia):
    """Suscripciones vigentes en ``fecha_referencia``: inicio <= referencia < término."""
    if not isinstance(fecha_referencia, datetime):
        raise ValueError("fecha_referencia debe ser una instancia de datetime.")

    return list(filter(lambda s: esta_vigente(s, fecha_referencia), suscripciones))


def esta_vigente(suscripcion, fecha_referencia):
    """Regla de vigencia de la pauta: desde el inicio (inclusive) hasta el término (exclusive)."""
    inicio = normalizar_fecha(obtener_valor(suscripcion, "fecha_inicio"))
    termino = normalizar_fecha(obtener_valor(suscripcion, "fecha_termino"))
    return inicio is not None and termino is not None and inicio <= fecha_referencia < termino


def filtrar_historial_estadias(estadias, patente="", modalidad="Todas", fecha_inicio=None, fecha_fin=None):
    """Estadías que cumplen los filtros; el rango de fechas se aplica sobre la fecha de ingreso."""
    patente_norm = _normalizar_busqueda(patente)
    modalidad_norm = modalidad.strip().lower()
    return list(
        filter(
            lambda e: _cumple_filtros(
                e,
                normalizar_fecha(obtener_valor(e, "fecha_ingreso")),
                patente_norm,
                modalidad_norm,
                fecha_inicio,
                fecha_fin,
            ),
            estadias,
        )
    )


def filtrar_pagos_por_periodo(pagos, patente="", modalidad="Todas", fecha_inicio=None, fecha_fin=None):
    """Pagos que cumplen los filtros; el rango se aplica sobre la fecha de registro del pago."""
    patente_norm = _normalizar_busqueda(patente)
    modalidad_norm = modalidad.strip().lower()
    return list(
        filter(
            lambda p: _cumple_filtros(
                p,
                normalizar_fecha(obtener_valor(p, "fecha_pago", "fecha_registro")),
                patente_norm,
                modalidad_norm,
                fecha_inicio,
                fecha_fin,
            ),
            pagos,
        )
    )

from datetime import datetime, time

FORMATO_FECHA_HORA = "%Y-%m-%d %H:%M:%S"
_FORMATOS_FECHA_HORA = (FORMATO_FECHA_HORA, "%Y-%m-%d %H:%M")
_FORMATO_FECHA = "%Y-%m-%d"


def texto_ahora():
    """Fecha y hora actual en el formato que usan los formularios."""
    return datetime.now().strftime(FORMATO_FECHA_HORA)


def parsear_fecha_hora(texto, campo="Fecha/Hora"):
    """Convierte 'YYYY-MM-DD HH:MM[:SS]' en datetime."""
    valor = texto.strip()
    if not valor:
        raise ValueError(f"{campo}: ingrese una fecha y hora (use el botón 'Ahora' o YYYY-MM-DD HH:MM).")
    for fmt in _FORMATOS_FECHA_HORA:
        try:
            return datetime.strptime(valor, fmt)
        except ValueError:
            continue
    raise ValueError(f"{campo}: '{valor}' no es válida. Use YYYY-MM-DD HH:MM o YYYY-MM-DD HH:MM:SS.")


def parsear_rango_fechas(desde_texto, hasta_texto):
    """Rango de días completos (desde 00:00:00 hasta 23:59:59). Campos vacíos = sin límite."""
    desde = _parsear_dia(desde_texto, "Desde")
    hasta = _parsear_dia(hasta_texto, "Hasta")
    fecha_inicio = datetime.combine(desde, time.min) if desde else None
    fecha_fin = datetime.combine(hasta, time.max) if hasta else None
    if fecha_inicio and fecha_fin and fecha_inicio > fecha_fin:
        raise ValueError("La fecha 'Desde' no puede ser posterior a la fecha 'Hasta'.")
    return fecha_inicio, fecha_fin


def _parsear_dia(texto, campo):
    valor = texto.strip()
    if not valor:
        return None
    try:
        return datetime.strptime(valor, _FORMATO_FECHA).date()
    except ValueError:
        raise ValueError(f"{campo}: '{valor}' no es una fecha válida. Use YYYY-MM-DD.") from None


def campo_obligatorio(texto, campo):
    """Devuelve el texto sin espacios o avisa si quedó vacío."""
    valor = texto.strip()
    if not valor:
        raise ValueError(f"El campo '{campo}' es obligatorio.")
    return valor

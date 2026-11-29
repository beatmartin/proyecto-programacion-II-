from functools import reduce

from processing.filtros import (
    MODALIDADES_MINUTO,
    es_pago_de_suscripcion,
    filtrar_pagos_por_periodo,
    modalidad_de,
    normalizar_fecha,
    obtener_valor,
    patente_de,
)

_FECHA_MINIMA = normalizar_fecha("1970-01-01")


# =============================================================================
# FORMATEO DE VALORES
# =============================================================================

def formatear_fecha(valor):
    """'YYYY-MM-DD HH:MM' o '-' si no hay fecha."""
    fecha = normalizar_fecha(valor)
    return fecha.strftime("%Y-%m-%d %H:%M") if fecha else "-"


def formatear_clp(monto):
    """Monto en pesos chilenos con separador de miles: 45000 -> '$45.000'."""
    valor = int(round(float(monto or 0)))
    return f"${valor:,}".replace(",", ".")


def _nombre_modalidad(registro):
    nombres = {"minuto": "Por minuto", "por minuto": "Por minuto", "diaria": "Diaria", "mensual": "Mensual"}
    return nombres.get(modalidad_de(registro), "-")


def _concepto_pago(pago):
    if es_pago_de_suscripcion(pago):
        return "Suscripción"
    if modalidad_de(pago) == "mensual":
        return "Estadía cubierta"
    return "Estadía"


# =============================================================================
# FILAS PARA TABLAS (map + lambda)
# =============================================================================

def formatear_filas_vehiculos(vehiculos):
    return list(
        map(
            lambda v: (
                patente_de(v) or "-",
                obtener_valor(v, "responsable", default="-"),
                obtener_valor(v, "contacto", default="-"),
            ),
            vehiculos,
        )
    )


def formatear_filas_suscripciones(suscripciones):
    return list(
        map(
            lambda s: (
                patente_de(s) or "-",
                formatear_fecha(obtener_valor(s, "fecha_inicio")),
                formatear_fecha(obtener_valor(s, "fecha_termino")),
                formatear_clp(obtener_valor(s, "monto", default=0)),
            ),
            suscripciones,
        )
    )


def formatear_filas_vehiculos_activos(estadias_activas):
    return list(
        map(
            lambda e: (
                patente_de(e) or "-",
                formatear_fecha(obtener_valor(e, "fecha_ingreso")),
                _nombre_modalidad(e),
            ),
            estadias_activas,
        )
    )


def formatear_filas_estadias(estadias):
    """Filas del historial de estadías, de la más reciente a la más antigua."""
    ordenadas = sorted(
        estadias,
        key=lambda e: normalizar_fecha(obtener_valor(e, "fecha_ingreso")) or _FECHA_MINIMA,
        reverse=True,
    )
    return list(
        map(
            lambda e: (
                obtener_valor(e, "id", default="-"),
                patente_de(e) or "-",
                formatear_fecha(obtener_valor(e, "fecha_ingreso")),
                formatear_fecha(obtener_valor(e, "fecha_salida")),
                _nombre_modalidad(e),
                "Activa" if obtener_valor(e, "fecha_salida") is None else "Finalizada",
                "-"
                if obtener_valor(e, "fecha_salida") is None
                else formatear_clp(obtener_valor(e, "monto", "monto_cobrado", "pago.monto", default=0)),
            ),
            ordenadas,
        )
    )


def formatear_filas_pagos(pagos):
    """Filas del historial de pagos, del más reciente al más antiguo."""
    ordenados = sorted(
        pagos,
        key=lambda p: normalizar_fecha(obtener_valor(p, "fecha_pago", "fecha_registro")) or _FECHA_MINIMA,
        reverse=True,
    )
    return list(
        map(
            lambda p: (
                obtener_valor(p, "id", default="-"),
                formatear_fecha(obtener_valor(p, "fecha_pago", "fecha_registro")),
                patente_de(p) or "-",
                _concepto_pago(p),
                _nombre_modalidad(p),
                formatear_clp(obtener_valor(p, "monto", default=0)),
            ),
            ordenados,
        )
    )


# =============================================================================
# RECAUDACIÓN (filter + reduce + lambda)
# =============================================================================

def sumar_montos(pagos):
    """Suma los montos de una colección de pagos con reduce."""
    return reduce(lambda acumulado, p: acumulado + int(round(float(obtener_valor(p, "monto", default=0)))), pagos, 0)


def calcular_resumen_recaudacion(pagos, fecha_inicio=None, fecha_fin=None):
    """Total recaudado y su distribución por modalidad en el período indicado.

    El período se evalúa con la fecha de registro de cada pago. La modalidad
    mensual solo cuenta los pagos de contratación de suscripciones: el cobro
    de $0 que se registra al cerrar una estadía cubierta no es un ingreso
    nuevo, así que no se suma ni se cuenta (caso de verificación 8).
    """
    pagos_periodo = filtrar_pagos_por_periodo(pagos, fecha_inicio=fecha_inicio, fecha_fin=fecha_fin)

    pagos_mensual = list(filter(es_pago_de_suscripcion, pagos_periodo))
    pagos_estadia = list(filter(lambda p: not es_pago_de_suscripcion(p), pagos_periodo))
    pagos_minuto = list(filter(lambda p: modalidad_de(p) in MODALIDADES_MINUTO, pagos_estadia))
    pagos_diaria = list(filter(lambda p: modalidad_de(p) == "diaria", pagos_estadia))

    total_minuto = sumar_montos(pagos_minuto)
    total_diaria = sumar_montos(pagos_diaria)
    total_mensual = sumar_montos(pagos_mensual)

    return {
        "total": total_minuto + total_diaria + total_mensual,
        "minuto": total_minuto,
        "diaria": total_diaria,
        "mensual": total_mensual,
        "cantidad_total": len(pagos_minuto) + len(pagos_diaria) + len(pagos_mensual),
        "cantidad_minuto": len(pagos_minuto),
        "cantidad_diaria": len(pagos_diaria),
        "cantidad_mensual": len(pagos_mensual),
    }


def generar_filas_desglose_recaudacion(resumen):
    """Filas (modalidad, cantidad, monto, porcentaje) para la tabla de recaudación."""
    total = resumen.get("total", 0)
    categorias = [
        ("Por minuto", resumen.get("cantidad_minuto", 0), resumen.get("minuto", 0)),
        ("Diaria", resumen.get("cantidad_diaria", 0), resumen.get("diaria", 0)),
        ("Mensual", resumen.get("cantidad_mensual", 0), resumen.get("mensual", 0)),
    ]
    return list(
        map(
            lambda item: (
                item[0],
                item[1],
                formatear_clp(item[2]),
                f"{item[2] / total * 100:.1f}%" if total > 0 else "0.0%",
            ),
            categorias,
        )
    )

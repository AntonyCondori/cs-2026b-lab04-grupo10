from datetime import date, datetime


def calcular_puntos_mes(transacciones, usuario_id, anio, mes):
    """Suma los puntos de un usuario en un mes dado.

    transacciones: iterable de diccionarios con las claves
        "usuario_id", "fecha" (date o datetime) y "puntos" (numero).
    """
    if not 1 <= mes <= 12:
        raise ValueError("El mes debe estar entre 1 y 12")

    total = 0
    for t in transacciones:
        if t["usuario_id"] != usuario_id:
            continue
        fecha = t["fecha"]
        if isinstance(fecha, datetime):
            fecha = fecha.date()
        if isinstance(fecha, date) and fecha.year == anio and fecha.month == mes:
            total += t["puntos"]
    return total

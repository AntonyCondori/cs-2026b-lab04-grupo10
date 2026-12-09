"""Borrador v1 (E5): la lógica del borrador v0 SIN cambios + un adaptador mínimo del equipo.

El adaptador solo traduce la interfaz de la spec (Entrega, puntos_del_mes) a la del borrador
(diccionarios con "puntos"), para poder ejecutar las mismas pruebas de la HU-10 sobre su lógica.
"""
from dataclasses import dataclass, field
from datetime import date, datetime

from src.solicitudes.operaciones_lab10 import calcular_puntos_distrito


# ---------------- código del borrador v0 (generado con prompt vago), sin cambios ----------------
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


# ---------------- adaptador mínimo añadido por el equipo (no corrige la lógica) ----------------
@dataclass(frozen=True)
class Entrega:
    id: int
    usuario: str
    fecha: date
    material: str
    distrito: str
    peso_kg: float
    estado: str = "COMPLETADA"


@dataclass
class ResumenMes:
    usuario_id: str
    periodo: str
    puntos: int = 0
    entregas_acreditadas: int = 0
    duplicadas_ignoradas: int = 0
    por_material: dict = field(default_factory=dict)


def puntos_del_mes(entregas, usuario_id, anio, mes, fabrica):
    transacciones = [
        {"usuario_id": e.usuario, "fecha": e.fecha,
         "puntos": round(calcular_puntos_distrito(fabrica, e.material, e.distrito) * e.peso_kg)}
        for e in entregas
    ]
    total = calcular_puntos_mes(transacciones, usuario_id, anio, mes)
    return ResumenMes(usuario_id=usuario_id, periodo=f"{anio:04d}-{mes:02d}", puntos=total)

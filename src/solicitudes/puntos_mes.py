"""HU-10: puntos de un usuario en el mes (specs/hu-10-puntos-mes)."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import date

from src.solicitudes.operaciones_lab10 import SaldoVecinos, calcular_puntos_distrito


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
    por_material: dict[str, int] = field(default_factory=dict)


def _validar_parametros(usuario_id: str, anio: int, mes: int) -> None:
    if not isinstance(usuario_id, str) or not re.fullmatch(r"V\d{2}", usuario_id):
        raise ValueError(f"usuario inválido {usuario_id!r}: use el formato VNN, por ejemplo V01")
    if isinstance(anio, bool) or not isinstance(anio, int):
        raise ValueError(f"anio inválido {anio!r}: debe ser un entero")
    if isinstance(mes, bool) or not isinstance(mes, int) or not 1 <= mes <= 12:
        raise ValueError(f"mes inválido {mes!r}: debe estar entre 1 y 12")


def _validar_peso(entrega: Entrega) -> None:
    peso = entrega.peso_kg
    if isinstance(peso, bool) or not isinstance(peso, (int, float)) or not math.isfinite(peso) or peso <= 0:
        raise ValueError(f"peso inválido {peso!r} en la entrega {entrega.id}: debe ser un número finito > 0")


def _del_periodo(entregas, usuario_id: str, anio: int, mes: int) -> list[Entrega]:
    """Entregas COMPLETADAS del usuario en el mes indicado (bordes del mes incluidos)."""
    return [
        e for e in entregas
        if e.usuario == usuario_id and e.estado == "COMPLETADA"
        and e.fecha.year == anio and e.fecha.month == mes
    ]


def _puntos_de(entrega: Entrega, fabrica) -> int:
    """Puntos por kg del material en su distrito (regla del ISSUE-03) por los kg entregados."""
    _validar_peso(entrega)
    return round(calcular_puntos_distrito(fabrica, entrega.material, entrega.distrito) * entrega.peso_kg)


def puntos_del_mes(entregas, usuario_id: str, anio: int, mes: int, fabrica) -> ResumenMes:
    """Resumen de puntos de `usuario_id` en `anio`-`mes`; la fábrica viene de crear_servicio()."""
    _validar_parametros(usuario_id, anio, mes)
    resumen = ResumenMes(usuario_id=usuario_id, periodo=f"{anio:04d}-{mes:02d}")
    saldo = SaldoVecinos()  # la regla "una vez por entrega" (ISSUE-01) vive solo en SaldoVecinos
    for e in _del_periodo(entregas, usuario_id, anio, mes):
        if e.id in saldo.solicitudes_acreditadas:
            # Reenvío de una entrega ya acreditada: se ignora sin leer sus datos (pueden venir alterados).
            resumen.duplicadas_ignoradas += 1
            continue
        puntos = _puntos_de(e, fabrica)
        saldo.actualizar("solicitud_completada", {"id": e.id, "usuario": e.usuario, "puntos": puntos})
        resumen.entregas_acreditadas += 1
        resumen.por_material[e.material] = resumen.por_material.get(e.material, 0) + puntos
    resumen.puntos = saldo.saldos.get(usuario_id, 0)
    return resumen

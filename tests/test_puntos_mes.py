"""HU-10: puntos de un usuario en el mes (specs/hu-10-puntos-mes/spec.md).

La variable MODULO permite ejecutar las mismas pruebas contra un borrador y contra la versión final.
"""
import importlib
import math
import os
from datetime import date

import pytest

from src.solicitudes.arranque import crear_servicio

mod = importlib.import_module(os.environ.get("MODULO", "src.solicitudes.puntos_mes"))
FABRICA = crear_servicio().fabrica
NOVIEMBRE = (2026, 11)


def entrega(id_, fecha, material="PLASTICO", distrito="D01", peso=1.0, usuario="V01", estado="COMPLETADA"):
    return mod.Entrega(id=id_, usuario=usuario, fecha=fecha, material=material,
                       distrito=distrito, peso_kg=peso, estado=estado)


def calcular(entregas, usuario="V01", anio=2026, mes=11):
    return mod.puntos_del_mes(entregas, usuario, anio, mes, FABRICA)


# Escenario 1
def test_puntos_de_un_mes_con_entregas():
    r = calcular([entrega(1, date(2026, 11, 3), "PLASTICO", "D01", 2.0),
                  entrega(2, date(2026, 11, 10), "VIDRIO", "D01", 1.0)])
    assert (r.usuario_id, r.periodo, r.puntos, r.entregas_acreditadas) == ("V01", "2026-11", 45, 2)
    assert r.por_material == {"PLASTICO": 30, "VIDRIO": 15}
    assert sum(r.por_material.values()) == r.puntos


# Escenario 2 (seguridad): acreditación duplicada
def test_entrega_repetida_con_peso_alterado_se_acredita_una_sola_vez():
    r = calcular([entrega(501, date(2026, 11, 5), peso=2.0),
                  entrega(501, date(2026, 11, 5), peso=50.0)])
    assert (r.puntos, r.entregas_acreditadas, r.duplicadas_ignoradas) == (30, 1, 1)


def test_reenvio_identico_no_duplica_pero_otra_entrega_si_suma():
    primera = entrega(501, date(2026, 11, 5), peso=2.0)
    r = calcular([primera, primera, entrega(502, date(2026, 11, 6), "VIDRIO", peso=1.0)])
    assert (r.puntos, r.entregas_acreditadas, r.duplicadas_ignoradas) == (45, 2, 1)


# Escenario 3
def test_solo_cuentan_entregas_del_usuario_del_mes_y_completadas():
    r = calcular([
        entrega(1, date(2026, 10, 31)),
        entrega(2, date(2026, 11, 1)),
        entrega(3, date(2026, 11, 30)),
        entrega(4, date(2026, 12, 1)),
        entrega(5, date(2026, 11, 15), estado="CANCELADA"),
        entrega(6, date(2026, 11, 15), usuario="V02"),
    ])
    assert (r.puntos, r.entregas_acreditadas) == (30, 2)


# Escenario 4
def test_bono_distrital_de_plastico_solo_en_d01():
    r = calcular([entrega(1, date(2026, 11, 2), distrito="D01"),
                  entrega(2, date(2026, 11, 2), distrito="D02")])
    assert r.puntos == 25


# Escenario 5
def test_mes_sin_entregas_devuelve_cero():
    r = calcular([entrega(1, date(2026, 11, 2))], usuario="V03")
    assert (r.puntos, r.entregas_acreditadas, r.duplicadas_ignoradas, r.por_material) == (0, 0, 0, {})


# Escenario 6
@pytest.mark.parametrize("usuario, mes, campo", [
    ("V01", 0, "mes"), ("V01", 13, "mes"), ("X99", 11, "usuario"), ("v1", 11, "usuario"), ("V001", 11, "usuario"),
])
def test_parametros_invalidos(usuario, mes, campo):
    with pytest.raises(ValueError, match=campo):
        calcular([], usuario=usuario, mes=mes)


@pytest.mark.parametrize("peso", [0, -1.0, math.nan, math.inf, True])
def test_peso_invalido(peso):
    with pytest.raises(ValueError, match="peso"):
        calcular([entrega(1, date(2026, 11, 2), peso=peso)])


def test_anio_no_entero():
    with pytest.raises(ValueError, match="anio"):
        calcular([], anio="2026")


# Corrección de la revisión del PR (E4): un reenvío corrupto no debe impedir calcular el mes.
def test_duplicado_con_datos_corruptos_se_ignora_sin_error():
    r = calcular([entrega(501, date(2026, 11, 5), peso=2.0),
                  entrega(501, date(2026, 11, 5), material="METAL", peso=math.nan)])
    assert (r.puntos, r.entregas_acreditadas, r.duplicadas_ignoradas) == (30, 1, 1)


def test_material_inexistente():
    with pytest.raises(ValueError, match="METAL"):
        calcular([entrega(1, date(2026, 11, 2), material="METAL")])

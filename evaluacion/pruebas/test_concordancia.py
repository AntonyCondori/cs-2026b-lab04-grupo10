"""Pruebas de la kappa ponderada de concordancia.py (E7)."""
from __future__ import annotations

import pytest

from evaluacion.evals.juez.concordancia import acuerdo, comparar, kappa_ponderada


def test_kappa_acuerdo_perfecto_y_desacuerdo_total():
    assert kappa_ponderada([1, 2, 3, 4, 5], [1, 2, 3, 4, 5]) == pytest.approx(1.0)
    assert kappa_ponderada([1, 2, 3, 4, 5], [5, 4, 3, 2, 1]) == pytest.approx(-1.0)


def test_kappa_penaliza_mas_los_desacuerdos_lejanos():
    cerca = kappa_ponderada([5, 4, 3, 1, 2], [4, 4, 3, 1, 2])
    lejos = kappa_ponderada([5, 4, 3, 1, 2], [1, 4, 3, 1, 2])
    assert cerca > lejos


def test_acuerdo_exacto_y_mas_menos_uno():
    assert acuerdo([5, 4, 1], [5, 5, 3]) == pytest.approx(1 / 3)
    assert acuerdo([5, 4, 1], [5, 5, 3], tolerancia=1) == pytest.approx(2 / 3)


def test_comparar_omite_calificadores_incompletos_y_lista_desacuerdos():
    res = comparar(["r1", "r2", "r3"], {"juez": [5, 4, 1], "a": [5, 4, 4], "b": [5, None, 4]})
    assert [r["par"] for r in res] == ["juez vs a"]
    assert res[0]["desacuerdos"] == ["r3 (juez=1, a=4)"]

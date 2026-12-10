"""Concordancia del modelo juez con calificaciones humanas (Lab 13, E7).

Uso: python evaluacion/evals/juez/concordancia.py [--csv calificaciones.csv]

Lee calificaciones.csv (id, juez, integrante_a, integrante_b; puntajes 1-5) y, para cada par de
calificadores con datos completos, calcula el acuerdo exacto, el acuerdo a ±1 y la kappa de Cohen
ponderada cuadrática (Cohen, 1968): 1 = acuerdo perfecto, 0 = acuerdo igual al azar. Lista los
desacuerdos de 2 o más puntos, que son los que se revisan para ajustar la rúbrica.
"""
from __future__ import annotations

import argparse
import csv
import itertools
import pathlib
import sys

BASE = pathlib.Path(__file__).resolve().parent
CATEGORIAS = (1, 2, 3, 4, 5)


def kappa_ponderada(a: list[int], b: list[int], categorias: tuple[int, ...] = CATEGORIAS) -> float:
    """Kappa de Cohen con pesos cuadráticos: 1 - sum(w*O) / sum(w*E)."""
    if len(a) != len(b) or not a:
        raise ValueError("Se necesitan dos listas no vacías del mismo tamaño")
    k, n = len(categorias), len(a)
    idx = {c: i for i, c in enumerate(categorias)}
    observada = [[0.0] * k for _ in range(k)]
    for x, y in zip(a, b, strict=True):
        observada[idx[x]][idx[y]] += 1 / n
    fila = [sum(observada[i]) for i in range(k)]
    col = [sum(observada[i][j] for i in range(k)) for j in range(k)]
    peso = [[((i - j) / (k - 1)) ** 2 for j in range(k)] for i in range(k)]
    num = sum(peso[i][j] * observada[i][j] for i in range(k) for j in range(k))
    den = sum(peso[i][j] * fila[i] * col[j] for i in range(k) for j in range(k))
    return 1.0 if den == 0 else 1 - num / den


def acuerdo(a: list[int], b: list[int], tolerancia: int = 0) -> float:
    return sum(abs(x - y) <= tolerancia for x, y in zip(a, b, strict=True)) / len(a)


def cargar(ruta: pathlib.Path) -> tuple[list[str], dict[str, list[int | None]]]:
    with ruta.open(encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    ids = [f["id"] for f in filas]
    columnas = [c for c in filas[0] if c != "id"]
    datos = {c: [int(f[c]) if f[c].strip() else None for f in filas] for c in columnas}
    return ids, datos


def comparar(ids: list[str], datos: dict[str, list[int | None]]) -> list[dict]:
    completos = [c for c, v in datos.items() if all(x is not None for x in v)]
    resultados = []
    for p, q in itertools.combinations(completos, 2):
        a, b = datos[p], datos[q]
        resultados.append({
            "par": f"{p} vs {q}", "exacto": acuerdo(a, b), "mas_menos_1": acuerdo(a, b, 1),
            "kappa": kappa_ponderada(a, b),
            "desacuerdos": [f"{i} ({p}={x}, {q}={y})" for i, x, y in zip(ids, a, b, strict=True)
                            if abs(x - y) >= 2],
        })
    return resultados


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Concordancia juez vs. personas")
    ap.add_argument("--csv", type=pathlib.Path, default=BASE / "calificaciones.csv")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ids, datos = cargar(args.csv)
    pendientes = [c for c, v in datos.items() if any(x is None for x in v)]
    print(f"{len(ids)} respuestas · calificadores: {', '.join(datos)}")
    if pendientes:
        print(f"Faltan calificaciones de: {', '.join(pendientes)} (complete el CSV por separado)")
    resultados = comparar(ids, datos)
    if not resultados:
        return 1
    print(f"\n{'Par comparado':<28}{'Exacto':>8}{'±1':>7}{'Kappa ponderada':>18}")
    for r in resultados:
        print(f"{r['par']:<28}{r['exacto']:>8.0%}{r['mas_menos_1']:>7.0%}{r['kappa']:>18.2f}")
    for r in resultados:
        if r["desacuerdos"]:
            print(f"Desacuerdos a revisar ({r['par']}): {'; '.join(r['desacuerdos'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

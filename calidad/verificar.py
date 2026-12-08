"""Compuertas de calidad de EcoRecicla AQP (Lab 12).

Uso:
    python calidad/verificar.py <modulo> [--pruebas RUTA ...] [--json SALIDA]

<modulo> es un nombre con puntos (src.solicitudes.puntos_mes). Las pruebas reciben la variable
MODULO con ese nombre, de modo que las mismas pruebas se pueden ejecutar contra un borrador y
contra la versión final. Devuelve 1 si alguna compuerta falla, para que el CI bloquee el PR.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET  # noqa: S405 - solo lee el XML que genera pytest localmente

RAIZ = pathlib.Path(__file__).resolve().parents[1]
APROBADAS = RAIZ / "calidad" / "dependencias_aprobadas.txt"
COBERTURA_MINIMA = 85
RAMAS_MINIMA = 80
CC_MAXIMA = 10  # radon: A (1-5) y B (6-10)
PATRONES_SECRETO = (
    r"\bsk-[A-Za-z0-9_-]{16,}",
    r"\bghp_[A-Za-z0-9]{20,}",
    r"\bAKIA[0-9A-Z]{16}\b",
    r"(?i)\b(api_?key|token|secret|password)\s*[:=]\s*['\"][^'\"]{6,}['\"]",
)


class Compuerta:
    def __init__(self, nombre: str, aprobada: bool, detalle: str):
        self.nombre, self.aprobada, self.detalle = nombre, aprobada, detalle

    def como_dict(self) -> dict:
        return {"compuerta": self.nombre, "aprobada": self.aprobada, "detalle": self.detalle}


def archivo_del_modulo(modulo: str) -> pathlib.Path:
    return RAIZ / (modulo.replace(".", "/") + ".py")


def _ejecutar(*args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(list(args), cwd=RAIZ, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=env, check=False)


# ------------------------------------------------------------------ compuertas
def dependencias(archivo: pathlib.Path) -> Compuerta:
    aprobadas = {
        linea.strip() for linea in APROBADAS.read_text(encoding="utf-8").splitlines()
        if linea.strip() and not linea.startswith("#")
    }
    importadas = set()
    for nodo in ast.walk(ast.parse(archivo.read_text(encoding="utf-8"))):
        if isinstance(nodo, ast.Import):
            importadas |= {a.name.split(".")[0] for a in nodo.names}
        elif isinstance(nodo, ast.ImportFrom) and nodo.module and nodo.level == 0:
            importadas.add(nodo.module.split(".")[0])
    fuera = sorted(importadas - aprobadas)
    if fuera:
        return Compuerta("Dependencias aprobadas", False, "no aprobadas: " + ", ".join(fuera))
    return Compuerta("Dependencias aprobadas", True, f"{len(importadas)} importaciones aprobadas")


def pruebas_y_cobertura(modulo: str, archivo: pathlib.Path, pruebas: list[str]) -> list[Compuerta]:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="verificar-"))
    env = {**os.environ, "MODULO": modulo, "PYTHONPATH": str(RAIZ), "PYTHONDONTWRITEBYTECODE": "1"}
    _ejecutar(sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *pruebas,
              f"--basetemp={tmp / 'pt'}", f"--junitxml={tmp / 'junit.xml'}",
              f"--cov={archivo.parent}", "--cov-branch", f"--cov-report=json:{tmp / 'cov.json'}", env=env)
    pasan = fallan = 0
    if (tmp / "junit.xml").exists():
        for suite in ET.parse(tmp / "junit.xml").getroot().iter("testsuite"):  # noqa: S314
            total = int(suite.get("tests", 0))
            malas = int(suite.get("failures", 0)) + int(suite.get("errors", 0))
            pasan += total - malas - int(suite.get("skipped", 0))
            fallan += malas
    pruebas_ok = fallan == 0 and pasan > 0
    lineas = ramas = 0
    if (tmp / "cov.json").exists():
        archivos = json.loads((tmp / "cov.json").read_text(encoding="utf-8"))["files"]
        clave = next((k for k in archivos if pathlib.Path(k).resolve() == archivo.resolve()), None)
        if clave:
            resumen = archivos[clave]["summary"]
            lineas = round(100 * resumen["covered_lines"] / max(resumen["num_statements"], 1))
            ramas = round(100 * resumen["covered_branches"] / resumen["num_branches"]) \
                if resumen["num_branches"] else 100
    return [
        Compuerta("Pruebas (HU)", pruebas_ok, f"{pasan} pasan, {fallan} fallan"),
        Compuerta("Cobertura", lineas >= COBERTURA_MINIMA, f"{lineas} % (mínimo {COBERTURA_MINIMA} %)"),
        # E5 (Lab 12): compuerta nueva. Los casos borde son ramas; el código generado suele omitirlas.
        Compuerta("Cobertura de ramas", ramas >= RAMAS_MINIMA, f"{ramas} % (mínimo {RAMAS_MINIMA} %)"),
    ]


def ruff(archivo: pathlib.Path) -> Compuerta:
    salida = _ejecutar(sys.executable, "-m", "ruff", "check", "--output-format", "json", str(archivo))
    hallazgos = json.loads(salida.stdout or "[]")
    codigos = ", ".join(sorted({h["code"] or "E999" for h in hallazgos}))
    detalle = f"{len(hallazgos)} hallazgo(s)" + (f": {codigos}" if codigos else "")
    return Compuerta("Ruff (estilo y errores)", not hallazgos, detalle)


def bandit(archivo: pathlib.Path) -> Compuerta:
    salida = _ejecutar(sys.executable, "-m", "bandit", "-q", "-f", "json", str(archivo))
    resultados = json.loads(salida.stdout or "{}").get("results", [])
    if not resultados:
        return Compuerta("Bandit (seguridad)", True, "sin hallazgos")
    detalle = ", ".join(sorted({f"{r['test_id']} ({r['issue_severity']})" for r in resultados}))
    return Compuerta("Bandit (seguridad)", False, detalle)


def radon(archivo: pathlib.Path) -> Compuerta:
    from radon.complexity import cc_rank, cc_visit

    try:
        bloques = cc_visit(archivo.read_text(encoding="utf-8"))
    except SyntaxError as exc:
        return Compuerta("Radon (complejidad)", False, f"no se pudo analizar: {exc.msg}")
    maxima = max((b.complexity for b in bloques), default=0)
    return Compuerta("Radon (complejidad)", maxima <= CC_MAXIMA,
                     f"máximo {cc_rank(maxima) if maxima else 'A'} (CC={maxima})")


def secretos(archivo: pathlib.Path) -> Compuerta:
    texto = archivo.read_text(encoding="utf-8")
    n = sum(len(re.findall(p, texto)) for p in PATRONES_SECRETO)
    return Compuerta("Secretos en el código", n == 0, f"{n} posible(s) secreto(s)")


# ------------------------------------------------------------------- ejecución
def verificar(modulo: str, pruebas: list[str]) -> list[Compuerta]:
    archivo = archivo_del_modulo(modulo)
    if not archivo.is_file():
        raise SystemExit(f"No existe {archivo.relative_to(RAIZ)}")
    return [dependencias(archivo), *pruebas_y_cobertura(modulo, archivo, pruebas),
            ruff(archivo), bandit(archivo), radon(archivo), secretos(archivo)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compuertas de calidad de EcoRecicla AQP")
    parser.add_argument("modulo")
    parser.add_argument("--pruebas", nargs="+", default=["tests"])
    parser.add_argument("--json", type=pathlib.Path)
    args = parser.parse_args(argv)

    compuertas = verificar(args.modulo, args.pruebas)
    print(f"Compuertas de calidad · {args.modulo}")
    for c in compuertas:
        print(f"  [{'PASA' if c.aprobada else 'FALLA'}] {c.nombre:<24} {c.detalle}")
    aprobadas = sum(c.aprobada for c in compuertas)
    print(f"  Resultado: {aprobadas}/{len(compuertas)} compuertas aprobadas")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps({"modulo": args.modulo, "aprobadas": aprobadas,
                                         "total": len(compuertas),
                                         "compuertas": [c.como_dict() for c in compuertas]},
                                        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if aprobadas == len(compuertas) else 1


if __name__ == "__main__":
    sys.exit(main())

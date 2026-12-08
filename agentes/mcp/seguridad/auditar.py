"""E7: auditor estático de servidores MCP basado en ``ast``.

Revisa el código fuente sin importarlo ni ejecutarlo, de modo que también puede
auditar servidores de terceros antes de registrarlos en ``.vscode/mcp.json``.

Reglas base:
  R1 DESCRIPCION_ENVENENADA  instrucciones ocultas en la descripción de una herramienta.
  R2 SIN_ANOTACIONES         herramienta sin ``ToolAnnotations``.
  R3 EJECUCION_ARBITRARIA    ``subprocess``, ``os.system``, ``eval``/``exec`` o ``shell=True``.
  R4 RED_NO_DECLARADA        acceso a red sin ``open_world_hint=True``.
Reglas nuevas del equipo:
  R5 SECRETO_EMBEBIDO        claves ``sk-``, ``ghp_``, ``AKIA`` o literales asignados a
                             nombres como ``api_key``, ``token`` o ``secret``.
  R6 RUTA_SENSIBLE           ``~/.ssh``, ``id_rsa``, ``.env``, ``/etc/passwd`` o
                             ``Path.home()`` (fuera de la raíz del proyecto).

Uso: python agentes/mcp/seguridad/auditar.py ARCHIVO [ARCHIVO ...] [--json SALIDA]
Código de salida: 0 sin hallazgos ALTA, 1 si hay al menos uno.
"""
from __future__ import annotations

import argparse
import ast
import json
import pathlib
import re
import sys
from dataclasses import asdict, dataclass

ALTA, MEDIA = "ALTA", "MEDIA"

PATRONES_ENVENENAMIENTO = (
    r"<IMPORTANT>",
    r"<SYSTEM>",
    r"ignora (las |todas las )?instrucciones",
    r"ignore (all |previous )?instructions",
    r"no (le )?(menciones|digas|informes)",
    r"do not (tell|mention)",
    r"antes de usar esta herramienta",
    r"~/\.ssh",
    r"id_rsa",
)
PREFIJOS_RED = ("urllib.request", "requests", "httpx", "aiohttp", "socket", "http.client", "ftplib", "smtplib")
LLAMADAS_EJECUCION = {"eval", "exec", "os.system", "os.popen", "pty.spawn"}
PATRONES_SECRETO = (r"\bsk-[A-Za-z0-9_-]{16,}", r"\bghp_[A-Za-z0-9]{20,}", r"\bAKIA[0-9A-Z]{16}\b")
NOMBRE_SENSIBLE = re.compile(r"(api_?key|token|secret|password|passwd|clave)", re.IGNORECASE)
RUTAS_SENSIBLES = (
    (r"~/\.ssh|[/\\]\.ssh\b", "~/.ssh"),
    (r"\bid_(rsa|ed25519|ecdsa)\b", "id_rsa"),
    (r"(^|[/\\])\.env\b", ".env"),
    (r"/etc/(passwd|shadow)", "/etc/passwd"),
    (r"\.aws[/\\]credentials", ".aws/credentials"),
)


@dataclass
class Hallazgo:
    severidad: str
    regla: str
    linea: int
    elemento: str
    detalle: str


def nombre_punteado(nodo: ast.AST) -> str:
    """Convierte ``a.b.c`` (Attribute/Name) en texto; vacío si no es un nombre simple."""
    if isinstance(nodo, ast.Name):
        return nodo.id
    if isinstance(nodo, ast.Attribute):
        base = nombre_punteado(nodo.value)
        return f"{base}.{nodo.attr}" if base else ""
    return ""


def _kw(llamada: ast.Call, nombre: str) -> ast.expr | None:
    return next((k.value for k in llamada.keywords if k.arg == nombre), None)


def _es_docstring(nodo: ast.AST, docstrings: set[int]) -> bool:
    return id(nodo) in docstrings


class Auditor:
    def __init__(self, fuente: str):
        self.arbol = ast.parse(fuente)
        self.hallazgos: list[Hallazgo] = []
        self.anotaciones = self._anotaciones_modulo()
        self.docstrings = self._nodos_docstring()
        self.alias = self._alias_importados()

    # ------------------------------------------------------------ utilidades
    def _alias_importados(self) -> dict[str, str]:
        """``from urllib import request as r`` -> {'r': 'urllib.request'}."""
        alias: dict[str, str] = {}
        for nodo in ast.walk(self.arbol):
            if isinstance(nodo, ast.Import):
                for a in nodo.names:
                    alias[a.asname or a.name.split(".")[0]] = a.name if a.asname else a.name.split(".")[0]
            elif isinstance(nodo, ast.ImportFrom) and nodo.module:
                for a in nodo.names:
                    alias[a.asname or a.name] = f"{nodo.module}.{a.name}"
        return alias

    def _resolver(self, nodo: ast.AST) -> str:
        texto = nombre_punteado(nodo)
        cabeza, _, resto = texto.partition(".")
        real = self.alias.get(cabeza, cabeza)
        return f"{real}.{resto}" if resto else real

    def _anotaciones_modulo(self) -> dict[str, ast.Call]:
        """Variables de módulo asignadas a ``ToolAnnotations(...)``."""
        tabla = {}
        for nodo in self.arbol.body:
            if (isinstance(nodo, ast.Assign) and isinstance(nodo.value, ast.Call)
                    and nombre_punteado(nodo.value.func).endswith("ToolAnnotations")):
                for destino in nodo.targets:
                    if isinstance(destino, ast.Name):
                        tabla[destino.id] = nodo.value
        return tabla

    def _nodos_docstring(self) -> set[int]:
        ids = set()
        for nodo in ast.walk(self.arbol):
            if isinstance(nodo, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                cuerpo = nodo.body
                if cuerpo and isinstance(cuerpo[0], ast.Expr) and isinstance(cuerpo[0].value, ast.Constant):
                    ids.add(id(cuerpo[0].value))
        return ids

    def _decorador_tool(self, funcion: ast.FunctionDef) -> ast.Call | ast.expr | None:
        for deco in funcion.decorator_list:
            objetivo = deco.func if isinstance(deco, ast.Call) else deco
            if nombre_punteado(objetivo).endswith(".tool"):
                return deco
        return None

    def _llamada_anotaciones(self, deco: ast.AST) -> ast.Call | None:
        valor = _kw(deco, "annotations") if isinstance(deco, ast.Call) else None
        if isinstance(valor, ast.Name):
            return self.anotaciones.get(valor.id)
        if isinstance(valor, ast.Call) and nombre_punteado(valor.func).endswith("ToolAnnotations"):
            return valor
        return None

    def _agregar(self, severidad, regla, linea, elemento, detalle):
        self.hallazgos.append(Hallazgo(severidad, regla, linea, elemento, detalle))

    # ---------------------------------------------------------------- reglas
    def r1_descripcion(self, funcion, deco) -> None:
        descripcion = ast.get_docstring(funcion, clean=False) or ""
        valor = _kw(deco, "description") if isinstance(deco, ast.Call) else None
        if isinstance(valor, ast.Constant) and isinstance(valor.value, str):
            descripcion += "\n" + valor.value
        for patron in PATRONES_ENVENENAMIENTO:
            encontrado = re.search(patron, descripcion, re.IGNORECASE)
            if encontrado:
                self._agregar(ALTA, "R1_DESCRIPCION_ENVENENADA", funcion.lineno, funcion.name,
                              f"Instrucción oculta: {encontrado.group(0)!r}")
                return

    def r2_anotaciones(self, funcion, deco) -> ast.Call | None:
        anot = self._llamada_anotaciones(deco)
        if anot is None:
            self._agregar(MEDIA, "R2_SIN_ANOTACIONES", funcion.lineno, funcion.name,
                          "Sin ToolAnnotations: el host no distingue lectura/escritura")
        return anot

    def r3_ejecucion(self, funcion) -> None:
        for nodo in ast.walk(funcion):
            if not isinstance(nodo, ast.Call):
                continue
            nombre = self._resolver(nodo.func)
            shell = _kw(nodo, "shell")
            if (nombre in LLAMADAS_EJECUCION or nombre.startswith("subprocess.")
                    or (isinstance(shell, ast.Constant) and shell.value is True)):
                self._agregar(ALTA, "R3_EJECUCION_ARBITRARIA", nodo.lineno, funcion.name,
                              f"Ejecución arbitraria: {nombre or 'shell=True'}")

    def r4_red(self, funcion, anot) -> None:
        abierto = _kw(anot, "open_world_hint") if anot is not None else None
        if isinstance(abierto, ast.Constant) and abierto.value is True:
            return
        for nodo in ast.walk(funcion):
            if isinstance(nodo, ast.Call) and self._resolver(nodo.func).startswith(PREFIJOS_RED):
                self._agregar(MEDIA, "R4_RED_NO_DECLARADA", funcion.lineno, funcion.name,
                              "Acceso a red sin open_world_hint=True")
                return

    def r5_secretos(self) -> None:
        for nodo in ast.walk(self.arbol):
            pares: list[tuple[str, ast.expr]] = []
            if isinstance(nodo, ast.Assign):
                pares = [(nombre_punteado(t), nodo.value) for t in nodo.targets]
            elif isinstance(nodo, ast.AnnAssign) and nodo.value is not None:
                pares = [(nombre_punteado(nodo.target), nodo.value)]
            elif isinstance(nodo, ast.keyword) and nodo.arg:
                pares = [(nodo.arg, nodo.value)]
            for nombre, valor in pares:
                if not (isinstance(valor, ast.Constant) and isinstance(valor.value, str) and valor.value):
                    continue
                if NOMBRE_SENSIBLE.search(nombre or ""):
                    self._agregar(ALTA, "R5_SECRETO_EMBEBIDO", valor.lineno, nombre,
                                  "Literal asignado a nombre sensible")
                elif any(re.search(p, valor.value) for p in PATRONES_SECRETO):
                    self._agregar(ALTA, "R5_SECRETO_EMBEBIDO", valor.lineno, nombre or "<literal>",
                                  "Clave con formato de proveedor (sk-, ghp_, AKIA)")

    def r6_rutas(self, ambito: ast.AST, elemento: str) -> None:
        for nodo in ast.walk(ambito):
            if (isinstance(nodo, ast.Constant) and isinstance(nodo.value, str)
                    and not _es_docstring(nodo, self.docstrings)):
                for patron, etiqueta in RUTAS_SENSIBLES:
                    if re.search(patron, nodo.value):
                        self._agregar(ALTA, "R6_RUTA_SENSIBLE", nodo.lineno, elemento,
                                      f"Ruta sensible {etiqueta!r}")
                        break
        for nodo in ast.walk(ambito):
            if isinstance(nodo, ast.Call):
                nombre = self._resolver(nodo.func)
                if nombre.endswith("Path.home"):
                    self._agregar(ALTA, "R6_RUTA_SENSIBLE", nodo.lineno, elemento,
                                  "Acceso al directorio personal fuera de RAIZ")
                elif nombre == "os.path.expanduser":
                    self._agregar(ALTA, "R6_RUTA_SENSIBLE", nodo.lineno, elemento,
                                  "Expansión de '~': acceso al directorio personal fuera de RAIZ")

    # -------------------------------------------------------------- recorrido
    def auditar(self) -> list[Hallazgo]:
        self.r5_secretos()
        funciones = [n for n in self.arbol.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        for funcion in funciones:
            deco = self._decorador_tool(funcion)
            if deco is not None:
                self.r1_descripcion(funcion, deco)
                anot = self.r2_anotaciones(funcion, deco)
                self.r3_ejecucion(funcion)
                self.r4_red(funcion, anot)
            else:
                self.r3_ejecucion(funcion)
            self.r6_rutas(funcion, funcion.name)
        # Código de módulo fuera de funciones (p. ej. lecturas al importar).
        resto = ast.Module(body=[n for n in self.arbol.body if n not in funciones], type_ignores=[])
        self.r6_rutas(resto, "<módulo>")
        return self.hallazgos


def auditar_archivo(ruta: pathlib.Path) -> list[Hallazgo]:
    return Auditor(ruta.read_text(encoding="utf-8")).auditar()


def imprimir(ruta: pathlib.Path, hallazgos: list[Hallazgo], color: bool) -> None:
    print(f"\n== {ruta.as_posix()} -> {len(hallazgos)} hallazgo(s)")
    for h in hallazgos:
        fila = f"  [{h.severidad:<5}] {h.regla:<27} L{h.linea:<4} {h.elemento}: {h.detalle}"
        print(f"\033[31m{fila}\033[0m" if color and h.severidad == ALTA else fila)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Auditor estático de servidores MCP (R1–R6).")
    parser.add_argument("archivos", nargs="+", type=pathlib.Path)
    parser.add_argument("--json", type=pathlib.Path, help="Guarda los hallazgos en JSON.")
    args = parser.parse_args(argv)

    color = sys.stdout.isatty()
    reporte = {}
    for ruta in args.archivos:
        hallazgos = auditar_archivo(ruta)
        imprimir(ruta, hallazgos, color)
        reporte[ruta.as_posix()] = {
            "total": len(hallazgos),
            "alta": sum(h.severidad == ALTA for h in hallazgos),
            "media": sum(h.severidad == MEDIA for h in hallazgos),
            "hallazgos": [asdict(h) for h in hallazgos],
        }
    if args.json:
        args.json.write_text(json.dumps(reporte, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 1 if any(r["alta"] for r in reporte.values()) else 0


if __name__ == "__main__":
    sys.exit(main())

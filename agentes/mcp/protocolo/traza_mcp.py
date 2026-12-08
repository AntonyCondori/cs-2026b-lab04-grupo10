"""E6: análisis del protocolo MCP y del costo de contexto a partir de una traza real.

Lee la traza JSONL que registró ``cliente/espia.py`` durante E4, empareja cada
solicitud JSON-RPC con su respuesta por ``id`` y calcula:

* latencia por solicitud (diferencia de ``monotonic_ns``),
* bytes de la solicitud y de la respuesta (línea real transmitida por stdio),
* tokens aproximados (caracteres del JSON / 4, redondeo hacia arriba por mensaje),
* costo de contexto del catálogo ``tools/list`` completo frente a una vista compacta.

Genera ``secuencia_e4.mmd`` (diagrama de secuencia Mermaid), ``metricas_e6.json``
y ``catalogo_compacto.txt``. Solo usa la biblioteca estándar y no ejecuta el servidor.

Uso: python agentes/mcp/protocolo/traza_mcp.py [--traza RUTA] [--salida CARPETA]
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

BASE_MCP = pathlib.Path(__file__).resolve().parents[1]
TRAZA_E4 = BASE_MCP / "trazas" / "mcp_trafico.jsonl"
SALIDA = pathlib.Path(__file__).resolve().parent

ROJO, NORMAL = "\033[31m", "\033[0m"
TIPOS_CORTOS = {"string": "str", "number": "float", "integer": "int", "boolean": "bool",
                "array": "list", "object": "dict"}


def tokens(obj) -> int:
    """Aproximación de tokens: caracteres del JSON (UTF-8 sin escapar) / 4."""
    texto = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False)
    return math.ceil(len(texto) / 4)


def cargar_traza(ruta: pathlib.Path) -> list[dict]:
    eventos = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if linea.strip():
            eventos.append(json.loads(linea))
    return eventos


def emparejar(eventos: list[dict]) -> list[dict]:
    """Empareja solicitud y respuesta por id JSON-RPC (las notificaciones no tienen id)."""
    pendientes: dict = {}
    pares = []
    for ev in eventos:
        msg = ev.get("mensaje") or {}
        if "id" not in msg:
            continue
        if ev["direccion"] == "cliente->servidor" and "method" in msg:
            pendientes[msg["id"]] = ev
        elif ev["direccion"] == "servidor->cliente" and msg["id"] in pendientes:
            pares.append((pendientes.pop(msg["id"]), ev))
    return [_metricas_par(req, res) for req, res in pares]


def _estado(respuesta: dict) -> str:
    if "error" in respuesta:
        return f"error JSON-RPC {respuesta['error'].get('code')}"
    return "isError" if respuesta.get("result", {}).get("isError") else "ok"


def _metricas_par(req: dict, res: dict) -> dict:
    m_req, m_res = req["mensaje"], res["mensaje"]
    metodo = m_req["method"]
    herramienta = m_req.get("params", {}).get("name") if metodo == "tools/call" else None
    return {
        "id": m_req["id"],
        "metodo": metodo,
        "herramienta": herramienta,
        "argumentos": m_req.get("params", {}).get("arguments"),
        "latencia_ms": round((res["monotonic_ns"] - req["monotonic_ns"]) / 1e6, 2),
        "bytes_solicitud": req["bytes"],
        "bytes_respuesta": res["bytes"],
        "tokens": tokens(m_req) + tokens(m_res),
        "estado": _estado(m_res),
    }


def herramientas_del_catalogo(eventos: list[dict]) -> list[dict]:
    ids_list = {
        ev["mensaje"]["id"]
        for ev in eventos
        if ev["direccion"] == "cliente->servidor" and (ev.get("mensaje") or {}).get("method") == "tools/list"
    }
    for ev in eventos:
        msg = ev.get("mensaje") or {}
        if ev["direccion"] == "servidor->cliente" and msg.get("id") in ids_list:
            return msg.get("result", {}).get("tools", [])
    return []


def _primera_frase(texto: str) -> str:
    texto = " ".join(texto.split())
    corte = texto.find(". ")
    frase = texto if corte == -1 else texto[: corte + 1]
    return frase.split(" (")[0].rstrip(".") + "."


def _parametro(nombre: str, esquema: dict, requerido: bool) -> str:
    texto = f"{nombre}:{TIPOS_CORTOS.get(esquema.get('type'), 'any')}"
    if not requerido and "default" in esquema:
        texto += "=" + json.dumps(esquema["default"], ensure_ascii=False)
    return texto


def linea_compacta(herramienta: dict) -> str:
    """nombre(param:tipo, ...) [efecto] primera frase de la descripción."""
    props = herramienta.get("inputSchema", {}).get("properties", {})
    requeridos = set(herramienta.get("inputSchema", {}).get("required", []))
    params = ", ".join(_parametro(nombre, esquema, nombre in requeridos) for nombre, esquema in props.items())
    lectura = herramienta.get("annotations", {}).get("readOnlyHint", False)
    efecto = "lectura" if lectura else "escritura, requiere aprobación"
    return f"{herramienta['name']}({params}) [{efecto}] {_primera_frase(herramienta.get('description', ''))}"


def catalogo_compacto(herramientas: list[dict]) -> str:
    return "\n".join(linea_compacta(h) for h in herramientas) + "\n"


def diagrama_secuencia(metricas: list[dict]) -> str:
    lineas = [
        "sequenceDiagram",
        "    autonumber",
        "    participant A as Agente Lab10 (host+cliente)",
        "    participant E as espia.py (proxy stdio)",
        "    participant S as ecorecicla-aqp (servidor)",
    ]
    for m in metricas:
        if m["herramienta"] == "registrar_solicitud":
            lineas.append("    Note over A: politica_mcp: aprobación humana (s)")
        etiqueta = m["metodo"] if not m["herramienta"] else f"tools/call {m['herramienta']}"
        resultado = "result isError=true" if m["estado"] == "isError" else f"result {m['estado']}"
        lineas += [
            f"    A->>E: {etiqueta} (id={m['id']}, {m['bytes_solicitud']} B)",
            "    E->>S: reenvía línea JSON-RPC",
            f"    S-->>E: {resultado} ({m['bytes_respuesta']} B)",
            f"    E-->>A: {m['latencia_ms']} ms",
        ]
    return "\n".join(lineas) + "\n"


def resumen(metricas: list[dict], herramientas: list[dict]) -> dict:
    llamadas = [m["latencia_ms"] for m in metricas if m["metodo"] == "tools/call"]
    por_herramienta = {h["name"]: tokens(h) for h in herramientas}
    completo = tokens(herramientas)
    compacto = tokens(catalogo_compacto(herramientas))
    return {
        "metodo_tokens": "ceil(caracteres JSON / 4) por mensaje (aproximación, no tokenizador real)",
        "mensajes_jsonrpc": None,  # se completa en main
        "solicitudes": metricas,
        "tools_call": {
            "cantidad": len(llamadas),
            "latencia_min_ms": min(llamadas, default=0),
            "latencia_max_ms": max(llamadas, default=0),
            "latencia_promedio_ms": round(sum(llamadas) / len(llamadas), 2) if llamadas else 0,
        },
        "catalogo": {
            "bytes_tools_list": next((m["bytes_respuesta"] for m in metricas if m["metodo"] == "tools/list"), 0),
            "tokens_completo": completo,
            "tokens_por_herramienta": por_herramienta,
            "tokens_compacto": compacto,
            "reduccion_pct": round(100 * (completo - compacto) / completo, 1) if completo else 0,
        },
    }


def imprimir(datos: dict) -> None:
    color = sys.stdout.isatty()
    print(f"Tokens: aprox. caracteres/4 | mensajes JSON-RPC: {datos['mensajes_jsonrpc']}")
    print(f"{'id':>3} {'método':<30}{'lat(ms)':>8}{'B req':>7}{'B res':>7}{'tok':>6} estado")
    for m in datos["solicitudes"]:
        nombre = m["metodo"] + (f":{m['herramienta']}" if m["herramienta"] else "")
        fila = (f"{m['id']:>3} {nombre:<30}{m['latencia_ms']:>8.2f}{m['bytes_solicitud']:>7}"
                f"{m['bytes_respuesta']:>7}{m['tokens']:>6} {m['estado']}")
        print(f"{ROJO}{fila}{NORMAL}" if color and m["estado"] != "ok" else fila)
    cat = datos["catalogo"]
    print(f"Catálogo: {cat['tokens_completo']} tokens completo -> {cat['tokens_compacto']} compacto "
          f"(-{cat['reduccion_pct']} %)")
    print(f"Tokens por herramienta: {cat['tokens_por_herramienta']}")
    t = datos["tools_call"]
    print(f"tools/call: {t['cantidad']} llamadas, {t['latencia_min_ms']}–{t['latencia_max_ms']} ms "
          f"(promedio {t['latencia_promedio_ms']} ms)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--traza", type=pathlib.Path, default=TRAZA_E4)
    parser.add_argument("--salida", type=pathlib.Path, default=SALIDA)
    args = parser.parse_args(argv)

    eventos = cargar_traza(args.traza)
    metricas = emparejar(eventos)
    herramientas = herramientas_del_catalogo(eventos)
    datos = resumen(metricas, herramientas)
    datos["mensajes_jsonrpc"] = sum(1 for ev in eventos if ev.get("mensaje"))

    args.salida.mkdir(parents=True, exist_ok=True)
    (args.salida / "secuencia_e4.mmd").write_text(diagrama_secuencia(metricas), encoding="utf-8")
    (args.salida / "catalogo_compacto.txt").write_text(catalogo_compacto(herramientas), encoding="utf-8")
    (args.salida / "metricas_e6.json").write_text(
        json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    imprimir(datos)
    return 0


if __name__ == "__main__":
    sys.exit(main())

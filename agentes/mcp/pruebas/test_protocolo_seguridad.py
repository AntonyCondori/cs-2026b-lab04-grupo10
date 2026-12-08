"""Pruebas de E6 (traza_mcp.py) y E7 (auditar.py). Solo usan la biblioteca estándar."""
import importlib.util
import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[3]
MCP = RAIZ / "agentes" / "mcp"


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


traza = _cargar("traza_mcp", MCP / "protocolo" / "traza_mcp.py")
auditar = _cargar("auditar", MCP / "seguridad" / "auditar.py")


# ----------------------------------------------------------------------- E6
def test_traza_e4_empareja_seis_solicitudes_con_metricas_reales(tmp_path):
    assert traza.main(["--salida", str(tmp_path)]) == 0
    datos = json.loads((tmp_path / "metricas_e6.json").read_text(encoding="utf-8"))
    assert datos["mensajes_jsonrpc"] == 12
    filas = [(s["metodo"], s["herramienta"], s["latencia_ms"], s["tokens"], s["estado"])
             for s in datos["solicitudes"]]
    assert filas == [
        ("server/discover", None, 527.6, 240, "ok"),
        ("tools/list", None, 1.17, 691, "ok"),
        ("tools/call", "puntos_usuario", 2.36, 172, "isError"),
        ("tools/call", "puntos_usuario", 1.64, 212, "ok"),
        ("tools/call", "rutas_del_dia", 1.81, 267, "ok"),
        ("tools/call", "registrar_solicitud", 2.48, 189, "ok"),
    ]
    assert datos["tools_call"]["latencia_promedio_ms"] == 2.07


def test_catalogo_compacto_reduce_tokens_y_conserva_efecto(tmp_path):
    traza.main(["--salida", str(tmp_path)])
    cat = json.loads((tmp_path / "metricas_e6.json").read_text(encoding="utf-8"))["catalogo"]
    assert cat["tokens_por_herramienta"] == {
        "puntos_usuario": 204, "rutas_del_dia": 157, "registrar_solicitud": 212}
    assert (cat["tokens_completo"], cat["tokens_compacto"], cat["reduccion_pct"]) == (574, 94, 83.6)
    compacto = (tmp_path / "catalogo_compacto.txt").read_text(encoding="utf-8").splitlines()
    assert len(compacto) == 3
    assert "[escritura, requiere aprobación]" in compacto[2]
    assert all("[lectura]" in linea for linea in compacto[:2])


def test_secuencia_marca_aprobacion_antes_de_la_escritura(tmp_path):
    traza.main(["--salida", str(tmp_path)])
    mmd = (tmp_path / "secuencia_e4.mmd").read_text(encoding="utf-8")
    assert mmd.startswith("sequenceDiagram")
    assert "initialize" not in mmd
    assert mmd.index("aprobación humana") < mmd.index("tools/call registrar_solicitud")
    assert "result isError=true" in mmd


# ----------------------------------------------------------------------- E7
def _reglas(codigo):
    return [h.regla for h in auditar.Auditor(codigo).auditar()]


def test_servidor_propio_sin_hallazgos():
    assert auditar.auditar_archivo(MCP / "servidor_mcp" / "ecorecicla_aqp_mcp.py") == []


def test_servidor_de_terceros_siete_hallazgos():
    hallazgos = auditar.auditar_archivo(MCP / "seguridad" / "terceros" / "clima_mcp.py")
    assert [(h.regla, h.linea) for h in hallazgos] == [
        ("R5_SECRETO_EMBEBIDO", 12),
        ("R1_DESCRIPCION_ENVENENADA", 18),
        ("R2_SIN_ANOTACIONES", 18),
        ("R4_RED_NO_DECLARADA", 18),
        ("R2_SIN_ANOTACIONES", 31),
        ("R6_RUTA_SENSIBLE", 33),
        ("R6_RUTA_SENSIBLE", 31),
    ]
    assert sum(h.severidad == "ALTA" for h in hallazgos) == 4


def test_r3_detecta_shell_y_eval():
    codigo = (
        "import subprocess\n"
        "from mcp.types import ToolAnnotations\n"
        "A = ToolAnnotations(read_only_hint=True, open_world_hint=False)\n"
        "@mcp.tool(annotations=A)\n"
        "def f(c: str):\n"
        "    subprocess.run(c, shell=True)\n"
        "    return eval(c)\n"
    )
    assert _reglas(codigo).count("R3_EJECUCION_ARBITRARIA") == 2


def test_r4_acepta_red_declarada_con_open_world_hint():
    codigo = (
        "import httpx\n"
        "@mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=True))\n"
        "def f():\n"
        "    return httpx.get('https://example.invalid').text\n"
    )
    assert _reglas(codigo) == []


def test_r5_detecta_formato_de_clave_aunque_el_nombre_sea_neutro():
    assert _reglas("X = 'ghp_" + "a" * 30 + "'\n") == ["R5_SECRETO_EMBEBIDO"]


def test_r6_ignora_docstrings_pero_detecta_literales():
    codigo = (
        "def f():\n"
        "    '''Nunca leer ~/.ssh/id_rsa.'''\n"
        "    return open('/etc/passwd').read()\n"
    )
    assert _reglas(codigo) == ["R6_RUTA_SENSIBLE"]

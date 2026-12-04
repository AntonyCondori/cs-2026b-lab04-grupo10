"""Host MCP mínimo: descubre las capacidades de ecorecicla_aqp_mcp y prueba cada primitiva.
Uso: python agentes/mcp/cliente/explorar.py"""
import asyncio
import json
import pathlib
import sys

from mcp import Client, StdioServerParameters
from mcp.types import Implementation

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_MCP = pathlib.Path(__file__).resolve().parents[1]
SERVIDOR = StdioServerParameters(
    command=sys.executable,
    args=[str(BASE_MCP / "servidor_mcp" / "ecorecicla_aqp_mcp.py")],
)


def texto(resultado) -> str:
    return " ".join(getattr(c, "text", "") for c in resultado.content)


async def main():
    async with Client(SERVIDOR, client_info=Implementation(name="explorador-ecorecicla", version="1.0")) as c:
        print(f"Servidor: {c.server_info.name} | protocolo {c.protocol_version}")

        herramientas = (await c.list_tools()).tools
        print("\nHERRAMIENTAS (las elige el modelo):")
        for h in herramientas:
            a = h.annotations
            tipo = "solo lectura" if a and a.read_only_hint else "ESCRITURA"
            print(f"  - {h.name}({', '.join(h.input_schema.get('properties', {}))})  [{tipo}]")

        print("\nRECURSOS (los elige la aplicación):")
        for r in (await c.list_resources()).resources:
            print(f"  - {r.uri}  {r.title}")
        for t in (await c.list_resource_templates()).resource_templates:
            print(f"  - {t.uri_template}  {t.title} (plantilla)")

        print("\nPROMPTS (los elige el usuario):")
        for p in (await c.list_prompts()).prompts:
            print(f"  - {p.name}({', '.join(a.name for a in p.arguments or [])})")

        print("\nPRUEBAS DE USO:")
        r = await c.call_tool("puntos_usuario", {"usuario_id": "V01"})
        print("  puntos_usuario(V01) ->", json.dumps(r.structured_content, ensure_ascii=False))

        r = await c.call_tool("rutas_del_dia", {"distrito": "Yanahuara"})
        print("  rutas_del_dia(Yanahuara) ->", json.dumps(r.structured_content or texto(r), ensure_ascii=False))

        r = await c.call_tool("puntos_usuario", {"usuario_id": "X99"})
        print("  puntos_usuario(X99) -> isError =", r.is_error, "|", texto(r))

        r = await c.read_resource("ecorecicla://materiales/puntos")
        print("  read_resource(materiales/puntos) ->", r.contents[0].text.splitlines()[0])

        r = await c.read_resource("ecorecicla://agents-md")
        print("  read_resource(agents-md) ->", r.contents[0].text.splitlines()[0])

        r = await c.read_resource("ecorecicla://adr/001")
        print("  read_resource(adr/001) ->", r.contents[0].text.splitlines()[0])

        r = await c.get_prompt("reporte_distrital", {"distrito": "Yanahuara"})
        print("  get_prompt(reporte_distrital) ->", r.messages[0].content.text.splitlines()[0], "...")


if __name__ == "__main__":
    asyncio.run(main())

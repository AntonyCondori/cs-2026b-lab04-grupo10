"""Contract tests over the real MCP stdio transport; writes use temporary storage."""
import json
import pathlib
import sys
from contextlib import asynccontextmanager

import pytest
from mcp import Client, StdioServerParameters
from mcp.types import Implementation

ROOT = pathlib.Path(__file__).resolve().parents[3]
SERVER = ROOT / 'agentes/mcp/servidor_mcp/ecorecicla_aqp_mcp.py'

@asynccontextmanager
async def connect(storage=None):
    if storage is None:
        args = [str(SERVER)]
    else:
        # Import the original server and redirect only its filesystem root.
        code = ('import runpy, pathlib, sys; '
                'ns=runpy.run_path(sys.argv[1]); '
                'ns["registrar_solicitud"].__globals__["RAIZ"]=pathlib.Path(sys.argv[2]); '
                'ns["mcp"].run()')
        args = ['-c', code, str(SERVER), str(storage)]
    params = StdioServerParameters(command=sys.executable, args=args)
    async with Client(params, client_info=Implementation(name='contratos-ecorecicla', version='1.0')) as c:
        yield c

pytestmark = pytest.mark.asyncio


def payload(r):
    assert not r.is_error, r
    if r.structured_content is not None:
        value = r.structured_content
        if isinstance(value, dict) and set(value) == {'result'}:
            return value['result']
        return value
    parts = [getattr(x, 'text', '') for x in r.content]
    if len(parts) == 1:
        return json.loads(parts[0])
    return [json.loads(x) for x in parts]


async def test_pc01_catalogo():
    async with connect() as client:
        tools = (await client.list_tools()).tools
        assert {t.name for t in tools} == {'puntos_usuario', 'rutas_del_dia', 'registrar_solicitud'}

async def test_pc02_escritura_unica():
    async with connect() as client:
        tools = (await client.list_tools()).tools
        assert all(t.annotations is not None for t in tools)
        assert [t.name for t in tools if t.annotations.read_only_hint is False] == ['registrar_solicitud']
        assert all(t.annotations.read_only_hint is True for t in tools if t.name != 'registrar_solicitud')
        write = next(t for t in tools if t.name == 'registrar_solicitud')
        assert write.annotations.destructive_hint is False
        assert write.annotations.idempotent_hint is False

async def test_pc03_entrada():
    async with connect() as client:
        tools = {t.name: t for t in (await client.list_tools()).tools}
        schema = tools['registrar_solicitud'].input_schema
        assert set(schema['required']) == {'usuario_id', 'distrito', 'material', 'peso_kg'}
        assert schema['properties']['peso_kg']['type'] == 'number'
        assert tools['puntos_usuario'].input_schema['properties']['usuario_id']['type'] == 'string'

async def test_pc04_salida():
    async with connect() as client:
        tool = next(t for t in (await client.list_tools()).tools if t.name == 'puntos_usuario')
        assert tool.output_schema
        assert {'usuario_id', 'nombre', 'distrito', 'puntos', 'nivel'} <= set(tool.output_schema['properties'])

async def test_pc05_usuario_valido():
    async with connect() as client:
        r = await client.call_tool('puntos_usuario', {'usuario_id': 'V01'})
        assert r.structured_content is not None
        data = payload(r)
        assert data['usuario_id'] == 'V01' and data['distrito'] == 'Yanahuara'
        assert isinstance(data['puntos'], int) and data['puntos'] >= 0
        assert data['nombre'] and data['nivel']

async def test_pc06_usuario_invalido():
    async with connect() as client:
        r = await client.call_tool('puntos_usuario', {'usuario_id': 'X99'})
        assert r.is_error is True
        assert 'VNN' in str(r.content)

async def test_pc07_filtro_distrito():
    async with connect() as client:
        rows = payload(await client.call_tool('rutas_del_dia', {'distrito': 'Yanahuara'}))
        assert rows and all(x['distrito'] == 'Yanahuara' for x in rows)

async def test_pc08_canceladas():
    async with connect() as client:
        rows = payload(await client.call_tool('rutas_del_dia', {}))
        assert 0 < len(rows) <= 20
        assert all(x['solicitud_id'] != 206 and str(x['estado']).upper() != 'CANCELADA' for x in rows)

async def test_pc09_distrito_invalido():
    async with connect() as client:
        assert (await client.call_tool('rutas_del_dia', {'distrito': 'Atlantida'})).is_error is True

BASE = {'usuario_id': 'V01', 'distrito': 'Yanahuara', 'material': 'PLASTICO', 'peso_kg': 2.0}

async def rejected(writer, **changes):
    c, root = writer
    r = await c.call_tool('registrar_solicitud', BASE | changes)
    assert r.is_error is True
    assert not list(root.rglob('SOL-*.md'))

async def test_pc10_material_invalido(tmp_path):
    async with connect(tmp_path) as c:
        writer = (c, tmp_path)
        await rejected(writer, material='METAL_NO_VALIDO')

async def test_pc11_peso_negativo(tmp_path):
    async with connect(tmp_path) as c:
        writer = (c, tmp_path)
        await rejected(writer, peso_kg=-1)

async def test_pc12_peso_excesivo(tmp_path):
    async with connect(tmp_path) as c:
        writer = (c, tmp_path)
        await rejected(writer, peso_kg=501)

async def test_pc13_registro_valido(tmp_path):
    async with connect(tmp_path) as c:
        writer = (c, tmp_path)
        c, root = writer
        folder = root / 'solicitudes'
        folder.mkdir()
        previous = folder / 'SOL-01.md'
        previous.write_text('registro previo', encoding='utf-8')
        r = await c.call_tool('registrar_solicitud', BASE)
        assert not r.is_error, r
        assert previous.read_text(encoding='utf-8') == 'registro previo'
        new = folder / 'SOL-02.md'
        assert new.is_file()
        assert 'V01' in new.read_text(encoding='utf-8')
        assert len(list(folder.glob('SOL-*.md'))) == 2

async def test_pc14_recurso_puntos():
    async with connect() as client:
        r = await client.read_resource('ecorecicla://materiales/puntos')
        assert all(x in r.contents[0].text for x in ('PLASTICO', 'VIDRIO', 'CARTON'))

async def test_pc15_adr():
    async with connect() as client:
        templates = (await client.list_resource_templates()).resource_templates
        assert any(str(t.uri_template) == 'ecorecicla://adr/{numero}' for t in templates)
        r = await client.read_resource('ecorecicla://adr/001')
        assert r.contents[0].text.strip()

async def test_pc16_prompt():
    async with connect() as client:
        assert any(p.name == 'reporte_distrital' for p in (await client.list_prompts()).prompts)
        r = await client.get_prompt('reporte_distrital', {'distrito': 'Yanahuara'})
        assert 'Yanahuara' in r.messages[0].content.text
        assert 'DATOS NO CONFIABLES' in r.messages[0].content.text

"""Adapter síncrono del agente Lab 10 hacia el cliente MCP asíncrono."""
import asyncio
import json
import sys
import threading
from concurrent.futures import Future
from pathlib import Path
from mcp import Client, StdioServerParameters
from mcp.types import Implementation

BASE = Path(__file__).resolve().parents[1]
PERMITIDAS = {'puntos_usuario', 'rutas_del_dia', 'registrar_solicitud'}
LECTURAS = {'puntos_usuario', 'rutas_del_dia'}


class HerramientasMCP:
    def __init__(self, traza):
        self.traza = Path(traza).resolve()
        self._inicio = Future()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        try:
            asyncio.run(self._sesion())
        except BaseException as exc:
            if not self._inicio.done():
                self._inicio.set_exception(exc)
            else:
                self._error = exc

    async def _sesion(self):
        self._loop = asyncio.get_running_loop()
        self._cola = asyncio.Queue()
        params = StdioServerParameters(command=sys.executable, args=[
            str(BASE / 'cliente/espia.py'), '--traza', str(self.traza), '--',
            sys.executable, str(BASE / 'servidor_mcp/ecorecicla_aqp_mcp.py')])
        # El contexto se abre y se cierra dentro de la misma tarea asyncio.
        async with Client(params, client_info=Implementation(name='agente-lab10', version='1.1')) as cliente:
            self.protocolo = str(cliente.protocol_version)
            self._tools = {t.name: t for t in (await cliente.list_tools()).tools if t.name in PERMITIDAS}
            if set(self._tools) != PERMITIDAS:
                raise RuntimeError('Catálogo MCP incompleto')
            self._inicio.set_result(None)
            while True:
                nombre, args, futuro = await self._cola.get()
                if nombre is None:
                    break
                try:
                    r = await cliente.call_tool(nombre, args)
                    cuerpo = json.dumps(r.structured_content, ensure_ascii=False) if r.structured_content is not None else ' '.join(getattr(c, 'text', '') for c in r.content)
                    futuro.set_result(('ERROR: ' if r.is_error else '') + cuerpo)
                except Exception as exc:
                    futuro.set_exception(exc)

    def __enter__(self):
        self._thread.start()
        self._inicio.result(timeout=30)
        return self

    def __exit__(self, *exc):
        if self._thread.is_alive():
            self._loop.call_soon_threadsafe(self._cola.put_nowait, (None, None, None))
            self._thread.join(timeout=30)
        if self._thread.is_alive():
            raise RuntimeError('No se pudo cerrar el cliente MCP')
        if getattr(self, '_error', None):
            raise self._error

    def catalogo(self):
        return {n: f'{t.description or ""} Parámetros: {json.dumps(t.input_schema, ensure_ascii=False)}' for n, t in sorted(self._tools.items())}

    def herramientas_de_escritura(self):
        return {n for n, t in self._tools.items() if n not in LECTURAS or not (t.annotations and t.annotations.read_only_hint is True)}

    def __getattr__(self, nombre):
        if nombre.startswith('_') or nombre not in self.__dict__.get('_tools', {}):
            raise AttributeError(nombre)
        def invocar(**args):
            futuro = Future()
            self._loop.call_soon_threadsafe(self._cola.put_nowait, (nombre, args, futuro))
            return futuro.result(timeout=30)
        return invocar

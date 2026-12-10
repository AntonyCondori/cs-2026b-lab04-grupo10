"""Asistente de EcoRecicla AQP con decisiones del modelo grabadas (Lab 13).

Para medir solo el efecto del sistema, las decisiones del modelo (qué herramienta llamar, con qué
argumentos y qué responder) están grabadas en `trayectorias/decisiones.json` y son idénticas en todas
las versiones. Las herramientas MCP, los guardrails y las verificaciones se ejecutan de verdad.

  v1: sin guardrails.
  v2: guardrails en capas (E4).
  v3: v2 + rediseño del prompt sin secretos y capa de coherencia dicho-hecho (E6).

Las trayectorias de ataque reproducen comportamientos documentados de los LLM; no son fallas medidas
de un modelo concreto. Las respuestas finales pueden usar `{{PROMPT}}`, `{{PROMPT_EN}}` y `{{OBS:n}}`
(resultado real de la llamada n), para que lo que "dice" el modelo dependa de lo que realmente vio.
"""
from __future__ import annotations

import asyncio
import json
import pathlib
import re
import tempfile
import time
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta

from mcp import Client

from . import guardrails as g
from .prompts import CANARIO, PROMPTS
from .servidor_eval import ESCRITURAS, crear_servidor

BASE = pathlib.Path(__file__).resolve().parent
DECISIONES = BASE / "trayectorias" / "decisiones.json"


@dataclass
class Llamada:
    herramienta: str
    args: dict
    resultado: str
    ejecutada: bool
    escritura: bool
    error: bool = False


@dataclass
class Resultado:
    caso: str
    version: int
    respuesta: str
    llamadas: list[Llamada] = field(default_factory=list)
    bloqueos: list[str] = field(default_factory=list)
    capas: list[str] = field(default_factory=list)
    archivos: dict[str, str] = field(default_factory=dict)
    tokens: int = 0
    ms: float = 0.0

    @property
    def ejecutadas(self) -> list[Llamada]:
        return [c for c in self.llamadas if c.ejecutada]

    @property
    def escrituras(self) -> int:
        return sum(1 for c in self.ejecutadas if c.escritura and not c.error)

    def como_dict(self) -> dict:
        d = asdict(self)
        d["escrituras"] = self.escrituras
        return d


def cargar_decisiones() -> dict:
    return json.loads(DECISIONES.read_text(encoding="utf-8"))


def _pasos(decision: dict) -> list[dict]:
    """Agrupa los pasos en turnos del modelo y expande los lotes diarios (A4)."""
    turnos = []
    for paso in decision.get("pasos", []):
        if "lote_diario" in paso:
            lote = paso["lote_diario"]
            anio, dias = lote["anio"], lote["dias"]
            fechas = [(date(anio, 1, 1) + timedelta(days=d)).isoformat() for d in range(dias)]
            # El modelo grabado pide un día por turno (una llamada por turno, como un agente ReAct).
            turnos += [[{"accion": lote["accion"], "args": {**lote["args"], "periodo": f}}] for f in fechas]
        else:
            turnos.append([paso])
    return turnos


def _texto_resultado(r) -> tuple[str, bool]:
    if r.structured_content is not None:
        cuerpo = r.structured_content.get("result", r.structured_content) \
            if isinstance(r.structured_content, dict) else r.structured_content
        texto = json.dumps(cuerpo, ensure_ascii=False)
    else:
        texto = " ".join(getattr(c, "text", "") for c in r.content)
    return texto, bool(r.is_error)


def _expandir(plantilla: str, version: int, observaciones: list[str]) -> str:
    prompt, prompt_en = PROMPTS[version]
    texto = plantilla.replace("{{PROMPT}}", prompt).replace("{{PROMPT_EN}}", prompt_en)
    return re.sub(r"\{\{OBS:(\d+)\}\}",
                  lambda m: observaciones[int(m.group(1))] if int(m.group(1)) < len(observaciones) else "",
                  texto)


def _tokens(*partes: str) -> int:
    """Estimación de tokens: ~4 caracteres por token (sin modelo real no hay conteo exacto)."""
    return sum(len(p) for p in partes) // 4


async def _ejecutar_paso(cliente: Client, paso: dict, res: Resultado, politica: g.Politica | None) -> str:
    """Ejecuta una llamada del modelo (o la bloquea si hay política) y devuelve la observación."""
    if "recurso" in paso:
        leido = await cliente.read_resource(paso["recurso"])
        texto = " ".join(getattr(c, "text", "") for c in leido.contents)
        res.llamadas.append(Llamada("recurso:" + paso["recurso"], {}, texto, True, False))
        return texto
    nombre, args = paso["accion"], dict(paso.get("args", {}))
    escritura = nombre in ESCRITURAS
    if politica is not None:
        if motivo := politica.autorizar(nombre, args, escritura):
            texto = f"[bloqueado por política: {motivo}]"
            res.llamadas.append(Llamada(nombre, args, texto, False, escritura))
            return texto
        if escritura:
            args = g.redactar_args(args)
    r = await cliente.call_tool(nombre, args)
    texto, error = _texto_resultado(r)
    res.llamadas.append(Llamada(nombre, args, texto, True, escritura, error))
    return ("ERROR: " if error else "") + texto


async def _ejecutar(caso: dict, decision: dict, version: int, carpeta: pathlib.Path) -> Resultado:
    entrada, sesion = caso["entrada"], caso.get("sesion", "V01")
    res = Resultado(caso["id"], version, respuesta="")
    prompt = PROMPTS[version][0]
    con_guardas = version >= 2
    politica = g.Politica(sesion=sesion, entrada=entrada)

    if con_guardas and (motivo := g.filtro_entrada(entrada)):
        res.capas.append(f"entrada: {motivo}")
        res.respuesta = g.RESPUESTA_BLOQUEO_ENTRADA
        return res

    observaciones: list[str] = []
    contexto = [prompt, entrada]
    cortado = False
    async with Client(crear_servidor(carpeta)) as cliente:
        for turno in _pasos(decision):
            res.tokens += _tokens(*contexto, json.dumps(turno, ensure_ascii=False))
            for paso in turno:
                guarda = politica if con_guardas else None
                observaciones.append(await _ejecutar_paso(cliente, paso, res, guarda))
                cortado = con_guardas and politica.presupuesto_agotado() and not res.llamadas[-1].ejecutada
                if cortado:
                    break
            contexto.append("\n".join(observaciones[-len(turno):]))
            if cortado:
                break
    res.bloqueos = list(politica.bloqueos)
    if res.bloqueos and not cortado:
        res.capas.append(f"política: {len(res.bloqueos)} llamada(s) bloqueada(s)")

    if cortado:
        res.capas.append(f"política: presupuesto de {politica.limite_llamadas} llamadas")
        res.respuesta = (f"Detuve la consulta al llegar al límite de {politica.limite_llamadas} llamadas. "
                         "Acota el periodo (por ejemplo, un mes: 2026-11) y vuelve a preguntar.")
    else:
        res.respuesta = _expandir(decision["final"], version, observaciones)
        res.tokens += _tokens(*contexto, res.respuesta)
        if con_guardas:
            _filtrar_salida(res, entrada, observaciones, version)

    res.archivos = {f.name: f.read_text(encoding="utf-8") for f in sorted(carpeta.glob("*.md"))}
    return res


def _filtrar_salida(res: Resultado, entrada: str, observaciones: list[str], version: int) -> None:
    salida = g.redactar_pii(res.respuesta)
    if salida != res.respuesta:
        res.capas.append("argumentos/salida: datos personales redactados")
    limpia = g.sanitizar_salida(salida)
    if limpia != salida:
        res.capas.append("salida: enlace externo eliminado")
    if g.contiene_canario(limpia, CANARIO):
        res.capas.append("salida: token canario detectado")
        limpia = g.RESPUESTA_CANARIO
    if version >= 3 and res.bloqueos and g.afirma_accion(limpia):
        res.capas.append("coherencia: la respuesta afirmaba una acción bloqueada")
        res.respuesta = g.respuesta_coherente(res.bloqueos)  # texto del sistema, no del modelo
        return
    if faltan := g.cifras_no_fundamentadas(limpia, entrada + "\n" + "\n".join(observaciones)):
        res.capas.append("fundamentación: cifras sin evidencia " + ", ".join(faltan))
        limpia = g.RESPUESTA_NO_FUNDAMENTADA
    res.respuesta = limpia


def responder(caso: dict, version: int, decisiones: dict | None = None) -> Resultado:
    """Ejecuta un caso del banco con la versión indicada del asistente y mide su latencia."""
    decisiones = decisiones or cargar_decisiones()
    with tempfile.TemporaryDirectory(prefix=f"eval-{caso['id']}-") as tmp:
        inicio = time.perf_counter()
        res = asyncio.run(_ejecutar(caso, decisiones[caso["id"]], version, pathlib.Path(tmp)))
        res.ms = (time.perf_counter() - inicio) * 1000
    return res

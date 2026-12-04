# Bitácora de asistencia de IA — Lab 11 (MCP)

Registro colaborativo de interacciones reales con asistentes de IA para el desarrollo del servidor MCP de EcoRecicla AQP (`agentes/mcp/`).

## Bloque de Antony (E1–E2)

| N.º | Procedencia / solicitud | Propuesta o acción registrada | Evidencia y resultado | Decisión del equipo / límite |
|---|---|---|---|---|
| 1 | Antony, E1: diseñar el catálogo MCP de EcoRecicla AQP (`diseno/catalogo-mcp.md`) | Separar primitivas según control: 3 herramientas para el modelo (`puntos_usuario`, `rutas_del_dia`, `registrar_solicitud`), 3 recursos para el host (`ecorecicla://materiales/puntos`, `ecorecicla://agents-md`, `ecorecicla://adr/{numero}`) y 1 prompt para el usuario (`reporte_distrital`), documentando `ToolAnnotations` y el mínimo privilegio de solo creación en `solicitudes/SOL-NN.md`. | `agentes/mcp/diseno/catalogo-mcp.md` y commit `E1: catálogo MCP`. Se especificaron parámetros, errores (`ToolError` / `ResourceError`) y `outputSchema` antes de implementar. | Aceptado: la única escritura queda acotada a archivos nuevos correlativos sin sobrescribir ni borrar registros, permitiendo al host exigir aprobación humana mediante `ToolAnnotations`. |
| 2 | Antony, E2: implementar `ecorecicla_aqp_mcp.py` y `cliente/explorar.py` reutilizando el dominio existente | Reutilizar `crear_servicio`, `SaldoVecinos`, `PublicadorEventos`, `seleccionar_para_ruta`, `calcular_puntos_distrito`, `Solicitud` y `DetalleResiduo` de `src/solicitudes/`. **Corrección realizada sobre el borrador inicial:** (a) se ajustó `RAIZ` de `parents[1]` (ejemplo AgroConecta) a `parents[3]` por la profundidad `agentes/mcp/servidor_mcp/`; (b) se añadió validación estricta en `ToolError` (descartando `bool` y no finitos en `peso_kg`) y verificación de ruta resuelta + `^\d{3}$` en `ResourceError` para `ecorecicla://adr/{numero}`; (c) se extrajeron `_validar_solicitud_entrada` y `_siguiente_archivo_solicitud` para bajar la complejidad de `registrar_solicitud` de C (12) a A (3) en Radon; (d) se definió salida `TypedDict` (`ResumenPuntosUsuario`) y respaldo controlado en `ecorecicla://agents-md` mientras `AGENTS.md` no exista en raíz. | `python agentes/mcp/cliente/explorar.py` ejecutado por `stdio` con protocolo `2026-07-28`: lista 3 herramientas (`solo lectura` vs `ESCRITURA`), 2 recursos + 1 plantilla y 1 prompt; `puntos_usuario(V01)` devuelve `structuredContent`, `puntos_usuario(X99)` devuelve `isError = True` con guía de formato e IDs, y `radon cc -s` mantiene todas las funciones en A/B. | Aceptado como base verificable para E3–E8; los datos de ciudadanos y rutas del día son sintéticos locales hasta conectar persistencia real y sin credenciales en el repositorio. |

---

## Bloque de Diego (E3–E5)

| N.º | Procedencia / solicitud | Propuesta o acción registrada | Evidencia y resultado | Decisión del equipo / límite |
|---|---|---|---|---|
<!-- Diego: agrega aquí tus Interacciones 3 y 4 -->

---

## Bloque de Daniel (E6–E8)

| N.º | Procedencia / solicitud | Propuesta o acción registrada | Evidencia y resultado | Decisión del equipo / límite |
|---|---|---|---|---|
<!-- Daniel: agrega aquí tus Interacciones 5 y 6 -->

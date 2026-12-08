# ADR-011: Exponer el dominio de EcoRecicla AQP mediante un servidor MCP

- Estado: aceptado para el Laboratorio 11.
- Alcance: integración del dominio con agentes y asistentes (agente Lab 10, VS Code/Copilot, Claude Code, MCP Inspector).
- Base: catálogo de E1, servidor de E2, contratos de E3, integración de E4–E5, análisis de E6 y auditoría de E7.

## Contexto

El agente del Lab 10 accedía al dominio con herramientas propias. Cada nuevo host (Copilot,
Claude Code, Inspector) habría necesitado otro adaptador: con N hosts y M capacidades,
N × M integraciones a mano. El dominio (`src/solicitudes/`) ya tiene la lógica de puntos,
rutas y validación, y no debe duplicarse. Exponer escrituras a un modelo exige mínimo
privilegio y aprobación humana, coherente con el rol de revisor del ADR-010.

## Decisión

1. **Un único servidor MCP** (`agentes/mcp/servidor_mcp/ecorecicla_aqp_mcp.py`), transporte
   **stdio**, especificación **2026-07-28** (sin `initialize`; cada solicitud lleva versión y
   capacidades en `_meta`). Reutiliza `src/solicitudes/` sin copiar reglas.
2. **Catálogo separado por quién controla cada primitiva**:
   - herramientas (modelo): `puntos_usuario`, `rutas_del_dia` (solo lectura) y `registrar_solicitud`;
   - recursos (aplicación): `ecorecicla://materiales/puntos`, `ecorecicla://agents-md`, `ecorecicla://adr/{numero}`;
   - prompt (usuario): `reporte_distrital`.
3. **Mínimo privilegio**: una sola escritura, de solo creación (`solicitudes/SOL-NN.md`, sin
   editar ni borrar), anotada con `ToolAnnotations(read_only_hint=False, destructive_hint=False)`.
   `politica_mcp.py` exige aprobación humana (s/n) antes de ejecutarla; las anotaciones son
   pistas, la garantía está en la lista blanca de la política y en la validación del servidor.
4. **Errores de herramienta con `isError: true`** (`ToolError`) y mensajes que indican el formato
   esperado, para que el agente se autocorrija (X99 → V01 en E4). Los errores JSON-RPC quedan
   para fallas de protocolo.
5. **Auditoría obligatoria** con `agentes/mcp/seguridad/auditar.py` (R1–R6) antes de registrar
   cualquier servidor en `.vscode/mcp.json`; un hallazgo ALTA bloquea el registro.
6. **Costo de contexto controlado**: tope de 20 rutas y catálogo compacto para el prompt del
   agente (574 → 94 tokens, E6).

## Alternativas consideradas

1. **Adaptadores a medida por host**: sin dependencia del SDK, pero N × M integraciones y
   lógica duplicada. Descartada.
2. **Servidor HTTP remoto (Streamable HTTP)**: la especificación sin sesión lo facilita, pero
   requiere autenticación, despliegue y aislamiento por distrito (ADR-008) que no caben en esta
   iteración. Postergada.
3. **CRUD completo de solicitudes** (editar, cancelar, borrar): más capacidad, pero introduce
   escrituras destructivas sobre datos de vecinos. Descartada; solo creación.
4. **Un servidor por capacidad**: aislamiento más fino, pero multiplica clientes en el host y
   catálogos en el contexto. Descartada.

## Consecuencias

Positivas:

- El mismo servidor se usó desde el agente Lab 10, MCP Inspector y Copilot sin reescribir lógica.
- 16 pruebas de contrato por stdio real (E3) y trazas JSON-RPC (E4, E6) hacen verificable el comportamiento.
- El transporte es despreciable (2,07 ms promedio por `tools/call`); el costo real es el contexto del catálogo.
- El servidor propio no tiene hallazgos de seguridad (E7).

Negativas:

- Los datos de vecinos, saldos y rutas son **sintéticos** y viven en memoria del servidor;
  falta conectar la persistencia PostgreSQL (ADR-002/007/008).
- **Limitaciones de Copilot** (E5): la sesión no expuso el prompt `reporte_distrital` y no
  completó `registrar_solicitud`, aunque ambos funcionan desde el agente y las pruebas.
- Las anotaciones dependen de la honestidad del servidor; para terceros se necesita auditoría
  y volver a auditar cuando cambie el catálogo.
- La aprobación humana añade espera en cada escritura.

## Evidencia

- `agentes/mcp/diseno/catalogo-mcp.md`, `agentes/mcp/servidor_mcp/ecorecicla_aqp_mcp.py`.
- `agentes/mcp/pruebas/test_servidor_mcp.py`, `agentes/mcp/pruebas/test_protocolo_seguridad.py`, `agentes/mcp/pruebas/inspector.md`.
- `agentes/mcp/trazas/mcp_trafico.jsonl`, `agentes/mcp/protocolo/` (E6).
- `agentes/mcp/seguridad/seguridad.md`, `agentes/mcp/seguridad/hallazgos.json` (E7).
- `agentes/mcp/bitacora-ia.md`.

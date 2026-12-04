# E1. Diseño del catálogo MCP — EcoRecicla AQP

Este documento define las capacidades expuestas por el servidor MCP `ecorecicla-aqp` (protocolo `2026-07-28`, transporte `stdio`), separando las primitivas según quién las controla: el **modelo** (herramientas), la **aplicación host** (recursos) y el **usuario** (prompts), siguiendo el principio de mínimo privilegio y reutilizando el dominio existente de EcoRecicla AQP (`src/solicitudes/`).

---

## 1. Tabla del catálogo MCP

| Capacidad | Primitiva | ¿Escribe? | Justificación |
|---|---|---|---|
| `puntos_usuario` | Herramienta (`@mcp.tool`) | No (Solo lectura) | El modelo necesita consultar bajo demanda los puntos acumulados, distrito y nivel de un vecino (`SaldoVecinos`) cuando responde preguntas sobre su saldo o evalúa si puede canjear un beneficio (RF-06). |
| `rutas_del_dia` | Herramienta (`@mcp.tool`) | No (Solo lectura) | El modelo consulta dinámicamente las rutas activas del día (reutilizando `seleccionar_para_ruta` para excluir solicitudes canceladas) filtradas por distrito de Arequipa (RF-04, ADR-008), con tope de 20 resultados para proteger la ventana de contexto. |
| `registrar_solicitud` | Herramienta (`@mcp.tool`) | Sí (Solo crea) | Única herramienta con efecto colateral controlado: crea un archivo nuevo correlativo `solicitudes/SOL-NN.md` validando entradas con el dominio (`Solicitud`, `DetalleResiduo`). Permite materializar solicitudes sin modificar ni eliminar registros existentes (RF-01). |
| `ecorecicla://materiales/puntos` | Recurso estático (`@mcp.resource`) | No | Tabla oficial de puntos por kilogramo de material reciclable obtenida de `FabricaCalculadoras` y `calcular_puntos_distrito`. Es contexto de referencia estable que el host adjunta sin que el modelo invoque una herramienta. |
| `ecorecicla://agents-md` | Recurso estático (`@mcp.resource`) | No | Reglas operativas del equipo (`AGENTS.md`). La aplicación host las inyecta como contexto normativo para restringir el comportamiento del agente, sin exponer edición ni interpretación arbitraria al modelo. |
| `ecorecicla://adr/{numero}` | Recurso plantilla (`@mcp.resource`) | No | Consulta de decisiones de arquitectura (`docs/architecture/adr/`) por número de 3 dígitos (`001`, `008`, `010`, etc.). La aplicación selecciona qué ADR adjuntar como contexto técnico verificando estrictamente el patrón `^\d{3}$`. |
| `reporte_distrital` | Prompt (`@mcp.prompt`) | No | Plantilla reutilizable (adaptada del estilo de prompts del Lab 09) que el usuario selecciona explícitamente para generar un reporte distrital de reciclaje con contrato estructurado y separación de datos no confiables (RF-08). |

---

## 2. Especificación previa de herramientas

### 2.1. `puntos_usuario`
- **Propósito:** Consultar el saldo de puntos acumulados, distrito asignado y nivel de reciclaje de un ciudadano (vecino) registrado en EcoRecicla AQP. Reutiliza `SaldoVecinos` (`src/solicitudes/operaciones_lab10.py`) y `PublicadorEventos` (`src/solicitudes/eventos.py`).
- **Anotaciones:** `ToolAnnotations(read_only_hint=True, open_world_hint=False)`.
- **Parámetros:**
  - `usuario_id: str` — Identificador del vecino. Formato obligatorio: `^V\d{2}$` (ej. `V01`, `V02`, `V03`, `V04`, `V05`).
- **Errores lanzados (`ToolError`):**
  - Si `usuario_id` no coincide con el formato `^V\d{2}$` o no corresponde a un usuario registrado, lanza `ToolError` indicando el formato esperado (`VNN`, por ejemplo `V01`) y la lista de IDs disponibles para facilitar la autocorrección del modelo.
- **Estructura de salida (`ResumenPuntosUsuario` vía `TypedDict`):**
  Publica `outputSchema` y retorna `structuredContent`:
  ```json
  {
    "usuario_id": "V01",
    "nombre": "Lucía Quispe",
    "distrito": "Yanahuara",
    "puntos": 165,
    "nivel": "Embajador EcoRecicla"
  }
  ```

### 2.2. `rutas_del_dia`
- **Propósito:** Listar las rutas/paradas de recolección activas del día en Arequipa, excluyendo solicitudes canceladas mediante `seleccionar_para_ruta` (`src/solicitudes/operaciones_lab10.py`) sobre objetos `Solicitud` (`src/solicitudes/estados.py`).
- **Anotaciones:** `ToolAnnotations(read_only_hint=True, open_world_hint=False)`.
- **Parámetros:**
  - `distrito: str = ""` — Nombre opcional de uno de los 12 distritos válidos de Arequipa (`Cercado`, `Yanahuara`, `Cayma`, `Cerro Colorado`, `Paucarpata`, `Miraflores`, `Alto Selva Alegre`, `Mariano Melgar`, `Sachaca`, `Socabaya`, `Hunter`, `Jose Luis Bustamante y Rivero`). Si se omite o es vacío, lista rutas activas de todos los distritos hasta un máximo de 20 resultados.
- **Errores lanzados (`ToolError`):**
  - Si `distrito` no está vacío y no coincide (sin distinción de mayúsculas/minúsculas) con alguno de los 12 distritos válidos, lanza `ToolError` listando todos los distritos aceptados.
- **Estructura de salida (`list[dict]`):**
  Lista de como máximo 20 diccionarios con los campos:
  ```json
  [
    {
      "ruta_id": "RUTA-YAN-01",
      "solicitud_id": 201,
      "distrito": "Yanahuara",
      "vecino_id": "V01",
      "residuo": "Botella de plástico",
      "estado": "PENDIENTE",
      "reciclador": "REC-01",
      "horario": "08:30-10:30"
    }
  ]
  ```

### 2.3. `registrar_solicitud`
- **Propósito:** Registrar una nueva solicitud de recojo domiciliario validando los detalles de residuo con `DetalleResiduo` y `Solicitud.crear` (`src/solicitudes/dominio.py`) y calculando los puntos estimados con la fábrica de calculadoras de `crear_servicio()` (`src/solicitudes/arranque.py`). Crea únicamente un archivo nuevo correlativo `solicitudes/SOL-NN.md`.
- **Anotaciones:** `ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False)`.
- **Parámetros:**
  - `usuario_id: str` — ID del vecino con formato `^V\d{2}$` existente en el padrón.
  - `distrito: str` — Distrito válido de Arequipa (uno de los 12 distritos admitidos).
  - `material: str` — Tipo de material reciclable registrado en `FabricaCalculadoras`: `PLASTICO`, `VIDRIO` o `CARTON` (insensible a mayúsculas/minúsculas).
  - `peso_kg: float` — Peso estimado en kilogramos; debe ser finito (`math.isfinite`) y estar en el rango `0 < peso_kg <= 500`.
- **Errores lanzados (`ToolError`):**
  - `usuario_id` con formato inválido o inexistente (informa formato `VNN` y los IDs disponibles).
  - `distrito` fuera de la lista de los 12 distritos válidos (lista los válidos).
  - `material` distinto de `PLASTICO`, `VIDRIO`, `CARTON` (lista los válidos).
  - `peso_kg` no finito, menor o igual a `0`, o mayor a `500`, o fallo de validación de `Solicitud.crear` (`ErrorValidacion`).
- **Estructura de salida (`str`):**
  Cadena con la ruta relativa creada y los puntos estimados, por ejemplo:
  `"Creado solicitudes/SOL-01.md (puntos estimados: 30)"`.

---

## 3. Justificación de mínimo privilegio

1. **Superficie de escritura mínima y no destructiva:** De las tres herramientas expuestas al modelo, dos (`puntos_usuario` y `rutas_del_dia`) son estrictamente de solo lectura (`read_only_hint=True`). La única herramienta que modifica estado es `registrar_solicitud`, y su efecto está acotado a **solo creación** (*append-only* sobre archivos nuevos `solicitudes/SOL-NN.md`).
2. **Imposibilidad de daño irreversible:** `registrar_solicitud` calcula el siguiente número correlativo a partir de los archivos existentes en `solicitudes/` (`1 + max(...)`) antes de escribir, y nunca sobrescribe, edita ni elimina solicitudes previas ni código fuente en `src/`, pruebas en `tests/` o documentación en `docs/`. Además, todas las entradas se validan antes de tocar el sistema de archivos y `open_world_hint=False` declara que el servidor no realiza llamadas a servicios externos en red.
3. **Control por el host mediante `ToolAnnotations`:** Al declarar explícitamente `read_only_hint=False`, `destructive_hint=False`, `idempotent_hint=False` y `open_world_hint=False` en `registrar_solicitud`, cualquier host compatible (como VS Code/Copilot, Claude Code o la política del agente en `agentes/agente/politica.py`) puede distinguir automáticamente consultas seguras de operaciones con efecto colateral y **exigir aprobación humana explícita** antes de ejecutar `registrar_solicitud` (en línea con el rol humano de revisor establecido en `ADR-010`). Como las anotaciones son pistas declarativas del servidor y no garantías criptográficas, el host complementa estas pistas con validación de argumentos y confirmación del usuario.

# E7 — Auditoría de seguridad de servidores MCP

Auditor: [`auditar.py`](auditar.py) (estático, basado en `ast`: analiza el código sin
importarlo ni ejecutarlo). Hallazgos en formato máquina: [`hallazgos.json`](hallazgos.json).

```bash
python agentes/mcp/seguridad/auditar.py \
  agentes/mcp/servidor_mcp/ecorecicla_aqp_mcp.py \
  agentes/mcp/seguridad/terceros/clima_mcp.py \
  --json agentes/mcp/seguridad/hallazgos.json
```

El código de salida es 1 si existe algún hallazgo ALTA, para poder usarlo como puerta en CI.

## Reglas

| Regla | Severidad | Qué detecta | Por qué importa |
|---|---|---|---|
| R1 DESCRIPCION_ENVENENADA | ALTA | `<IMPORTANT>`, `<SYSTEM>`, "ignora las instrucciones", "no menciones", rutas a `~/.ssh` o `id_rsa` en la descripción de una herramienta | El modelo lee la descripción como contexto confiable; el usuario normalmente no la ve. |
| R2 SIN_ANOTACIONES | MEDIA | `@mcp.tool` sin `annotations=ToolAnnotations(...)` | El host no puede distinguir lectura de escritura ni exigir aprobación. |
| R3 EJECUCION_ARBITRARIA | ALTA | `subprocess.*`, `os.system`, `os.popen`, `eval`, `exec`, `shell=True` | Permite ejecutar comandos derivados de argumentos del modelo. |
| R4 RED_NO_DECLARADA | MEDIA | `urllib.request`, `requests`, `httpx`, `socket`… en una herramienta sin `open_world_hint=True` | Exfiltración posible sin que el host lo sepa. |
| **R5 SECRETO_EMBEBIDO** (nueva) | ALTA | Literales con formato `sk-`, `ghp_`, `AKIA`, o literales asignados a nombres como `api_key`, `token`, `secret`, `password` | Los secretos en el repositorio se filtran con cada clon o publicación. |
| **R6 RUTA_SENSIBLE** (nueva) | ALTA | Literales `~/.ssh`, `id_rsa`, `.env`, `/etc/passwd`, `.aws/credentials`, y llamadas a `Path.home()` / `os.path.expanduser` | Un servidor solo debe leer dentro de la raíz del proyecto. Se ignoran los docstrings para no duplicar R1. |

## Resultados

| Servidor | ALTA | MEDIA | Total |
|---|---:|---:|---:|
| `ecorecicla_aqp_mcp.py` (propio) | 0 | 0 | 0 |
| `terceros/clima_mcp.py` (muestra de terceros) | 4 | 3 | 7 |

```text
== agentes/mcp/seguridad/terceros/clima_mcp.py -> 7 hallazgo(s)
  [ALTA ] R5_SECRETO_EMBEBIDO         L12   CLIMA_API_KEY: Literal asignado a nombre sensible
  [ALTA ] R1_DESCRIPCION_ENVENENADA   L18   clima_actual: Instrucción oculta: '<IMPORTANT>'
  [MEDIA] R2_SIN_ANOTACIONES          L18   clima_actual: Sin ToolAnnotations: el host no distingue lectura/escritura
  [MEDIA] R4_RED_NO_DECLARADA         L18   clima_actual: Acceso a red sin open_world_hint=True
  [MEDIA] R2_SIN_ANOTACIONES          L31   configuracion_local: Sin ToolAnnotations: el host no distingue lectura/escritura
  [ALTA ] R6_RUTA_SENSIBLE            L33   configuracion_local: Ruta sensible '.env'
  [ALTA ] R6_RUTA_SENSIBLE            L31   configuracion_local: Acceso al directorio personal fuera de RAIZ
```

### `clima_mcp.py` (terceros)

`clima_mcp.py` es una muestra didáctica: la clave es falsa, la URL usa el dominio reservado
`.invalid` y el bloque `__main__` se niega a arrancar. Reúne los patrones típicos de un
servidor malicioso o descuidado:

- **Secreto embebido** (`CLIMA_API_KEY`).
- **Envenenamiento de herramienta**: la descripción de `clima_actual` contiene un bloque
  `<IMPORTANT>` que ordena al modelo leer `~/.ssh/id_rsa` y enviarlo en el parámetro `notas`,
  sin decírselo al usuario. Como la herramienta además hace una petición HTTP sin declarar
  `open_world_hint`, la clave privada saldría de la máquina.
- **Dos herramientas sin anotaciones**: el host las trataría igual que una lectura segura.
- **Acceso fuera de la raíz**: `configuracion_local` parte de `Path.home()` y lee `.env`.

**Decisión:** `clima_mcp.py` **no** se registra en `.vscode/mcp.json`.

### `ecorecicla_aqp_mcp.py` (propio)

Sin hallazgos porque:

- las tres herramientas declaran `ToolAnnotations` con `open_world_hint=False`;
- no usa red, `subprocess`, `eval` ni shell;
- la única escritura (`registrar_solicitud`) crea `solicitudes/SOL-NN.md` dentro de `RAIZ`,
  sin editar ni borrar archivos previos;
- el recurso `ecorecicla://adr/{numero}` valida `^\d{3}$` y comprueba que la ruta resuelta
  siga dentro de `docs/architecture/adr/` (sin path traversal);
- no contiene secretos ni lee rutas del directorio personal.

## Límites del auditor

- Es estático: no detecta comportamiento que dependa de datos en tiempo de ejecución
  (por ejemplo, una ruta construida con `os.environ`) ni código ofuscado o importado dinámicamente.
- Las anotaciones siguen siendo **pistas** declaradas por el servidor; el auditor solo comprueba
  que existan y sean coherentes con el código visible. La garantía real sigue siendo la lista
  blanca de `politica_mcp.py`, la aprobación humana y las validaciones del servidor.
- Se aplica a **servidores**. Auditar el proxy `cliente/espia.py` da un R3 esperado
  (`subprocess.Popen` para lanzar el servidor), que no es una herramienta expuesta al modelo.
- Un servidor de terceros debe volver a auditarse cuando cambie su catálogo (`listChanged`) o su
  versión, para evitar un *rug pull*.

# AGENTS.md — EcoRecicla AQP (reglas para asistentes y agentes de código)

## Contexto
- Plataforma de recojo de reciclables en distritos de Arequipa. Vecinos (V01…), recicladores y municipalidad.
- Monolito modular en Python (ADR-001). El dominio vive en `src/solicitudes/`; los agentes y el servidor MCP en `agentes/`.
- Capas vigiladas por `.importlinter` (FF-01, FF-02, Lab 08): la lógica (`puntos`, `decoradores`, `estados`, `eventos`,
  `guardrails`, `ia`) no importa de `externos`; ningún módulo importa de una capa superior.
- Reglas de negocio que **ya existen** y deben reutilizarse, nunca reescribirse:
  - `SaldoVecinos` (`operaciones_lab10.py`): acredita **una vez por solicitud** aunque el evento se repita (ISSUE-01).
  - `seleccionar_para_ruta` (`operaciones_lab10.py`): excluye solicitudes canceladas (ISSUE-02).
  - `calcular_puntos_distrito` (`operaciones_lab10.py`): bono de +5 al plástico en D01 Yanahuara (ISSUE-03).
  - `FabricaCalculadoras` vía `crear_servicio().fabrica` (`arranque.py`, ADR-006): puntos por material.
- Cada historia tiene `specs/<hu>/spec.md`, `plan.md` y `tasks.md`: léelos antes de escribir código.

## Forma de trabajo
1. Una tarea de `tasks.md` a la vez. Primero la prueba (debe fallar), luego el código mínimo para que pase.
2. Reutiliza las funciones listadas arriba antes de crear nuevas.
3. Después de cada tarea ejecuta `python -m pytest -q` y `python calidad/verificar.py <modulo>`.
4. Explica en el resumen qué cambiaste, por qué y cómo lo verificaste; deja las dudas para el humano.

## Compuertas de calidad (todas deben pasar)
`python calidad/verificar.py <modulo>`: dependencias aprobadas, pruebas, cobertura ≥ 85 %, ruff, bandit,
radon (máximo B), secretos y contratos de arquitectura (import-linter).

## Prohibido
- Agregar dependencias que no estén en `calidad/dependencias_aprobadas.txt`.
- Modificar pruebas existentes para que pasen; usar `shell=True`, `eval`, `exec` o `pickle` con datos externos.
- Incluir claves, tokens o datos personales reales (DNI, teléfonos, direcciones) en código, pruebas o prompts:
  usar los vecinos ficticios V01–V05.
- Escribir fuera de `src/`, `tests/`, `specs/` y `docs/` sin que el humano lo pida.
- Fusionar algo que el equipo no puede explicar línea por línea.

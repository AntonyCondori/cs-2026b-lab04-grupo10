# ADR-012: Política de uso de IA en el desarrollo de EcoRecicla AQP

- Estado: propuesto para el Laboratorio 12 (se acepta con la aprobación del PR por el equipo).
- Alcance: todo el código, las pruebas y la documentación del repositorio.
- Base: HU-10 (puntos del mes) desarrollada con Claude Code; E5 (borrador sin contexto); DORA 2025; METR 2025.

## Contexto

El equipo ya usa asistentes (Copilot, Claude Code) y agentes propios (Labs 10–11). En la HU-10, un borrador
generado con un prompt vago pasó 7 de 8 compuertas automáticas y aun así reintroducía dos defectos ya
corregidos (ISSUE-01 e ISSUE-02). Con contexto completo, la IA también omitió un caso borde (duplicado corrupto)
y afirmó en un documento una revisión del equipo que no había ocurrido. La evidencia externa es matizada:
METR midió un 19 % más de tiempo en expertos que creían ir más rápido, y DORA 2025 indica que la IA amplifica
tanto las fortalezas como los problemas de un equipo.

## Decisión

1. **Herramientas permitidas:** GitHub Copilot (plan educativo), Claude Code y Gemini CLI, en modo chat o agente
   dentro del repositorio. Agentes en la nube solo sobre issues pequeños y bien especificados, con PR revisado.
2. **Se delega a la IA:** borradores de spec, plan y tareas; propuestas de pruebas (que el humano revisa);
   implementación de **una tarea por vez** con `/implementar-tarea`; primera revisión del PR; documentación.
3. **No se delega:** aprobar y fusionar un PR; cambiar reglas de negocio (puntos, bonos, deduplicación); valores
   esperados de las pruebas sin revisión humana; decisiones de seguridad, secretos o despliegue; ADR.
4. **Flujo obligatorio:** spec con escenarios Gherkin (uno de seguridad o caso borde) → pruebas en rojo → código →
   compuertas → revisión de IA + revisión humana → merge. Las correcciones también empiezan con una prueba.
5. **Compuertas obligatorias** (`calidad/verificar.py`, CI `calidad.yml`): dependencias aprobadas, pruebas,
   cobertura de líneas ≥ 85 %, **cobertura de ramas ≥ 80 %**, ruff, bandit, radon ≤ B y secretos; además, la suite
   completa y los contratos de `.importlinter`. Ninguna compuerta sola basta (E5).
6. **Trazabilidad:** cada commit asistido termina con `Asistencia-IA: <herramienta> (<modo>)`; el PR indica qué
   partes generó la IA y enlaza `docs/labNN/sesion-ia.md`.
7. **Datos, secretos y licencias:** solo datos ficticios (V01–V05); nunca claves, DNI, teléfonos ni direcciones
   reales en prompts, código o historial. Cero dependencias fuera de `calidad/dependencias_aprobadas.txt`
   (antes de aprobar una, comprobar que el paquete existe y es el correcto: *slopsquatting*). No se pega código
   de terceros con licencia incompatible en prompts ni en el repositorio.
8. **Responsabilidad:** la persona que fusiona y su revisor responden por el código, lo haya escrito quien lo haya
   escrito. **Lo que el equipo no puede explicar, no se fusiona.**

## Alternativas consideradas

1. **Prohibir la IA:** elimina el riesgo de código no comprendido, pero ignora una herramienta que el 90 % de la
   industria ya usa (DORA 2025) y que acelera borradores y pruebas. Descartada.
2. **Uso libre ("vibe coding"):** aceptable solo para prototipos desechables; E5 mostró que pasa compuertas siendo
   incorrecto. Descartada para código que va a `main`.
3. **Solo autocompletado, sin agentes:** menor riesgo, pero pierde el valor del flujo por tareas con contexto
   (AGENTS.md). Descartada.

## Consecuencias

- Positivas: cada cambio asistido queda especificado, probado, revisado y trazable; las reglas existentes se
  reutilizan (AGENTS.md las lista); el CI bloquea un PR que no pase las compuertas.
- Negativas: más pasos por cambio (spec, pruebas en rojo, dos revisiones); el beneficio de productividad no está
  demostrado para el equipo hasta tener los datos de E6; las compuertas dan una falsa seguridad si se leen por
  separado.
- Revisión de esta política: al cerrar cada laboratorio, con la bitácora y el experimento.

## Evidencia
- `AGENTS.md`, `CLAUDE.md`, `calidad/`, `.github/workflows/calidad.yml`, `.github/prompts/`, `.claude/commands/`.
- `specs/hu-10-puntos-mes/`, `tests/test_puntos_mes.py`, `src/solicitudes/puntos_mes.py`.
- `docs/lab12/` (sesion-ia, revision-pr, compuertas, experimento, bitacora-ia, evidencias y capturas).

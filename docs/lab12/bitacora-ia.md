# E7 · Bitácora de uso de IA — Lab 12 (desarrollo asistido)

Asistentes usados: Claude Code (modo agente) dirigido por Bryan Daniel Sencia Ale, y un agente de Claude nuevo y
**sin contexto** para el borrador de E5. Cada error de la IA indica **qué lo detectó** (compuerta, prueba o revisión).

| N.º | Tarea / prompt | Qué propuso la IA | ¿Error de la IA? | Cómo se detectó | Decisión |
|---|---|---|---|---|---|
| 1 | E1: compuertas del proyecto | `calidad/verificar.py` con 7 compuertas y `dependencias_aprobadas.txt`; se ejecutó sobre el código actual. | No | — | Aceptada. Línea base: `operaciones_lab10` y `servicio` 7/7; `repositorio_postgres` 5/7, porque sus pruebas se omiten sin PostgreSQL (no es un defecto del código). Ruff en `src/` y `agentes/mcp`: 25 E501, 1 C901, 1 S603; bandit 0. |
| 2 | E2: spec de la HU-10 | Spec, plan y tareas; el encabezado afirmaba "revisado y ajustado por el equipo". | **Sí: afirmación falsa de revisión humana.** | Relectura del propio asistente antes de cerrar E2, contrastando con lo que había pasado: nadie del equipo había revisado aún la spec. | Corregida: "el equipo lo revisa y aprueba en el PR". |
| 3 | E3 T4: acreditación única | Deduplicación con `SaldoVecinos`, pero calculando los puntos del duplicado **antes** de descartarlo. | **Sí: caso borde omitido.** Un reenvío con peso `NaN` o material inexistente lanzaba `ValueError` y se perdía el cálculo del mes. | Revisión del PR con la lista de verificación (IA-1), confirmada con una prueba nueva que falló en rojo. | Corregida por TDD (19/19, 8/8). |
| 4 | E3 T1: pruebas | Pruebas de los 6 escenarios, incluido el peso `True` (un `bool` es `int` en Python). | No | — | Aceptada: cubre un error típico, porque `isinstance(True, int)` es verdadero. |
| 5 | E5: prompt vago a un agente **sin contexto** | Función `calcular_puntos_mes(transacciones, usuario_id, anio, mes)` que suma un campo `puntos` ya calculado. | **Sí, varios:** (a) no deduplica entregas, reintroduce **ISSUE-01** (un reenvío de 50 kg suma 750 puntos); (b) suma entregas canceladas, reintroduce **ISSUE-02**; (c) no valida usuario ni peso; (d) no aplica la regla de puntos por material ni el bono D01: los recibe ya calculados. | **Pruebas de la HU** (v1: 5 pasan, 14 fallan). Ruff, bandit, radon, secretos y cobertura **no** lo detectaron: v1 pasa 7/8 compuertas. | Rechazada. Se conserva en `borrador_ia/` como evidencia. |
| 6 | E5: compuerta nueva | Cobertura de ramas ≥ 80 % (`--cov-branch`), porque los casos borde son ramas. | No | — | Aceptada. Final 100 %; v0 0 %. En v1 da 90 %: tampoco esta compuerta sola detecta los defectos de lógica. |
| 7 | E4: revisión | La IA marcó como hallazgo la complejidad B (8) de `_validar_parametros`. | Falso positivo | Revisión: el límite del equipo es B. | Descartado; registrado en `revision-pr.md`. |

## Lecciones
- El error más grave (ISSUE-01 reintroducido) lo detectaron las **pruebas escritas desde la spec**, no las
  herramientas de estilo, seguridad o complejidad. Sin escenarios de aceptación, el borrador "pasaba".
- La IA también se equivocó con contexto completo (interacción 3): la revisión humana y la regla "prueba primero,
  también para las correcciones" siguen siendo necesarias.
- La IA puede declarar cosas que no ocurrieron, como una revisión del equipo (interacción 2). Lo que afirma un
  documento generado se verifica igual que el código.

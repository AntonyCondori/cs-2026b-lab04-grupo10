# E3 · Registro de la sesión con el asistente — HU-10 (puntos del mes)

- **Asistente:** Claude Code (modo agente, modelo Claude Opus 5.5), dentro del repositorio.
- **Quién lo dirigió:** Bryan Daniel Sencia Ale.
- **Contexto entregado:** `AGENTS.md`, `CLAUDE.md`, la guía del Lab 12 y el comando `/implementar-tarea`
  (`.claude/commands/implementar-tarea.md`), equivalente al prompt de Copilot `.github/prompts/implementar-tarea.prompt.md`.
- **Regla aplicada:** una tarea a la vez; pruebas en rojo antes del código; después de cada tarea se ejecutan
  `pytest` y `calidad/verificar.py`. El asistente no hizo commits: propuso los mensajes y el equipo los ejecuta.
- **Revisión humana:** las decisiones de abajo son las que se tomaron en la sesión. El equipo las confirma o
  revierte en el Pull Request (ver `revision-pr.md`).

| N.º | Prompt (resumen) | Respuesta del asistente (resumen) | Evidencia | Decisión y motivo |
|---|---|---|---|---|
| 1 | "Con AGENTS.md y la Tabla 7 (caso 10), propone spec.md, plan.md y tasks.md de la HU *Calcular los puntos de un usuario en el mes*." | Spec con 6 escenarios Gherkin (uno de seguridad: acreditación duplicada con peso alterado), sección "Fuera de alcance", plan que reutiliza `SaldoVecinos` y `calcular_puntos_distrito`, y 5 tareas. | `specs/hu-10-puntos-mes/` | **Corregida:** el encabezado decía "revisado y ajustado por el equipo" cuando aún nadie lo había revisado. Se cambió a "el equipo lo revisa y aprueba en el PR". |
| 2 | `/implementar-tarea hu-10-puntos-mes T1` | Pruebas de los 6 escenarios en `tests/test_puntos_mes.py`; usan la variable `MODULO` para poder ejecutarse también contra borradores. | `evidencias/e3_t1_rojo.txt`: `ModuleNotFoundError` (rojo) | **Aceptada:** las pruebas existen y fallan antes del código. |
| 3 | `/implementar-tarea hu-10-puntos-mes T2` | `Entrega`, `ResumenMes` y validación de usuario `^V\d{2}$`, año, mes 1–12 y peso finito > 0 (rechaza `bool`). | `evidencias/e3_t2.txt`: 11 pasan, 6 fallan | **Aceptada:** fallan solo las pruebas de cálculo, que corresponden a T3 y T4. |
| 4 | `/implementar-tarea hu-10-puntos-mes T3` | Filtro por usuario, mes y estado `COMPLETADA`; puntos con `calcular_puntos_distrito` × kg. | `evidencias/e3_t3.txt`: solo fallan los duplicados (780 en vez de 30) | **Aceptada:** el rojo de T3 muestra el riesgo real (un reenvío de 50 kg sumaría 750 puntos). |
| 5 | `/implementar-tarea hu-10-puntos-mes T4` | Acreditación única reutilizando `SaldoVecinos.actualizar` (ISSUE-01); contador de duplicados y detalle por material. | `evidencias/e3_t4_verde.txt`: 17/17 y 7/7 compuertas | **Aceptada:** la regla de deduplicación no se reescribió. |
| 6 | "Revisa el cambio de la HU-10 con `calidad/revision_pr.md`." (E4) | Dos hallazgos: un duplicado con datos corruptos tumba el cálculo del mes; la validación del año no tenía prueba. | `revision-pr.md`, `evidencias/e4_correccion_*.txt` | **Corregida por TDD:** dos pruebas nuevas en rojo, luego el cambio; 19/19 y 8/8. |
| 7 | (E5, agente nuevo sin contexto) "haz una función que calcule los puntos de un usuario en el mes" | Función de 15 líneas que suma un campo `puntos` ya calculado, sin deduplicar, sin estados ni validación del usuario. | `borrador_ia/puntos_mes_v0.py`, `evidencias/e5_*.txt` | **Rechazada:** reintroduce ISSUE-01 e ISSUE-02 (ver E5). Se conserva solo como evidencia. |

## Mensajes de commit propuestos (uno por tarea)

```text
E1: contexto para la IA y compuertas de calidad
E2: HU-10 especificacion, plan y tareas
T1: pruebas de HU-10 en rojo
T2: modelo Entrega y validacion de entradas
T3: puntos del mes reutilizando calcular_puntos_distrito
T4: acreditacion unica reutilizando SaldoVecinos
E4: correccion de la revision (duplicado corrupto, anio)
E5: borradores sin revisar y compuerta de cobertura de ramas
```

Cada uno termina con la línea `Asistencia-IA: Claude Code (modo agente)`.

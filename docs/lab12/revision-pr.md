# E4 · Revisión del Pull Request de la HU-10

Cambio revisado: `src/solicitudes/puntos_mes.py` y `tests/test_puntos_mes.py` (tareas T1–T4).
Lista usada: [`calidad/revision_pr.md`](../../calidad/revision_pr.md).

## 1. Revisión de la IA (Claude Code)

> Limitación: la hizo el mismo asistente que escribió el código, así que no es una revisión independiente.
> Por eso se suman la revisión de Copilot en el PR y la de un integrante (secciones 2 y 3).

| N.º | Hallazgo | Severidad | ¿Real? | Acción |
|---|---|---|---|---|
| IA-1 | Si una entrega ya acreditada llega otra vez con datos corruptos (peso `NaN`, material inexistente), `_puntos_de` lanza `ValueError` y **se pierde el cálculo de todo el mes**. La spec dice que el duplicado se ignora. | Media | Sí: la prueba nueva falló con `ValueError: peso inválido nan` | Corregido: el duplicado se reconoce antes de leer sus datos. Prueba `test_duplicado_con_datos_corruptos_se_ignora_sin_error`. |
| IA-2 | La validación de `anio` no tenía prueba (cobertura de líneas 98 %). | Baja | Sí | Corregido: `test_anio_no_entero`; cobertura 100 % de líneas y ramas. |
| IA-3 | `puntos_del_mes` consulta `saldo.solicitudes_acreditadas`, un atributo interno de `SaldoVecinos`. | Baja | Parcial | No se cambia: es de solo lectura y evita duplicar la regla. Queda anotado para cuando `SaldoVecinos` tenga un método público `ya_acreditada(id)`. |
| IA-4 | `_validar_parametros` tiene complejidad B (8). | Informativo | Falso positivo | No se cambia: está dentro del límite B y separar cada `if` no aclara el código. |

Lista de verificación (IA): solo la tarea pedida ✔ · pruebas antes y sin modificar las existentes ✔ ·
reutiliza `SaldoVecinos` y `calcular_puntos_distrito` ✔ · sin dependencias nuevas ✔ · sin `shell=True`/`eval`/secretos ✔ ·
capas de `.importlinter` 2/2 ✔ · datos ficticios ✔ · compuertas 8/8 ✔ · nota de asistencia en los commits ✔.

## 2. Revisión automática en el PR (Copilot / segunda IA independiente)

> Se solicitó revisión automática a `copilot-pull-request-reviewer[bot]` vía API de GitHub en el PR #38, pero
> GitHub Copilot code review no está habilitado en el repositorio. Para mantener una revisión automatizada
> independiente de la IA autora (Claude Code), se ejecutó una **revisión simulada independiente** con un segundo
> asistente sobre `src/solicitudes/puntos_mes.py` y `tests/test_puntos_mes.py` (indicado aquí de forma explícita).

| N.º | Comentario (revisión independiente simulada) | ¿Coincide con IA-1…4 o con la revisión humana? | ¿Falso positivo? | Acción |
|---|---|---|---|---|
| C-1 | `puntos_mes.py:69` lee `saldo.solicitudes_acreditadas`, atributo interno de `SaldoVecinos`, en vez de un método público. | Coincide con **IA-3**. | No (parcial) | Sin cambios: `plan.md` prohíbe modificar `SaldoVecinos` en esta HU; queda como mejora futura (`ya_acreditada(id)`). |
| C-2 | `puntos_mes.py:36` valida que `anio` sea `int` (y no `bool`), pero no acota rango (`anio <= 0` formatearía `periodo` como `"-001-11"`). | Nuevo (no señalado por IA-1…4). | No (baja / informativo) | Sin cambios: `spec.md` solo exige año entero y mes 1–12; `date` solo admite años `1..9999`. |
| C-3 | `puntos_mes.py:60` usa `round(...)` de Python (*round half to even*), lo que redondea `.5` al par más cercano con pesos fraccionarios. | Nuevo (informativo). | Sí respecto a la spec | Sin cambios: `spec.md` solo especifica "redondeado al entero". |
| C-4 | `tests/test_puntos_mes.py:16` define `NOVIEMBRE = (2026, 11)` y no la utiliza en ninguna prueba. | Nuevo (confirmado por revisión humana). | No (limpieza menor) | Registrado; no se modifican pruebas existentes en esta entrega (`AGENTS.md`). |

## 3. Revisión humana (otro integrante)

Revisor: **Diego Raul Yauli Merma** (`DieguitoBot`, sobre los cambios de la HU-10 integrados en PR #37 y consolidados en PR #38; además se solicitó revisión formal a `AntonyCondori` y `SenciaAleBryanDaniel` en el PR #38).

| Ítem de la lista | Resultado | Comentario |
|---|---|---|
| Solo la tarea pedida y coincide con la spec | ✔ Cumple | Implementa los 6 escenarios Gherkin de `specs/hu-10-puntos-mes/spec.md` sin tocar PostgreSQL, MCP ni `SaldoVecinos`. |
| Pruebas antes del código; ninguna modificada | ✔ Cumple | Progresión rojo → verde documentada en `evidencias/e3_t1_rojo.txt` a `e4_correccion_verde.txt`; suite completa intacta (`197 passed, 4 skipped`). |
| Reutiliza reglas existentes | ✔ Cumple | Reutiliza `SaldoVecinos.actualizar` (ISSUE-01) y `calcular_puntos_distrito` (ISSUE-03) desde `src/solicitudes/operaciones_lab10.py` e inyecta `fabrica`. |
| Sin dependencias nuevas | ✔ Cumple | Solo biblioteca estándar (`math`, `re`, `dataclasses`, `datetime`) y módulo interno; 6/6 importaciones aprobadas. |
| Sin `shell=True`, `eval`, `exec`, secretos | ✔ Cumple | Bandit sin hallazgos, 0 secretos detectados y funciones puras sin E/S ni subprocesos. |
| Capas de `.importlinter` | ✔ Cumple | `puntos_mes.py` no importa de `externos` ni de `arranque`; contratos FF-01 y FF-02 aprobados (`2 kept, 0 broken`). |
| Datos ficticios | ✔ Cumple | Solo vecinos ficticios (`V01`–`V03`, `X99`); `calidad/experimento.csv` marcado explícitamente como `SINTETICO`. |
| Entiendo y puedo explicar cada línea | ✔ Cumple | `_validar_parametros` valida `VNN`/año/mes; `_del_periodo` filtra usuario, mes y `COMPLETADA`; duplicados se descartan antes de `_puntos_de`; `SaldoVecinos` acumula los puntos del mes. |
| CI en verde | ✔ Cumple (compuertas) | `compuertas-de-calidad/calidad` (8/8 + 197 pruebas) y `fitness-functions/postgres` en verde en PR #37 y PR #38. `fitness-functions/arquitectura` falla por causa preexistente en `main` (`fitness.yml` no instala `requirements-lab11-e3.txt`). |
| Nota de asistencia de IA | ⚠ Parcial | Presente en PR #36 (`6744aa9`) y en commits/descripción de PR #38 (`Asistencia-IA: Claude Code (modo agente)`), pero omitida en los 3 commits de PR #37 (`30ce3a4`, `cbe527a`, `997e873`). Reforzar regla 6 del ADR-012 en siguientes PR. |

## 4. Comparación IA frente a persona

- **Qué encontró cada uno:**
  - La **IA autora (Claude Code)** detectó el fallo funcional más serio (**IA-1**, duplicado con datos corruptos) y la falta de prueba para `anio` (**IA-2**), pero generó un falso positivo de estilo (**IA-4**, complejidad B=8).
  - La **segunda IA independiente (simulada)** coincidió en el acoplamiento a un atributo interno (**IA-3 / C-1**) y aportó observaciones locales sobre el rango de `anio` (**C-2**), redondeo (**C-3**, falso positivo frente a la spec) y código muerto en pruebas (**C-4**, `NOVIEMBRE` sin usar).
  - La **revisión humana (Diego Yauli)** verificó la explicabilidad línea por línea y descubrió dos hallazgos de contexto y gobernanza que **ninguna IA detectó**: la ausencia de la línea `Asistencia-IA:` en los commits del PR #37 y el origen preexistente del fallo de `fitness-functions/arquitectura` en CI.
- **Conclusión:** las revisiones son complementarias; la IA destaca revisando casos borde locales del código, mientras que la revisión humana sigue siendo indispensable para validar reglas de negocio, trazabilidad del historial de git y el estado real del CI.

Regla: se fusiona solo con CI (`compuertas-de-calidad`) en verde y la aprobación del integrante revisor en el PR #38.

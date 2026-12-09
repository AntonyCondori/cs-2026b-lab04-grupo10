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

## 2. Revisión automática de GitHub Copilot en el PR

*Pendiente:* solicitar "Copilot code review" en el Pull Request y copiar aquí sus comentarios.

| N.º | Comentario de Copilot | ¿Coincide con la IA-1…4 o con la revisión humana? | ¿Falso positivo? | Acción |
|---|---|---|---|---|
| | | | | |

## 3. Revisión humana (otro integrante)

*Pendiente:* Antony Condori o Diego Yauli revisa con `calidad/revision_pr.md` y debe poder explicar cada línea.

| Ítem de la lista | Resultado | Comentario |
|---|---|---|
| Solo la tarea pedida y coincide con la spec | | |
| Pruebas antes del código; ninguna modificada | | |
| Reutiliza reglas existentes | | |
| Sin dependencias nuevas | | |
| Sin `shell=True`, `eval`, `exec`, secretos | | |
| Capas de `.importlinter` | | |
| Datos ficticios | | |
| Entiendo y puedo explicar cada línea | | |
| CI en verde | | |
| Nota de asistencia de IA | | |

## 4. Comparación IA frente a persona

*Completar después de las secciones 2 y 3:* ¿qué encontró cada uno?, ¿coincidieron?, ¿hubo falsos positivos?
Regla: se fusiona solo con CI en verde y la aprobación del integrante revisor.

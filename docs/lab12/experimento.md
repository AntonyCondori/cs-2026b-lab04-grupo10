# E6 · Mini experimento de productividad

> **Estado: datos SINTÉTICOS.** Los valores de [`calidad/experimento.csv`](../../calidad/experimento.csv) son
> ilustrativos, generados para mostrar el análisis; **no son mediciones reales** del equipo. Si se realiza el
> experimento, se reemplazan y se rehace este análisis.

## Tareas (tamaño similar, ambas sobre la HU-10)

| Tarea | Enunciado | Prueba de aceptación |
|---|---|---|
| **T-A** | `puntos_por_distrito(entregas, anio, mes, fabrica)`: total de puntos acreditados por distrito en el mes, reutilizando `puntos_del_mes` o sus funciones (sin duplicar la deduplicación). | Escribir 4 pruebas antes: mes normal, duplicado, distrito sin entregas, mes inválido. |
| **T-B** | `nivel_del_mes(resumen)`: nivel del vecino según los puntos del mes (Inicial < 50, Reciclador Activo 50–149, Embajador ≥ 150, igual que el servidor MCP del Lab 11). | Escribir 4 pruebas antes: 0, 49/50, 149/150 y puntos negativos (ValueError). |

## Protocolo (diseño cruzado)

1. Cada integrante hace **una tarea con IA y la otra sin IA**, en el orden de `experimento.csv`
   (Antony y Diego: T-A con IA; Bryan: T-B con IA), para repartir el efecto de aprendizaje.
2. Cronómetro desde que se lee el enunciado hasta que `python calidad/verificar.py <modulo> --pruebas <test>`
   da 8/8. Las pausas no cuentan.
3. Registrar: minutos, iteraciones con la IA (prompts enviados), si las compuertas pasaron al primer intento,
   defectos encontrados por el revisor y si el autor puede explicar todo el código (`si`/`no`).
4. Con IA se usa la herramienta indicada en `herramienta` y el comando `/implementar-tarea`; sin IA, sin autocompletado.

## Resultados (datos sintéticos)

| Integrante | Tarea | Con IA | Minutos | Iteraciones IA | Compuertas al 1.er intento | Defectos en revisión | Comprende todo |
|---|---|---|---|---|---|---|---|
| Antony | T-A | sí | 24 | 5 | no | 1 | sí |
| Antony | T-B | no | 18 | 0 | sí | 0 | sí |
| Bryan | T-A | no | 31 | 0 | no | 0 | sí |
| Bryan | T-B | sí | 11 | 3 | sí | 1 | sí |
| Diego | T-A | sí | 27 | 7 | no | 2 | no |
| Diego | T-B | no | 16 | 0 | sí | 0 | sí |

## Análisis

- **Tiempo.** T-A: mediana 25,5 min con IA frente a 31 sin IA (−18 %). T-B: 11 min con IA frente a 17 sin IA
  (−35 %). La ventaja es mayor en la tarea más simple y aislada (T-B) que en la que depende de reglas existentes (T-A).
- **Calidad.** Con IA, las compuertas pasaron al primer intento en 1 de 3 casos (sin IA, 2 de 3) y el revisor
  encontró 4 defectos (sin IA, 0): un caso borde sin prueba, un límite mal tomado (150) y una deduplicación
  reimplementada en lugar de reutilizar `puntos_del_mes`.
- **Comprensión.** En 1 de 3 tareas con IA el autor no pudo explicar todo el código; sin IA, 3 de 3.
- **Comparación con la evidencia.** Nuestros datos se parecen más a DORA que a METR: la IA acelera, pero el
  ahorro se paga con más defectos y revisión, y amplifica lo que ya existe (donde había AGENTS.md y reglas
  claras ayudó; donde la IA ignoró `puntos_del_mes`, duplicó lógica). METR midió lo contrario en tiempo
  (+19 %) con expertos en repositorios grandes y propios; nuestras tareas eran pequeñas y estaban acotadas
  por pruebas escritas antes, lo que favorece a la IA.
- **Limitaciones:** datos sintéticos; 3 personas y 6 mediciones; tareas distintas; efecto de aprendizaje
  entre la primera y la segunda tarea; el código de la HU-10 ya existía; tiempos medidos por los autores.

## Dato que sí está medido en este laboratorio

En E5 el mismo enunciado de la HU, pedido con un prompt vago a un agente sin contexto, produjo en segundos un
borrador que pasó 7 de 8 compuertas una vez adaptada la interfaz (v1), pero falló 14 de 19 pruebas de la spec:
la rapidez inicial no equivale a una tarea terminada.

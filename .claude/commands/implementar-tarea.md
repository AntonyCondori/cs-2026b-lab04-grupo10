---
description: Implementa UNA tarea de specs/<hu>/tasks.md con TDD y compuertas de calidad
argument-hint: <hu> <tarea>   (ejemplo: hu-10-puntos-mes T2)
---
Historia y tarea: $ARGUMENTS

Lee AGENTS.md y los archivos specs/<hu>/spec.md, plan.md y tasks.md de esa historia.
Implementa SOLO la tarea indicada:
1. Si la tarea es de pruebas, escríbelas y verifica que FALLAN. Si es de código, escribe lo mínimo para que pasen.
2. Reutiliza SaldoVecinos, calcular_puntos_distrito y la fábrica de arranque.py; no reescribas esas reglas.
3. Ejecuta `python -m pytest -q` y `python calidad/verificar.py <modulo> --pruebas <archivo de pruebas>`.
4. No agregues dependencias fuera de calidad/dependencias_aprobadas.txt; no modifiques pruebas existentes.
5. No hagas commit: termina con archivos cambiados, por qué, salida de las compuertas, mensaje de commit
   propuesto (con `Asistencia-IA: Claude Code`) y dudas para el humano.

# Tareas · HU-10 (una tarea = un commit verificable)

| Tarea | Descripción | Escenarios | Verificación |
|---|---|---|---|
| T1 | Pruebas de todos los escenarios en `tests/test_puntos_mes.py`; deben fallar (el módulo no existe). | 1–6 | `pytest tests/test_puntos_mes.py` en rojo |
| T2 | `Entrega`, `ResumenMes` y validación de entradas (`ValueError`). | 6 | pruebas de entradas inválidas en verde |
| T3 | Filtro por usuario, mes y estado; puntos con `calcular_puntos_distrito`; mes vacío. | 1, 3, 4, 5 | pruebas 1, 3, 4, 5 en verde |
| T4 | Acreditación única reutilizando `SaldoVecinos`; contador de duplicados y detalle por material. | 2 | todas en verde + compuertas 7/7 |
| T5 | Compuertas en CI (`calidad.yml`) apuntando a la HU-10 y documentación en `docs/lab12/`. | — | CI en verde en el PR |

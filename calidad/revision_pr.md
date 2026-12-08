# Lista de verificación para revisar código asistido por IA — EcoRecicla AQP

- [ ] El cambio implementa SOLO la tarea pedida y coincide con `specs/<hu>/spec.md` (criterios de aceptación).
- [ ] Las pruebas se escribieron antes y fallaban; ninguna prueba existente fue modificada.
- [ ] Reutiliza `SaldoVecinos`, `calcular_puntos_distrito`, `seleccionar_para_ruta` o la fábrica en lugar de duplicar reglas.
- [ ] Ninguna dependencia nueva fuera de `calidad/dependencias_aprobadas.txt` (¿existe realmente el paquete?).
- [ ] Sin `shell=True`, `eval`, `exec`, rutas o SQL armados con datos externos, ni secretos.
- [ ] Respeta las capas de `.importlinter` (la lógica no importa de `externos`).
- [ ] Datos ficticios (V01–V05); ningún DNI, teléfono o dirección real.
- [ ] El equipo entiende y puede explicar cada línea (si no, no se fusiona).
- [ ] Compuertas de calidad en verde en la integración continua.
- [ ] El commit o el PR indica la asistencia de IA (`Asistencia-IA: <herramienta>`).

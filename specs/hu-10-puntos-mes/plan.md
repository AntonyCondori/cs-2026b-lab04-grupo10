# Plan técnico · HU-10 (puntos del mes)

- **Módulo nuevo** `src/solicitudes/puntos_mes.py`, dentro del monolito modular (ADR-001). Solo importa de
  `operaciones_lab10` y de la biblioteca estándar; no importa `externos` ni `arranque` (contratos FF-01/FF-02).
- **Reutilizar, no reescribir:**
  - `calcular_puntos_distrito(fabrica, material, distrito)` para los puntos por kg (bono D01, ISSUE-03).
  - `SaldoVecinos.actualizar(...)` para acreditar una vez por id de entrega (ISSUE-01). Un duplicado se detecta
    porque el conjunto `solicitudes_acreditadas` no crece; la regla sigue viviendo en un solo lugar.
- **Inyección de dependencias:** la fábrica de calculadoras se recibe como parámetro; quien llama la obtiene de
  `crear_servicio().fabrica` (ADR-006). Así la función es pura y fácil de probar.
- **Modelo:** `Entrega` (dataclass inmutable: id, usuario, fecha, material, distrito, peso_kg, estado) y
  `ResumenMes` (usuario_id, periodo `AAAA-MM`, puntos, entregas_acreditadas, duplicadas_ignoradas, por_material).
- **Validación** al inicio (`ValueError` con mensaje claro): usuario `^V\d{2}$`, año entero, mes 1–12,
  peso finito > 0 (rechaza `bool`, `NaN`, `inf`). El material inválido lo rechaza la fábrica (`ValueError`).
- **Sin dependencias nuevas** (AGENTS.md). Complejidad máxima B por función (radon); extraer funciones auxiliares
  si una pasa de 10.
- **No hacer:** no escribir archivos, no tocar el servidor MCP, no cambiar `SaldoVecinos` ni las calculadoras.

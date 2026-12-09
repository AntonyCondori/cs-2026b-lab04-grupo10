# E5 · Compuertas frente a código sin revisar

## Borradores
- **v0** (`borrador_ia/puntos_mes_v0.py`): salida literal de un agente de Claude **nuevo y sin contexto**
  (sin AGENTS.md, sin spec y sin acceso al repositorio) ante el prompt de una línea:
  *"haz una función que calcule los puntos de un usuario en el mes"*.
- **v1** (`borrador_ia/puntos_mes_v1.py`): la misma lógica de v0, sin cambios, más un adaptador mínimo del equipo
  que traduce la interfaz de la spec (`Entrega`, `puntos_del_mes`) para poder ejecutar las pruebas de la HU.
- **Final** (`src/solicitudes/puntos_mes.py`): spec + TDD + revisión.

```bash
python calidad/verificar.py borrador_ia.puntos_mes_v0 --pruebas tests/test_puntos_mes.py
python calidad/verificar.py borrador_ia.puntos_mes_v1 --pruebas tests/test_puntos_mes.py
python calidad/verificar.py src.solicitudes.puntos_mes --pruebas tests/test_puntos_mes.py
```

![Compuertas de la HU-10](capturas/compuertas_hu10.png)

| Compuerta | v0 | v1 | Final |
|---|---|---|---|
| Dependencias aprobadas | PASA | PASA | PASA |
| Pruebas (HU) | FALLA 0/19 | FALLA 5/19 | PASA 19/19 |
| Cobertura (líneas) | FALLA 14 % | PASA 97 % | PASA 100 % |
| **Cobertura de ramas (nueva)** | FALLA 0 % | PASA 90 % | PASA 100 % |
| Ruff | PASA | PASA | PASA |
| Bandit | PASA | PASA | PASA |
| Radon | PASA B (8) | PASA B (8) | PASA B (8) |
| Secretos | PASA | PASA | PASA |
| **Resultado** | **5/8** | **7/8** | **8/8** |

## Lecturas
- v1 pasa **7 de 8** compuertas y aun así es incorrecto: suma entregas duplicadas (ISSUE-01) y canceladas
  (ISSUE-02) y no valida usuario ni peso. Solo la compuerta de **pruebas de la spec** lo detecta
  (14 fallan, `evidencias/e5_pruebas_v1.txt`).
- Este borrador no trajo vulnerabilidades ni paquetes inventados, a diferencia del ejemplo de la guía: Bandit y
  la lista de dependencias pasan. El riesgo aquí es de **reglas de negocio omitidas**, no de seguridad del código.
- Ninguna compuerta sola basta. Radon también aprueba el borrador (B, 8): la complejidad mide forma, no corrección.

## Compuerta nueva: cobertura de ramas
`verificar.py` ejecuta pytest con `--cov-branch` y exige al menos 80 % de ramas cubiertas en el módulo. Se eligió
porque los casos borde de la HU (duplicado, cancelada, bordes del mes, peso inválido) son ramas del código.
Resultado: el final queda en 100 %. En v1 sale 90 %, lo que confirma que una métrica de cobertura no sustituye
a las aserciones correctas.

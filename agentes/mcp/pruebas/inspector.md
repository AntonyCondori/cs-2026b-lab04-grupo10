# E3 — MCP Inspector

Estado: instrucciones preparadas; ejecución y capturas reales pendientes.

Desde la raíz del repositorio, con el entorno virtual activo:

```bash
python -m pytest agentes/mcp/pruebas/test_servidor_mcp.py -v
npx -y @modelcontextprotocol/inspector "$(command -v python)" agentes/mcp/servidor_mcp/ecorecicla_aqp_mcp.py
```

Abrir la URL local que indique Inspector, seleccionar stdio y conectar. Verificar la versión de protocolo negociada; si Inspector no soporta el SDK utilizado, registrar la incompatibilidad y usar una versión compatible, sin simular resultados.

| Evidencia | Procedimiento | Resultado esperado |
|---|---|---|
| 01-catalogo.png | Tools > List Tools | puntos_usuario, rutas_del_dia, registrar_solicitud |
| 02-consulta.png | Ejecutar puntos_usuario con usuario_id V01 | Salida estructurada con usuario, nombre, distrito, puntos y nivel |
| 03-error.png | Ejecutar puntos_usuario con usuario_id X99 | isError true, mensaje de validación |

Guardar las imágenes reales en `evidencias/` junto a este archivo y sustituir el estado pendiente por los resultados observados. No incluir tokens de sesión, credenciales ni URL con secretos en las capturas. No ejecutar escrituras desde Inspector sobre registros reales.

# E6 — Análisis del protocolo y del costo de contexto

[`traza_mcp.py`](traza_mcp.py) analiza la traza real de E4
([`../trazas/mcp_trafico.jsonl`](../trazas/mcp_trafico.jsonl), registrada por `cliente/espia.py`).
No ejecuta el servidor ni necesita el SDK de MCP.

```bash
python agentes/mcp/protocolo/traza_mcp.py
```

Genera:

- [`secuencia_e4.mmd`](secuencia_e4.mmd): diagrama de secuencia Mermaid (agente, espía, servidor).
- [`metricas_e6.json`](metricas_e6.json): métricas por solicitud y del catálogo.
- [`catalogo_compacto.txt`](catalogo_compacto.txt): vista compacta del catálogo para el prompt del agente.

## Método

- Cada solicitud se empareja con su respuesta por `id` JSON-RPC.
- Latencia = diferencia de `monotonic_ns` entre la línea enviada y la recibida en el proxy.
- Bytes = longitud de la línea real transmitida por stdio.
- Tokens ≈ `ceil(caracteres del JSON / 4)` por mensaje. Es una aproximación, no un tokenizador real.

## Resultados

| id | Método | Latencia (ms) | Bytes req/res | Tokens | Resultado |
|---:|---|---:|---:|---:|---|
| 1 | server/discover | 527,60 | 253 / 659 | 240 | ok |
| 2 | tools/list | 1,17 | 248 / 2324 | 691 | ok |
| 3 | puntos_usuario(X99) | 2,36 | 305 / 342 | 172 | isError |
| 4 | puntos_usuario(V01) | 1,64 | 305 / 490 | 212 | ok |
| 5 | rutas_del_dia(Yanahuara) | 1,81 | 308 / 704 | 267 | ok |
| 6 | registrar_solicitud | 2,48 | 367 / 336 | 189 | ok |

- Ciclo sin sesión (2026-07-28): no hay `initialize`; `server/discover`, `tools/list` y cuatro
  `tools/call`, cada uno con versión, `clientInfo` y capacidades en `_meta`.
- `tools/call`: 1,64–2,48 ms (promedio 2,07 ms). La primera solicitud (527,6 ms) incluye el
  arranque de Python y la importación del dominio.
- Catálogo `tools/list`: 2324 B, **574 tokens** (puntos_usuario 204, rutas_del_dia 157,
  registrar_solicitud 212).
- **Optimización**: catálogo compacto (nombre, parámetros tipados, efecto según `readOnlyHint`
  y primera frase de la descripción) = **94 tokens (−83,6 %)**. Los esquemas completos siguen
  en el cliente para validar argumentos; `rutas_del_dia` mantiene el tope de 20 resultados.

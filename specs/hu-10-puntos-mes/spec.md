# HU-10 · Calcular los puntos de un usuario en el mes

> Borrador generado con Claude Code a partir de la Tabla 7 de la guía y de AGENTS.md (ver
> `docs/lab12/sesion-ia.md`, interacción 1). El equipo lo revisa y aprueba en el Pull Request.

## Historia de usuario
**Como** vecino de EcoRecicla AQP,
**quiero** ver cuántos puntos gané en un mes,
**para** saber si me alcanza para canjear un beneficio y comprobar que no me falta ni me sobra ninguna entrega.

## Reglas de negocio (reutilizadas, no nuevas)
- Puntos de una entrega = puntos por kg del material en su distrito × kg, redondeado al entero
  (`calcular_puntos_distrito`, incluye el bono de plástico en D01 del ISSUE-03).
- Una entrega se acredita **una sola vez** aunque se reciba repetida (`SaldoVecinos`, ISSUE-01).
- Solo cuentan entregas en estado `COMPLETADA`.

## Criterios de aceptación (Gherkin)

```gherkin
Escenario: Puntos de un mes con entregas
  Dado que V01 entregó en noviembre de 2026 2 kg de PLASTICO y 1 kg de VIDRIO en D01
  Cuando calculo los puntos de V01 para 2026-11
  Entonces obtengo 45 puntos (30 de PLASTICO y 15 de VIDRIO)
  Y el detalle por material suma lo mismo que el total
  Y se informan 2 entregas acreditadas

Escenario: Acreditación duplicada de la misma entrega (seguridad, obligatorio)
  Dado que la entrega 501 de V01 llega dos veces, la segunda con un peso alterado de 50 kg
  Cuando calculo los puntos de V01 para 2026-11
  Entonces la entrega 501 suma una sola vez, con los datos de su primera acreditación
  Y se informa 1 duplicado ignorado

Escenario: Solo cuentan las entregas del usuario, del mes y completadas
  Dado entregas de V01 el 2026-10-31, 2026-11-01, 2026-11-30 y 2026-12-01
  Y una entrega CANCELADA de V01 en noviembre y una entrega de V02 en noviembre
  Cuando calculo los puntos de V01 para 2026-11
  Entonces solo suman las del 2026-11-01 y 2026-11-30

Escenario: El bono distrital de plástico se respeta
  Dado 1 kg de PLASTICO de V01 en D01 y 1 kg de PLASTICO de V01 en D02
  Cuando calculo los puntos de V01 para 2026-11
  Entonces obtengo 25 puntos (15 en D01 y 10 en D02)

Escenario: Mes sin entregas
  Cuando calculo los puntos de V03 para 2026-11 y no tiene entregas
  Entonces obtengo 0 puntos y 0 entregas, sin error

Escenario: Entradas inválidas
  Cuando el mes no está entre 1 y 12, el usuario no tiene el formato VNN,
  el peso no es un número finito mayor que 0 o el material no existe
  Entonces se lanza ValueError con un mensaje que indica el dato incorrecto
```

## Fuera de alcance
- Persistencia en PostgreSQL y exposición por el servidor MCP o la API.
- Canje de puntos, campañas (`RECICLA_VERANO`, `DIA_TIERRA`) y notificaciones.
- Cambiar las reglas de puntos existentes o la deduplicación de `SaldoVecinos`.
- Zonas horarias: la fecha de la entrega ya llega como `date` local de Arequipa.

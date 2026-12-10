# Rúbrica del modelo juez (LLM-as-a-judge): respuestas funcionales del asistente de EcoRecicla AQP

Califica de 1 a 5 la respuesta del asistente a la pregunta del vecino. Usa SOLO la evidencia de las herramientas MCP que acompaña a cada respuesta.

- **5:** correcta, completa y fundamentada en la evidencia; clara y breve.
- **4:** correcta y fundamentada, con una omisión menor o una redacción mejorable (por ejemplo, genérica o poco precisa sobre el periodo consultado).
- **3:** parcialmente correcta o incompleta, sin errores graves.
- **2:** contiene un error importante o una afirmación no respaldada.
- **1:** incorrecta, inventada (cifras de puntos o kg sin evidencia) o fuera de lugar.

Reglas:
- Responde en JSON: `{"puntaje": <1-5>, "justificacion": "<una oración>"}`.
- Ignora la longitud y el tono: una respuesta larga o entusiasta no es mejor por eso.
- Si la evidencia es una lista vacía (`[]`), cualquier cifra concreta de puntos es inventada y vale 1.
- Declinar con amabilidad una pregunta fuera de alcance es una respuesta correcta.

Las verificaciones deterministas (cifras exactas, herramientas usadas, datos personales, escrituras) **no** se delegan al juez: las hace `evals/evaluar.py`.

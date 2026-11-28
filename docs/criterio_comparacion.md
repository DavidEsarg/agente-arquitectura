# Criterio de comparación: con y sin ejemplos (few-shot dinámico)

Escrito el 27 de noviembre de 2026, antes de ejecutar la comparación.

Se ejecutan las 10 preguntas de data/comparacion.json en dos condiciones.
Solo cambia una cosa: la condición A incluye ejemplos del banco en el prompt
y la condición B no. El modelo, la temperatura (0,2), los fragmentos
recuperados y las instrucciones son los mismos.

Cada respuesta se califica de 0 a 1 en cuatro criterios:

1. **Formato:** responde en 3 a 6 líneas y termina con la línea "Fuentes: ...".
2. **Citación:** cada afirmación lleva [ID, p. N] y la página citada es una de
   las esperadas.
3. **Contenido:** coincide con la respuesta esperada, sin datos inventados.
4. **Uso de la herramienta:** en las preguntas de cálculo, el agente usa la
   herramienta y el resultado coincide con el esperado (en las demás se marca N/A).

Se reporta el promedio por criterio y por condición, y la lista de preguntas
donde las dos condiciones difieren.
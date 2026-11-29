# ADR-003: Criterio de la lógica de decisión

- **Fecha:** 28 de noviembre de 2026
- **Estado:** Aceptada
- **Código:** `src/clasificador.py`, `src/agent.py`, `tests/test_clasificador.py`

## Contexto

Cada pregunta del usuario debe llevar a una de tres acciones:

- **rag:** responder con fragmentos del corpus y citas.
- **herramienta:** calcular disponibilidad compuesta con la herramienta propia.
- **directo:** responder sin modelo (saludo o ayuda).

Además, el tipo de la pregunta (conceptual, selección, compromisos, cálculo o saludo) decide qué ejemplos entran al prompt (Ruta 2, few-shot dinámico). El reto exige una lógica de decisión propia, explicable y documentada. Permite usar un modelo por API para clasificar, siempre que se justifique.

## Alternativas consideradas

| Alternativa | Ventajas | Por qué no |
|---|---|---|
| Un LLM que clasifique (prompt) | Entiende sinónimos y frases raras | No es determinista, gasta una llamada por pregunta (latencia y cuota gratuita limitada) y es difícil de depurar |
| Clasificador entrenado (embeddings más regresión) | Generaliza mejor | Necesita datos etiquetados que aún no existen y es menos explicable |
| **Reglas explícitas y ordenadas (elegida)** | Determinista, gratis, sin latencia, cada decisión tiene regla y razón | Depende de palabras clave |
| Híbrido: reglas más LLM para los casos sin regla | Cubre los huecos | Se descarta por tiempo. Queda como mejora |

## Decisión

Un clasificador por **reglas evaluadas en orden**; gana la primera que se cumple. El texto se normaliza antes (minúsculas, sin tildes ni signos). Devuelve `{tipo, accion, regla, razon}` y la regla queda registrada en la traza.

| Orden | Regla | Condición | Acción |
|---|---|---|---|
| 1 | R1 cálculo | Hay un número con forma de disponibilidad **y** (un verbo de cálculo **o** una estructura de componentes en serie o paralelo) | herramienta |
| 2 | R2 saludo | La frase completa es un saludo o una petición de ayuda | directo |
| 3 | R3 compromisos | Ventaja, desventaja, diferencia, comparar, «vs»… | rag |
| 4 | R4 selección | Cuándo conviene, qué estilo o patrón, elegir… | rag |
| 5 | R5 conceptual | Qué es, define, explica… | rag |
| 6 | R6 por defecto | Ninguna coincidió | rag, como conceptual |

**Por qué este orden.** Se prueba primero lo más específico. R1 va antes que R3: con un porcentaje y un verbo de cálculo, la pregunta es un cálculo aunque diga «compara». R2 exige que toda la frase sea un saludo, para no atrapar preguntas técnicas que empiecen por «hola». R3 va antes que R4 porque una pregunta con «vs» es una comparación aunque contenga «conviene».

**Flujo por acción**

- *herramienta:* el modelo convierte la pregunta en un JSON de componentes (con ejemplos del banco), la herramienta valida y calcula, y el agente da el formato de salida con texto fijo. Los números nunca los escribe el modelo.
- *rag:* ver ADR-002. Se agregan al prompt 2 ejemplos del mismo tipo, elegidos por similitud de palabras (índice de Jaccard sobre palabras de más de tres letras); 3 en cálculo.
- *directo:* mensaje fijo.

**Criterio de clasificación del banco de ejemplos.** El tipo que devuelve el clasificador es el que selecciona los ejemplos. Por eso cada entrada del banco declara su tipo y se comprobó que el clasificador lo reproduce: en las 86 preguntas de texto del banco, el tipo declarado coincide con el del clasificador.

## Corrección de una decisión incorrecta

La pregunta «¿Qué significa una disponibilidad del 99.9 %?» se enviaba a la herramienta. La regla R1 original exigía un número de disponibilidad más una palabra como «disponibilidad», y esta pregunta es conceptual.

**Corrección** (commit `5394224`): R1 pasó a exigir un número de disponibilidad más **un verbo de cálculo** («calcula», «cuánto», «cuál es la disponibilidad», «disponibilidad total») **o una estructura** («en serie», «en paralelo», «réplica», «redundan», «dependencias»). La palabra «disponibilidad» sola ya no basta. Se añadió una prueba y se guardaron las trazas antes y después en `docs/trazas/`.

## Consecuencias

**Positivas**

- Decisiones deterministas, sin costo de API ni latencia, y trazables: cada respuesta registra qué regla se aplicó y por qué.
- Se puede probar sin modelo. Hay 53 pruebas automáticas, entre ellas las de las reglas.
- Resultado en la evaluación: 16/16 en clasificación, tanto en v1 como en v2.

**Negativas y riesgos**

- **Dependen de palabras clave.** Un sinónimo no previsto cae en R6 y se trata como conceptual. Es el error de menor daño, porque el RAG responde «No encuentro…» si no hay base.
- **R1 puede equivocarse** con frases que tengan un porcentaje y «cuánto» pero no hablen de disponibilidad.
- **R4 es amplia** («conviene» aparece en muchas frases) y su posición detrás de R3 es una decisión de diseño, no una verdad.
- **Riesgo de ajuste a la muestra.** Las reglas y las preguntas de evaluación y de banco las escribió la misma persona. 16/16 sobre 19 preguntas no demuestra generalización.

**Mejora identificada.** Usar el modelo solo para las preguntas que caen en R6 (híbrido).

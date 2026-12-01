# Informe final de evaluación del agente

## 1. Objetivo

Evaluar el funcionamiento del agente especializado en arquitectura de software mediante indicadores de clasificación, recuperación documental, citación, ejecución de herramientas y rechazo de consultas ajenas al corpus.

## 2. Configuración

- Conjunto de evaluación: 19 preguntas.
- Preguntas documentales: 13.
- Preguntas de cálculo: 3.
- Preguntas fuera del corpus: 3.
- Top-K: 4 fragmentos.
- Modelo generativo: gemini-3.5-flash-lite.
- Corpus documentado: 5 fuentes y 1.143 fragmentos.
- Modelo de embeddings: intfloat/multilingual-e5-small.
- Base vectorial: ChromaDB.

## 3. Evolución de las evaluaciones

| Indicador | V1 | V2 | V3 | V4 |
|---|---:|---:|---:|---:|
| Clasificación correcta | 100 % | 100 % | 100 % | 100 % |
| Recuperación exacta | 69 % | 77 % | 77 % | 77 % |
| Recuperación con tolerancia de una página | 77 % | 85 % | 85 % | 77 % |
| Rechazos indebidos | 0 % | 0 % | 15 % | 8 % |
| Herramienta correcta | 100 % | 33 % | 67 % | 100 % |
| Rechazo fuera del corpus | 100 % | 0 % | 33 % | 100 % |
| Formato final de fuentes | 100 % | 88 % | 62 % | 94 % |
| Citación esperada | 75 % | 69 % | 62 % | 81 % |
| Latencia promedio | 4,7 s | 2,4 s | 1,5 s | 9,3 s |

## 4. Mejoras implementadas

### Versión 1: corpus inicial

Se implementó el sistema inicial de clasificación, recuperación documental, generación de respuestas y cálculo de disponibilidad.

### Versión 2: ampliación del corpus

Se amplió el contenido indexado de 986 a 1.143 fragmentos, incorporando capítulos adicionales de Fundamentals of Software Architecture.

### Versión 3: reordenamiento léxico

Se amplió la recuperación inicial a doce candidatos por consulta y se incorporó una puntuación basada en distancia coseno y coincidencia de términos relevantes.

Durante esta evaluación se registraron seis errores técnicos. La revisión de las trazas permitió identificar errores asociados al límite de solicitudes por minuto de la API de Gemini.

### Versión 4: control de frecuencia

Se incorporó un intervalo mínimo de cinco segundos entre solicitudes al modelo generativo para reducir los errores relacionados con la cuota por minuto.

La evaluación mostró una recuperación del rendimiento de la herramienta de cálculo y del rechazo de consultas ajenas al corpus.

## 5. Resultados de la versión final

- Clasificación correcta: 16 de 16 preguntas aplicables.
- Recuperación documental exacta: 10 de 13 preguntas.
- Herramienta de cálculo: 3 de 3 ejercicios correctos.
- Rechazo fuera del corpus: 3 de 3 consultas.
- Rechazos indebidos: 1 de 13 preguntas documentales.
- Formato final de fuentes: 15 de 16 respuestas.
- Citación esperada: 13 de 16 respuestas.
- Latencia promedio: 9,3 segundos.
- Latencia máxima: 11,4 segundos.

## 6. Compromiso arquitectónico identificado

El control de frecuencia de solicitudes representa un compromiso entre rendimiento y fiabilidad.

La versión final presenta una mayor latencia promedio, pero también mejores resultados en varios indicadores frente a la versión afectada por errores técnicos.

Se priorizó la estabilidad del servicio sobre la velocidad de ejecución consecutiva de las consultas.

## 7. Limitaciones

La recuperación documental no alcanza el 100 % y pueden producirse errores de citación, rechazos indebidos o interpretaciones incorrectas.

Algunas preguntas de evaluación fueron utilizadas durante el diagnóstico y la mejora del agente, por lo que los resultados no constituyen una medición completamente independiente del proceso de desarrollo.

Las diferencias entre versiones no pueden atribuirse exclusivamente a una única modificación, debido a cambios en la recuperación, disponibilidad de la API y comportamiento del modelo generativo.

## 8. Conclusión

El agente implementa los componentes principales de la Ruta 2: clasificación mediante reglas propias, recuperación aumentada por generación, few-shot dinámico y herramienta de cálculo.

La evaluación final evidencia un funcionamiento consistente de la clasificación y la herramienta matemática, así como una recuperación documental que presenta oportunidades de mejora.

Las mediciones permitieron identificar limitaciones técnicas y compromisos arquitectónicos, especialmente entre latencia, fiabilidad y dependencia de servicios externos.
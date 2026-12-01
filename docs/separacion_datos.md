# Procedimiento de separación de datos

## 1. Objetivo

Prevenir la fuga de datos entre el banco de ejemplos utilizado por el few-shot dinámico y los conjuntos independientes de evaluación y comparación, evitando que los resultados experimentales correspondan a la memorización de preguntas previamente utilizadas.

## 2. Conjuntos de datos

| Conjunto | Archivo | Cantidad |
|---|---|---:|
| Banco de ejemplos | data/banco_ejemplos.jsonl | 105 |
| Evaluación | data/evaluacion.json | 19 |
| Comparación | data/comparacion.json | 10 |

## 3. Metodología

Se implementó un programa de verificación en Python, ubicado en src/verificar_separacion.py, que realiza las siguientes operaciones:

1. Carga los tres conjuntos de datos.
2. Normaliza las preguntas eliminando diferencias de mayúsculas, tildes y signos de puntuación.
3. Compara las preguntas para identificar coincidencias literales.
4. Calcula la similitud léxica mediante el índice de Jaccard.
5. Identifica pares con similitud igual o superior a 0,55.
6. Somete los pares identificados a una revisión manual para determinar si corresponden a preguntas equivalentes.

## 4. Resultados

Fecha de ejecución: 1 de diciembre de 2026.

| Indicador | Resultado |
|---|---:|
| Ejemplos del banco | 105 |
| Preguntas de evaluación | 19 |
| Preguntas de comparación | 10 |
| Comparaciones realizadas | 3.045 |
| Coincidencias exactas normalizadas | 0 |
| Pares candidatos a revisión manual | 8 |
| Similitud máxima detectada | 0,69 |
| Reformulaciones equivalentes confirmadas entre los ocho pares | 0 |
| Ejemplos eliminados en esta revisión | 0 |

## 5. Análisis de los pares detectados

Los pares identificados corresponden principalmente a ejercicios de cálculo de disponibilidad compuesta que comparten vocabulario técnico y fórmulas matemáticas, pero presentan diferencias en los valores de entrada, la cantidad de componentes o las topologías.

También se identificó una similitud léxica entre una pregunta sobre el objetivo de tiempo de recuperación (RTO) y otra sobre el tiempo medio de recuperación (MTTR). Estos conceptos son diferentes y no representan una reformulación de la misma pregunta.

La utilización de una fórmula matemática común no constituye por sí sola una fuga de datos, aunque la similitud entre las estructuras de los ejercicios puede limitar la capacidad de evaluar la generalización.

## 6. Limitaciones

El índice de Jaccard mide similitud léxica y no equivalencia semántica. Por tanto, la ausencia de coincidencias exactas y la revisión de los ocho pares detectados no garantizan la ausencia absoluta de fuga de datos.

Se requiere complementar el procedimiento con una revisión semántica del conjunto completo de preguntas reservadas frente al banco de ejemplos.

## 7. Conclusión

La verificación automática no detectó coincidencias exactas. La revisión de los ocho pares candidatos tampoco identificó reformulaciones equivalentes del mismo problema.

El banco conserva sus 105 entradas. Estos resultados constituyen evidencia preliminar de separación entre los conjuntos de datos.
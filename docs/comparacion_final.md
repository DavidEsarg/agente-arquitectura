# Comparación controlada del few-shot dinámico

## 1. Objetivo

Evaluar el efecto de incorporar ejemplos dinámicos al contexto del modelo de lenguaje sobre el comportamiento, formato, estructura, citación y uso de la herramienta de cálculo del agente especializado en arquitectura de software.

## 2. Configuración experimental

- Fecha: 1 de diciembre de 2026.
- Modelo: gemini-3.5-flash-lite.
- Temperatura: 0,2.
- Ruta: Ruta 2, few-shot dinámico.
- Preguntas: 10.
- Condiciones experimentales: 2.
- Respuestas generadas: 20.
- Top-K: 4 fragmentos.
- Intervalo mínimo entre solicitudes: 5 segundos.

## 3. Metodología

Se evaluaron las mismas diez preguntas bajo dos condiciones:

- Condición A: agente con ejemplos seleccionados dinámicamente.
- Condición B: agente sin ejemplos.

Para controlar las variables experimentales, se utilizó el mismo modelo de lenguaje, las mismas instrucciones base, la misma herramienta de cálculo y los mismos fragmentos documentales recuperados para cada consulta.

La recuperación se realizó una sola vez por pregunta y los fragmentos fueron reutilizados en ambas condiciones.

El orden de ejecución de las condiciones se alternó para reducir posibles efectos asociados al orden de las solicitudes.

El procedimiento está implementado en src/comparar.py y los resultados completos se encuentran en data/comparacion_controlada.json.

## 4. Resultados

| Indicador | Con ejemplos | Sin ejemplos |
|---|---:|---:|
| Clasificación correcta | 10/10 (100 %) | 10/10 (100 %) |
| Recuperación exacta Top-K | 6/8 (75 %) | 6/8 (75 %) |
| Recuperación con tolerancia de una página | 6/8 (75 %) | 6/8 (75 %) |
| Rechazos indebidos | 0/8 (0 %) | 0/8 (0 %) |
| Herramienta correcta | 2/2 (100 %) | 2/2 (100 %) |
| Formato final de fuentes | 10/10 (100 %) | 10/10 (100 %) |
| Citación esperada | 8/10 (80 %) | 8/10 (80 %) |
| Latencia promedio | 4,7 segundos | 4,9 segundos |
| Latencia máxima | 5,4 segundos | 5,4 segundos |
| Errores técnicos | 0 | 0 |

## 5. Interpretación

Los resultados muestran que ambas condiciones alcanzaron el mismo desempeño en los indicadores automáticos de clasificación, recuperación documental, herramienta de cálculo, formato final de fuentes y citación esperada.

La clasificación y la recuperación documental permanecieron constantes debido a que son componentes independientes de la incorporación de ejemplos al prompt.

La diferencia de 0,2 segundos en la latencia promedio no permite establecer una ventaja significativa de una condición sobre la otra.

No se evidenció una mejora cuantitativa atribuible al few-shot dinámico en los indicadores automáticos utilizados.

## 6. Limitaciones

- El tamaño de la muestra es reducido.
- El modelo generativo no es completamente determinista.
- El evaluador automático no verifica exhaustivamente la estructura ni el respaldo documental de cada afirmación.
- La latencia registrada excluye la recuperación documental compartida e incluye los tiempos asociados al control de solicitudes.
- La coincidencia de métricas agregadas no implica necesariamente que las respuestas individuales sean equivalentes.

## 7. Conclusión

Se implementó y evaluó correctamente el mecanismo de few-shot dinámico sin modificar los pesos del modelo de lenguaje.

Los resultados indican que la incorporación de ejemplos no garantiza una mejora automática en la calidad de las respuestas. El efecto depende de la selección y calidad de los ejemplos, las instrucciones del modelo y la información recuperada mediante RAG.

En las métricas automáticas evaluadas, ambas condiciones presentaron un rendimiento equivalente. Por tanto, no se establece una superioridad general del few-shot dinámico.
# ADR-001: Selección del modelo de lenguaje (modelo base)

- **Fecha:** 28 de noviembre de 2026
- **Estado:** Aceptada
- **Ruta del reto:** Ruta 2 (few-shot dinámico, sin ajuste de pesos)

## Contexto

El agente usa un modelo de lenguaje en tres tareas, y en ninguna otra:

1. **Reescribir** la pregunta como una consulta corta en inglés, porque la mayor parte del corpus está en inglés (`reescribir()` en `src/agent.py`).
2. **Extraer la topología** de una pregunta de cálculo como JSON (`extraer_estructura()`). Los números del resultado los calcula la herramienta en Python, no el modelo.
3. **Redactar** la respuesta de las preguntas de contenido con los fragmentos recuperados, citando `[ID, p. N]`.

El modelo **no clasifica** las preguntas: eso lo hacen las reglas del ADR-003.

Restricciones:

- Entrega el lunes 30 de noviembre de 2026.
- Servidor: VPS de OVH, [COMPLETAR: vCPU, RAM y si tiene GPU].
- La respuesta debe construirse sobre los fragmentos recuperados, no sobre el conocimiento propio del modelo.
- Presupuesto: nivel gratuito de la API de Gemini.

## Alternativas consideradas

| Alternativa | Por qué no |
|---|---|
| **Ruta 1:** ajustar (LoRA) un modelo abierto de 1B a 4B | Exige un dataset de 100 o más ejemplos, entrenamiento, conversión y servirlo en un VPS de al menos 4 vCPU y 8 GB. Demasiado riesgo para el plazo. El propio reto califica en la Ruta 2 si el modelo ajustado no llega a producción. |
| Modelos abiertos grandes disponibles en la API (`gemma-4`, 26B y 31B) | Demasiado grandes para servirlos en el VPS. No se probaron por API. |
| Un modelo de mayor tamaño (familia Pro) | Más latencia y más consumo de cuota. Las tareas (JSON corto y redacción con fragmentos) no lo exigen. [CONFIRMAR: no se probó.] |
| `gemini-2.5-flash` (primera elección) | La API respondió 404: ya no está disponible para cuentas nuevas. |

## Decisión

- **Modelo principal:** `gemini-3.5-flash-lite`.
- **Modelo de respaldo:** `gemini-3.5-flash`, que se usa si el principal lanza cualquier error.
- Temperatura 0,2 y tiempo máximo de 30 s por llamada.
- Los nombres de los modelos están en `.env` (`LLM_MODEL`, `LLM_MODEL_RESPALDO`).
- Toda la comunicación con el proveedor está en `src/llm.py`, la función `generar()`. Es el único archivo que conoce a Gemini.

La elección del modelo «lite» se justifica por la latencia y el consumo de cuota, y por la sencillez de las tareas. La medición de la evaluación v1 dio una latencia media de 4,7 s y una máxima de 22,7 s.

## Consecuencias

**Positivas**

- Cambiar de modelo o de proveedor es editar `.env` o `generar()`. La lógica del agente no cambia.
- El agente recibe el modelo como parámetro (`llm`), de modo que las pruebas automáticas usan un modelo simulado y no gastan cuota.
- Si el modelo falla, el agente responde con un mensaje de error controlado y el bot no se cae.
- Los resultados numéricos de los cálculos no dependen del modelo.

**Negativas y riesgos**

- **Los modelos se retiran.** Lo vivimos con `gemini-2.5-flash`. Por eso el nombre vive en `.env`.
- **Cuota gratuita limitada.** Al construir el banco de ejemplos se observó un límite de 20 solicitudes diarias por modelo, y cada borrador gasta 2 llamadas. El respaldo, al activarse, consume la cuota de otro modelo. Medidas: rotar modelos por variable de entorno y [COMPLETAR: decisión sobre activar facturación con tope de gasto antes de las mediciones finales y la demostración].
- **Tiempo máximo de 30 s.** Siete de los ocho errores al generar los borradores fueron tiempos agotados. Se reintentan.
- **Dependencia de un tercero.** Las preguntas y los fragmentos recuperados se envían a la API de Google. En las trazas el usuario se guarda como un hash, no como su identificador.
- **No es determinista.** Con temperatura 0,2 la misma pregunta puede dar redacciones distintas.

## Revisión

Se revisa esta decisión si cambian los límites de cuota, si el modelo se retira o si la medición de latencia en el VPS es inaceptable.

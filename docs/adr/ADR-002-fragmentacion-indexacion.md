# ADR-002: Estrategia de fragmentación e indexación del corpus

- **Fecha:** 28 de noviembre de 2026
- **Estado:** Aceptada
- **Código:** `src/leer_pdfs.py`, `src/ingesta.py`, `src/rag.py`, `corpus/corpus_config.json`

## Contexto

El agente debe responder con fragmentos de un corpus propio y citar el documento y la **página impresa** de cada afirmación, de modo que cualquiera pueda abrir el libro y verificarla.

El corpus actual tiene cinco fuentes y **1.143 fragmentos** (986 antes de agregar los capítulos 1 a 3 de Fundamentals):

| ID | Fuente | Idioma | Alcance indexado |
|---|---|---|---|
| F01 | AWS Well-Architected, pilar de fiabilidad | es | Definiciones y disponibilidad, sistemas distribuidos, objetivos de disponibilidad |
| F02 | Site Reliability Engineering (Google) | en | Caps. 3 y 4 |
| F03 | Release It!, 2.ª ed. | en | Caps. 4 y 5 |
| F04 | Fundamentals of Software Architecture | en | Caps. 1 a 19 |
| F07 | Software Architecture: The Hard Parts | en | Cap. 1 (vista previa) |

F05 (Azure) y F06 (Nygard, Documenting Architecture Decisions) figuraban en corpus_config.json, pero no tienen PDF en corpus/solo_local/ y no están en el índice. Se retiran del corpus y no intervienen en las mediciones.

Restricciones:

- Los libros no son redistribuibles: los PDF viven en `corpus/solo_local/`, excluida de Git. El repositorio publica la referencia y el procedimiento de carga local.
- El corpus mezcla español e inglés.
- El número de página del visor de PDF no coincide con el impreso, así que cada fuente declara un desfase (`offset_impreso`).

## Alternativas consideradas

| Decisión | Alternativas | Estado |
|---|---|---|
| Tamaño del fragmento | Más pequeño (unos 500 caracteres) o más grande (unos 2.000) | No se compararon variantes. Valor inicial razonable (de uno a dos párrafos). No se compararon otros tamaños. |
| Modelo de embeddings | `multilingual-e5-base` (más preciso, más pesado) o embeddings de una API (cuota y dependencia externa) | No evaluadas |
| Recuperación | Híbrida: filtro léxico más orden vectorial | No implementada; es la mejora identificada (ver consecuencias) |
| Consulta | Buscar solo con la pregunta original | Se descartó por el idioma del corpus |

## Decisión

**Lectura y limpieza**

- Se leen solo los rangos de páginas declarados por fuente, con PyMuPDF.
- Se eliminan encabezados y pies repetidos y se unen las palabras cortadas por guion al final de la línea.

**Fragmentación**

- Fragmentos de unos **1.200 caracteres** con **solape de 200**.
- Se intenta cortar en un punto, pasada la mitad del fragmento, para no partir frases.
- Se descartan los fragmentos de menos de 80 caracteres.
- Cada fragmento conserva sus metadatos: fuente, título, idioma, página PDF y página impresa.

**Indexación**

- Embeddings `intfloat/multilingual-e5-small` con los prefijos `passage:` (al indexar) y `query:` (al buscar), vectores normalizados.
- ChromaDB persistente, con distancia coseno.

**Recuperación**

- **k = 4** fragmentos.
- Se busca con la pregunta original y con su reescritura en inglés. Se unen los resultados sin repetir y se conservan los de menor distancia.
- **Umbral de 0,30:** si el mejor fragmento está más lejos, el agente no responde y lo indica en la traza (`rechazo_por_distancia`). Si el modelo contesta «No encuentro…», se registra `rechazo_por_modelo`.

## Consecuencias

**Resultados de la evaluación (19 preguntas, k = 4)**

| Métrica | v1: corpus inicial | v2: con caps. 1 a 3 de F04 |
|---|---|---|
| Fragmentos indexados | 986 | 1.143 |
| Página esperada entre los 4 recuperados | 9/13 (69 %) | 10/13 (77 %) |
| Cita la fuente y página esperadas | 12/16 | 11/16 |
| Clasificación correcta | 16/16 | 16/16 |
| Rechazos indebidos | 0 | 0 |

La diferencia entre v1 y v2 es de una pregunta, dentro del ruido. Además, v1 es anterior a la corrección del clasificador (ADR-003), así que la comparación no aísla el efecto del corpus.

**Por qué v2.** La pregunta «¿Qué es arquitectura de software?» fue rechazada porque Fundamentals se había indexado desde el capítulo 4. Se amplió el rango a los capítulos 1 a 19. Esto es un ajuste del corpus después de ver un fallo, y por eso se conserva la medición v1.

**Limitaciones conocidas (hallazgo al construir el banco de ejemplos)**

De 86 preguntas, 33 quedaron «sin información». Al revisar qué recuperó el índice:

- La palabra **«antipatrón»** atrae F04 p. 281–282 en primer lugar (8 de las 33), y desplaza a Release It!.
- Varios patrones del final del capítulo 5 de Release It! (Back Pressure, Shed Load, Governor, Let It Crash) casi no recuperan F03, aunque el libro sí está indexado.
- F07 p. 3 aparece como ruido en varias consultas.

La causa probable es que la búsqueda solo por similitud, con un modelo de embeddings pequeño, distingue mal los nombres técnicos aislados. Las distancias de los primeros resultados son muy parecidas (0,15 a 0,18), por lo que el umbral de 0,30 solo descarta lo claramente ajeno.

**Otros efectos**

- Cada pregunta de contenido gasta dos llamadas al modelo (reescritura y redacción).
- Si la reescritura falla, el agente busca solo con la pregunta original, sin avisar.
- El resultado depende de que el desfase de página de cada fuente esté bien declarado.

**Mejora identificada (no implementada).** Añadir un filtro léxico (por ejemplo `where_document` de Chroma con el término exacto) y ordenar por distancia vectorial. Se mediría con `src/evaluar.py` contra la línea base v2.

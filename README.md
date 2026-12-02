# Agente de IA especializado en Arquitectura de Software

Usuario del bot: @Asistente_arq_bot
Enlace directo: https://t.me/Asistente_arq_bot

## 1. Descripción del proyecto

Este proyecto consiste en un agente de inteligencia artificial especializado en arquitectura de software, desarrollado en Python mediante un sistema de recuperación aumentada por generación (RAG), few-shot dinámico y una herramienta propia de cálculo de disponibilidad compuesta.

El agente permite responder preguntas conceptuales, recomendar estilos y patrones arquitectónicos, evaluar compromisos entre atributos de calidad y calcular la disponibilidad de sistemas con componentes en serie, paralelo y estructuras anidadas.

La interacción con el usuario se realiza mediante un bot de Telegram.

## 2. Ruta seleccionada

Ruta 2: Few-shot dinámico.

Se seleccionó esta ruta porque permite adaptar el comportamiento del modelo mediante ejemplos especializados incluidos dinámicamente en el contexto de cada consulta, sin modificar sus pesos ni realizar un proceso de fine-tuning.

El banco contiene 105 ejemplos distribuidos de la siguiente manera:

| Categoría | Cantidad |
|---|---:|
| Conceptuales | 32 |
| Selección de estilos y patrones | 15 |
| Compromisos arquitectónicos | 15 |
| Cálculo de disponibilidad | 43 |
| Total | 105 |

## 3. Objetivo

Implementar un agente capaz de clasificar autónomamente las consultas del usuario, seleccionar una estrategia de respuesta y proporcionar información especializada sustentada en fuentes documentales verificables o resultados de una herramienta de cálculo propia.

## 4. Tecnologías utilizadas

- Python 3.11.
- Gemini API: modelo generativo de lenguaje.
- Sentence Transformers: generación de embeddings.
- multilingual-e5-small: modelo multilingüe de embeddings.
- ChromaDB: almacenamiento y recuperación vectorial.
- Telegram Bot API: canal de comunicación.
- Docker: contenerización.
- Docker Compose: configuración y ejecución del contenedor.
- Pytest: pruebas unitarias.
- Git y GitHub: control de versiones.

## 5. Arquitectura del sistema

El agente se organiza en módulos con responsabilidades independientes:

| Archivo | Responsabilidad |
|---|---|
| src/bot.py | Comunicación con Telegram. |
| src/agent.py | Orquestación y lógica de ejecución. |
| src/clasificador.py | Clasificación de las preguntas mediante reglas. |
| src/rag.py | Recuperación de fragmentos documentales. |
| src/ingesta.py | Fragmentación, generación de embeddings e indexación. |
| src/leer_pdfs.py | Lectura de documentos y metadatos. |
| src/tools.py | Cálculo de disponibilidad compuesta. |
| src/llm.py | Comunicación con los modelos Gemini. |
| src/banco.py | Gestión del banco de ejemplos. |
| src/evaluar.py | Evaluación del comportamiento del agente. |
| tests/ | Pruebas unitarias. |
| docs/adr/ | Registros de decisiones arquitectónicas. |
| docs/trazas/ | Evidencias de las decisiones del agente. |

## 6. Lógica de decisión

El agente normaliza el texto recibido y aplica reglas secuenciales para determinar el tipo de pregunta y la acción correspondiente.

| Tipo | Acción |
|---|---|
| Conceptual | Recuperación RAG. |
| Selección de estilo o patrón | Recuperación RAG. |
| Compromisos arquitectónicos | Recuperación RAG. |
| Cálculo | Ejecución de la herramienta propia. |
| Saludo o ayuda | Respuesta directa. |

Cuando ninguna regla específica coincide, el agente intenta recuperar información del corpus.

Las decisiones se registran mediante trazas en formato JSONL.

## 7. Sistema RAG

El corpus documentado contiene cinco fuentes especializadas y 1.143 fragmentos indexados en su segunda versión.

Los documentos se dividen en fragmentos de aproximadamente 1.200 caracteres, con un solapamiento de 200 caracteres.

Se utiliza el modelo intfloat/multilingual-e5-small para generar representaciones vectoriales normalizadas, almacenadas en ChromaDB mediante distancia coseno.

El agente realiza una búsqueda con la pregunta original y otra con una consulta reescrita en inglés. Posteriormente, combina los resultados, elimina duplicados y selecciona los cuatro fragmentos más cercanos (Top-K = 4).

El umbral máximo de distancia del mejor fragmento es 0,30.

Las respuestas documentales deben incluir citas con el formato [ID de fuente, p. número].

Las referencias completas, restricciones de licencia y procedimientos de carga se encuentran en corpus/FUENTES.md.

Los PDF protegidos por derechos de autor no se distribuyen mediante el repositorio.
8. Few-shot dinámico
El agente selecciona ejemplos del banco de acuerdo con la categoría asignada por el clasificador.

Dentro de cada categoría, los ejemplos se ordenan por similitud léxica mediante el índice de Jaccard.

Para las consultas documentales se seleccionan dos ejemplos y para las consultas de cálculo se seleccionan hasta tres.

Los ejemplos se incorporan al prompt de cada petición. Los pesos del modelo permanecen sin modificaciones.

El banco de ejemplos orienta el comportamiento y formato de las respuestas, mientras que el corpus RAG proporciona el contenido documental.
9. Herramienta de disponibilidad
La herramienta implementa las siguientes fórmulas:

Componentes en serie:

A = A1 × A2 × ... × An

Componentes en paralelo:

A = 1 − (1 − A1) × (1 − A2) × ... × (1 − An)

La herramienta admite estructuras anidadas, valida los tipos de datos y limita la profundidad de la estructura.

El modelo de lenguaje interpreta la pregunta y genera una estructura JSON. El cálculo matemático se realiza en Python.

Las fórmulas suponen independencia entre las disponibilidades de los componentes.
10. Instalación local
Clonar el repositorio:
git clone https://github.com/DavidEsarg/agente-arquitectura.git
cd agente-arquitectura
Crear un entorno virtual:
python3 -m venv .venv
source .venv/bin/activate
Instalar dependencias:
python -m pip install -r requirements.txt
Crear el archivo de configuración:
cp .env.example .env
Configurar las variables TELEGRAM_BOT_TOKEN, GEMINI_API_KEY, LLM_MODEL y LLM_MODEL_RESPALDO en el archivo .env.

Las credenciales no deben publicarse en GitHub.
11. Carga del corpus
Obtener legítimamente los documentos indicados en corpus/FUENTES.md y ubicarlos en corpus/solo_local/ utilizando los nombres establecidos en corpus/corpus_config.json.

Verificar la lectura:
python src/leer_pdfs.py
Construir el índice vectorial:
python src/ingesta.py
Probar la recuperación:
python src/rag.py "¿Qué es el patrón circuit breaker?"
12. Ejecución
Para probar el agente desde la terminal:
python src/agent.py "¿Qué es un presupuesto de errores?"
Para iniciar el bot de Telegram:
python src/bot.py
Para ejecutar mediante Docker Compose, con el corpus previamente indexado:
docker compose up -d --build
Consultar el estado del contenedor:
docker compose ps
Consultar los registros:
docker compose logs --tail=100 bot
13. Pruebas y evaluación
Ejecutar las pruebas unitarias: El 1 de diciembre de 2026 se ejecutaron 68 pruebas unitarias mediante Pytest, obteniendo un resultado de 68 pruebas aprobadas y 0 fallidas.

Se incorporaron casos límite para validar componentes con disponibilidad del 0 % y del 100 %, tanto en configuraciones en serie como en paralelo.

El resultado corresponde a una tasa de aprobación del 100 % de las pruebas ejecutadas.
python -m pytest -v
Ejecutar el conjunto de evaluación:
python src/evaluar.py
Ejecutar la comparación con ejemplos:
python src/evaluar.py data/comparacion.json
Ejecutar la comparación sin ejemplos:
python src/evaluar.py data/comparacion.json --sin-ejemplos
El conjunto de evaluación contiene 19 preguntas, incluyendo consultas conceptuales, selección de estilos, compromisos arquitectónicos, cálculos y preguntas fuera del corpus.

El banco de ejemplos, el conjunto de evaluación y las preguntas de comparación se encuentran almacenados en archivos independientes.

La separación debe verificarse mediante revisión de coincidencias literales y reformulaciones semánticas. El procedimiento y sus resultados deberán documentarse antes de considerar definitiva la comparación.

Se implementó un procedimiento de verificación de separación de datos mediante normalización textual, detección de coincidencias exactas y similitud léxica utilizando el índice de Jaccard.

Se realizaron 3.045 comparaciones, obteniendo cero coincidencias exactas y ocho pares candidatos a revisión manual. Entre los ocho pares revisados no se identificaron reformulaciones equivalentes.

El procedimiento, sus resultados y sus limitaciones se encuentran documentados en docs/separacion_datos.md.
14. Resultados experimentales registrados
La evaluación inicial contiene 986 fragmentos. La versión ampliada contiene 1.143.
Indicador	Corpus inicial	Corpus ampliado
Recuperación exacta	69 %	77 %
Recuperación con tolerancia de una página	77 %	85 %
Clasificación correcta	100 %	100 %
Latencia promedio	4,7 s	2,4 sComparación registrada el 30 de noviembre de 2026:
Indicador	Con ejemplos	Sin ejemplos
Clasificación correcta	100 %	100 %
Recuperación exacta	50 %	50 %
Herramienta correcta	100 %	100 %
Formato final de fuentes	60 %	90 %
Citación esperada	40 %	50 %
Latencia promedio	2,3 s	2,4 sLos resultados no demuestran una mejora general por el uso de few-shot dinámico. La comparación presenta limitaciones metodológicas, debido a que las condiciones se ejecutaron independientemente.

## Resultados finales

Evaluación realizada el 1 de diciembre de 2026.

| Indicador | Resultado |
|---|---:|
| Clasificación correcta | 100 % |
| Recuperación documental Top-K | 77 % |
| Herramienta de cálculo | 100 % |
| Rechazo fuera del corpus | 100 % |
| Formato final de fuentes | 94 % |
| Citación esperada | 81 % |
| Latencia promedio | 9,3 segundos |
| Latencia máxima | 11,4 segundos |

La comparación controlada del few-shot dinámico se realizó mediante diez preguntas bajo dos condiciones, con ejemplos y sin ejemplos, generando veinte respuestas sin errores técnicos.

Ambas condiciones alcanzaron los mismos resultados en los indicadores automáticos evaluados.

La documentación completa se encuentra en:

- docs/evaluacion_final.md
- docs/comparacion_final.md
- docs/criterio_comparacion.md
- docs/separacion_datos.md

Los resultados experimentales completos se conservan en la carpeta data/.
15. Decisiones de arquitectura
- ADR-001: Selección del modelo de lenguaje.
- ADR-002: Estrategia de fragmentación e indexación.
- ADR-003: Lógica de decisión.
Los documentos se encuentran en docs/adr/.
16. Seguridad
Las credenciales se gestionan mediante variables de entorno.

El archivo .env está excluido del control de versiones.

Los identificadores de usuarios se transforman mediante una función hash antes de almacenarse en las trazas. Las preguntas y respuestas se conservan como texto.
17. Limitaciones
- Dependencia de la disponibilidad y cuota de la API de Gemini.
- Posibles errores en la interpretación de topologías de cálculo.
- Posibles errores en la clasificación de consultas ambiguas.
- Recuperación documental imperfecta.
- Las citas generadas requieren mecanismos adicionales de validación.
- El few-shot dinámico aumenta la cantidad de información enviada al modelo y no garantiza una mejora en todas las respuestas.
18. Despliegue
El proyecto está preparado para ejecutarse en un VPS mediante Docker y Docker Compose.

Las características del servidor, el estado del contenedor y las evidencias de funcionamiento deberán documentarse en docs/evidencias/ una vez verificado el despliegue.

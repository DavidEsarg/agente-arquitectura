
import json
import os
import copy
from pathlib import Path
from unittest.mock import patch
from dotenv import load_dotenv

import agent

from evaluar import evaluar_pregunta, resumen

load_dotenv()

RAIZ = Path(__file__).resolve().parent.parent

# Durante el experimento se fija un solo modelo.
modelo = os.getenv("LLM_MODEL")

if not modelo:
    raise RuntimeError("Configura LLM_MODEL en .env")

os.environ["LLM_MODELOS"] = modelo

from llm import generar
from rag import buscar

preguntas = json.loads(
    (RAIZ / "data/comparacion.json").read_text(
        encoding="utf-8"
    )
)

banco = agent.cargar_banco()

resultados = {
    "modelo": modelo,
    "top_k": agent.K,
    "con_ejemplos": [],
    "sin_ejemplos": [],
    "trazas": []
}

for i, item in enumerate(preguntas, 1):

    pregunta = item["pregunta"]
    clasificacion = agent.clasificar(pregunta)

    print(f"\n[{i}/10] {pregunta}", flush=True)

    # Recuperar los fragmentos una sola vez.
    if clasificacion["accion"] == "rag":
        fragmentos, consulta = agent.recuperar(
            pregunta, buscar, generar
        )
    else:
        fragmentos, consulta = [], None

    def recuperar_fijo(*args, **kwargs):
        return copy.deepcopy(fragmentos), consulta

    # Alternar el orden para reducir el efecto
    # del calentamiento o del orden de ejecución.
    condiciones = [
        ("con_ejemplos", banco),
        ("sin_ejemplos", [])
    ]

    if i % 2 == 0:
        condiciones.reverse()

    for condicion, ejemplos in condiciones:

        with patch.object(
            agent,
            "recuperar",
            side_effect=recuperar_fijo
        ):

            respuesta, traza = agent.responder(
                pregunta,
                llm=generar,
                buscar=buscar,
                banco=ejemplos,
                ruta_trazas=(
                    RAIZ / "data/trazas_comparacion.jsonl"
                )
            )

        resultado = evaluar_pregunta(
            item, respuesta, traza
        )

        resultados[condicion].append(resultado)

        resultados["trazas"].append({
            "id": item["id"],
            "condicion": condicion,
            "traza": traza
        })

        print(condicion, ":", respuesta)

resultados["resumen_con"] = resumen(
    resultados["con_ejemplos"]
)

resultados["resumen_sin"] = resumen(
    resultados["sin_ejemplos"]
)

destino = RAIZ / "data/comparacion_controlada.json"

destino.write_text(
    json.dumps(
        resultados,
        ensure_ascii=False,
        indent=2
    ),
    encoding="utf-8"
)

print("\nResultados con ejemplos:")
print(resultados["resumen_con"])

print("\nResultados sin ejemplos:")
print(resultados["resumen_sin"])

print("\nResultados guardados en:", destino)

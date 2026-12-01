
import json
import re
import unicodedata
from pathlib import Path

# Ubicación de la raíz del proyecto.
RAIZ = Path(__file__).resolve().parent.parent

# Cargar el banco de ejemplos.
with open(
    RAIZ / "data/banco_ejemplos.jsonl",
    encoding="utf-8"
) as archivo:
    banco = [
        json.loads(linea)
        for linea in archivo
        if linea.strip()
    ]

# Cargar los conjuntos independientes.
evaluacion = json.loads(
    (RAIZ / "data/evaluacion.json").read_text(
        encoding="utf-8"
    )
)

comparacion = json.loads(
    (RAIZ / "data/comparacion.json").read_text(
        encoding="utf-8"
    )
)


def normalizar(texto):
    """Normaliza el texto para facilitar la comparación."""
    texto = texto.lower()
    texto = unicodedata.normalize("NFD", texto)

    texto = "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )

    texto = re.sub(r"[^\w\s]", " ", texto)

    return " ".join(texto.split())


def similitud(a, b):
    """Calcula el índice de Jaccard."""
    palabras_a = set(normalizar(a).split())
    palabras_b = set(normalizar(b).split())

    union = palabras_a | palabras_b
    interseccion = palabras_a & palabras_b

    return len(interseccion) / len(union) if union else 0


exactas = []
candidatas = []

for pregunta in evaluacion + comparacion:

    for ejemplo in banco:

        p = pregunta["pregunta"]
        e = ejemplo["pregunta"]

        if normalizar(p) == normalizar(e):
            exactas.append((p, e))

        elif similitud(p, e) >= 0.55:
            candidatas.append(
                (pregunta["id"], p, e, similitud(p, e))
            )


print("\n=== VERIFICACIÓN DE SEPARACIÓN ===")
print("Ejemplos:", len(banco))
print("Preguntas de evaluación:", len(evaluacion))
print("Preguntas de comparación:", len(comparacion))
print("Coincidencias exactas:", len(exactas))

for p, e in exactas:
    print("\nEvaluación:", p)
    print("Banco:", e)

print("\nCandidatas para revisión manual:", len(candidatas))

for identificador, p, e, puntuacion in sorted(
    candidatas,
    key=lambda x: x[3],
    reverse=True
):
    print(f"\nID: {identificador}")
    print(f"Similitud: {puntuacion:.2f}")
    print("Evaluación:", p)
    print("Banco:", e)

print(
    "\nLa ausencia de coincidencias literales no "
    "garantiza la ausencia de reformulaciones. "
    "Se requiere revisión semántica manual."
)

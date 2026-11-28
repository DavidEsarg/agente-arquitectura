"""Lógica de decisión del agente.

Recibe la pregunta del usuario y decide DOS cosas:
  1. tipo:   conceptual | seleccion | compromisos | calculo | saludo
  2. accion: rag | herramienta | directo

Las reglas se evalúan EN ORDEN y gana la primera que se cumple.
"""
import re
import unicodedata

# ---------- listas de señales (texto ya normalizado: minúsculas y sin tildes) ----------
# Un cálculo necesita un verbo que lo pida o una estructura de componentes.
# La palabra "disponibilidad" sola NO basta (podría ser una pregunta conceptual).
VERBOS_CALCULO = [
    "calcul", "cuanto", "cuantas horas", "cuantos minutos", "cual es la disponibilidad",
    "disponibilidad total",
]
ESTRUCTURA_CALCULO = ["en serie", "en paralelo", "redundan", "replica", "dependencias"]
PALABRAS_COMPROMISOS = [
    "ventaja", "desventaja", "trade-off", "tradeoff", "trade off", "compromiso",
    "versus", " vs ", "diferencia", "compar", "pros y contras", "sacrific",
]
PALABRAS_SELECCION = [
    "cuando conviene", "cuando usar", "cuando se usa", "cuando deberia",
    "que estilo", "que patron", "que arquitectura", "cual estilo", "cual patron",
    "deberia usar", "debo usar", "elegir", "escoger", "recomiend", "adecuad", "conviene",
]
PALABRAS_CONCEPTUAL = [
    "que es", "que son", "define", "definicion", "explica", "en que consiste",
    "para que sirve", "que significa", "describe",
]
SALUDOS = [
    "hola", "buenas", "buenos dias", "buenas tardes", "buenas noches", "hey",
    "gracias", "muchas gracias", "ayuda", "start", "help", "quien eres",
    "que puedes hacer", "que haces",
]

# Un número que parece una disponibilidad: "99.9%", "99,5 %", "0.999", "99.95"
PATRON_DISPONIBILIDAD = re.compile(r"\b\d{1,3}(?:[.,]\d+)?\s*%|\b0[.,]9\d*\b|\b9\d[.,]\d+\b")


def normalizar(texto):
    """Minúsculas, sin tildes y sin signos de puntuación, para comparar fácil."""
    texto = texto.lower().strip()
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = re.sub(r"[^\w\s%.,/-]", " ", texto)
    return " ".join(texto.split())


def _contiene(texto, lista):
    return any(p in texto for p in lista)


def clasificar(pregunta):
    t = " " + normalizar(pregunta) + " "
    t_simple = t.strip()

    # Regla 1: cálculo. Hay un número de disponibilidad Y (un verbo de cálculo
    # o una estructura de componentes en serie/paralelo).
    if PATRON_DISPONIBILIDAD.search(t) and (
            _contiene(t, VERBOS_CALCULO) or _contiene(t, ESTRUCTURA_CALCULO)):
        return {"tipo": "calculo", "accion": "herramienta", "regla": "R1_calculo",
                "razon": "Contiene un valor de disponibilidad y pide un cálculo o describe componentes"}

    # Regla 2: saludo o ayuda. Toda la frase es un saludo, sin contenido técnico.
    if t_simple.strip(" .,!?/") in SALUDOS:
        return {"tipo": "saludo", "accion": "directo", "regla": "R2_saludo",
                "razon": "La frase completa es un saludo o una petición de ayuda"}

    # Regla 3: compromisos entre atributos de calidad.
    if _contiene(t, PALABRAS_COMPROMISOS):
        return {"tipo": "compromisos", "accion": "rag", "regla": "R3_compromisos",
                "razon": "Pide comparar o evaluar ventajas y desventajas"}

    # Regla 4: selección de estilo o patrón.
    if _contiene(t, PALABRAS_SELECCION):
        return {"tipo": "seleccion", "accion": "rag", "regla": "R4_seleccion",
                "razon": "Pregunta cuándo o cuál estilo o patrón usar"}

    # Regla 5: pregunta conceptual.
    if _contiene(t, PALABRAS_CONCEPTUAL):
        return {"tipo": "conceptual", "accion": "rag", "regla": "R5_conceptual",
                "razon": "Pide una definición o explicación"}

    # Regla 6 (por defecto): se trata como conceptual y se marca con baja confianza.
    return {"tipo": "conceptual", "accion": "rag", "regla": "R6_por_defecto",
            "razon": "Ninguna regla coincidió; se busca en el corpus"}
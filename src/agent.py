
import hashlib
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from clasificador import clasificar, normalizar
from tools import calcular_disponibilidad

RAIZ = Path(__file__).resolve().parent.parent
RUTA_BANCO = RAIZ / "data" / "banco_ejemplos.jsonl"
RUTA_TRAZAS = RAIZ / "data" / "trazas.jsonl"

K = 4                      # fragmentos que se recuperan por pregunta (Top-K)
UMBRAL_DISTANCIA = 0.30    # si el mejor fragmento está más lejos, no se responde
EJEMPLOS_POR_TIPO = 2      # ejemplos que se pegan en el prompt

MSG_SALUDO = (
    "Hola. Soy un asistente de arquitectura de software. Puedo explicar conceptos, "
    "ayudarte a elegir estilos o patrones, comparar compromisos y calcular la "
    "disponibilidad de sistemas en serie y en paralelo. Respondo con fuentes del corpus."
)
MSG_SIN_INFO = (
    "No encuentro esa información en el corpus. Puedo ayudarte con conceptos, estilos y "
    "patrones de arquitectura, compromisos entre atributos de calidad y cálculos de "
    "disponibilidad."
)
MSG_CALCULO_FALLO = (
    "No pude identificar los componentes. Indícalos con su disponibilidad y si van en "
    "serie o en paralelo, por ejemplo: «3 servicios al 99,9 % en serie»."
)
MSG_ERROR = "Tuve un problema técnico al responder. Intenta de nuevo en un momento."


# ---------- conexiones reales (se importan solo al usarlas) ----------
def _llm_real(prompt):
    from llm import generar
    return generar(prompt)


def _buscar_real(consulta, k):
    from rag import buscar
    return buscar(consulta, k)


# ---------- banco de ejemplos (few-shot dinámico) ----------
def cargar_banco(ruta=RUTA_BANCO):
    if not Path(ruta).exists():
        return []
    banco = []
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if linea:
                banco.append(json.loads(linea))
    return banco


def _palabras(texto):
    return {p for p in normalizar(texto).split() if len(p) > 3}


def elegir_ejemplos(tipo, pregunta, banco, n=EJEMPLOS_POR_TIPO):
    """Los n ejemplos del mismo tipo cuya pregunta se parece más a la nueva."""
    candidatos = [e for e in banco if e.get("tipo") == tipo]
    base = _palabras(pregunta)

    def parecido(e):
        otras = _palabras(e["pregunta"])
        union = base | otras
        return len(base & otras) / len(union) if union else 0

    candidatos.sort(key=parecido, reverse=True)
    return candidatos[:n]


# ---------- RAG ----------
def reescribir(pregunta, llm):
    """Convierte la pregunta en una consulta corta en inglés (mejora la búsqueda)."""
    prompt = (
        "Convierte la pregunta en una consulta de búsqueda corta, en inglés, con los "
        "términos técnicos de arquitectura de software (máximo 12 palabras). "
        "Responde solo con la consulta, sin explicaciones.\n\nPregunta: " + pregunta
    )
    try:
        consulta = llm(prompt).strip().strip('"')
        return consulta or None
    except Exception:
        return None



def recuperar(pregunta, buscar, llm, k=K):
    """
    Recuperación ampliada con reordenamiento léxico.

    Combina la consulta original y la consulta en inglés,
    recupera más candidatos y prioriza los fragmentos
    que contienen términos relevantes de la pregunta.
    """

    consulta_en = reescribir(pregunta, llm)

    consultas = [pregunta]

    if consulta_en:
        consultas.append(consulta_en)

    mejores = {}

    # Recuperar más candidatos antes de elegir el Top-K.
    for consulta in consultas:
        for fr in buscar(consulta, k * 3):

            clave = (
                fr["fuente_id"],
                fr["pagina_pdf"],
                fr["texto"][:60]
            )

            if (
                clave not in mejores
                or fr["distancia"] < mejores[clave]["distancia"]
            ):
                mejores[clave] = fr

    palabras_vacias = {
        "que", "como", "cual", "para", "una", "uno",
        "del", "los", "las", "por", "con", "son",
        "the", "what", "how", "and", "for",
        "does", "software", "architecture",
        "arquitectura", "patron", "pattern"
    }

    terminos = set()

    for consulta in consultas:
        terminos.update(
            palabra
            for palabra in normalizar(consulta).split()
            if len(palabra) >= 3
            and palabra not in palabras_vacias
        )

    def puntuar(fragmento):

        texto = set(
            normalizar(fragmento["texto"]).split()
        )

        coincidencias = terminos & texto

        proporcion = (
            len(coincidencias) / len(terminos)
            if terminos else 0
        )

        # Una distancia menor representa mayor relevancia.
        # La coincidencia léxica aporta una bonificación.
        puntuacion = (
            fragmento["distancia"]
            - 0.08 * proporcion
        )

        return puntuacion

    fragmentos = sorted(
        mejores.values(),
        key=puntuar
    )[:k]

    return fragmentos, consulta_en



def armar_prompt_rag(pregunta, fragmentos, ejemplos):
    partes = [
        "Eres un asistente de arquitectura de software. Reglas:",
        "1. Responde SOLO con la información de los FRAGMENTOS. No uses conocimiento propio.",
        "2. Cita cada afirmación con [ID, p. N], usando los datos del fragmento.",
        '3. Si los fragmentos no contienen la respuesta, responde exactamente: '
        '"No encuentro esa información en el corpus."',
        '4. Formato: una respuesta de 3 a 6 líneas y al final una línea "Fuentes: ..." '
        "con las citas usadas.",
        "5. Responde en español.",
        "",
    ]
    if ejemplos:
        partes.append("EJEMPLOS DEL FORMATO ESPERADO:")
        for e in ejemplos:
            partes.append(f"Pregunta: {e['pregunta']}\nRespuesta: {e['respuesta']}\n")
    partes.append("FRAGMENTOS:")
    for fr in fragmentos:
        partes.append(f"[{fr['fuente_id']}, p. {fr['pagina_impresa']}] {fr['texto']}\n")
    partes.append(f"PREGUNTA: {pregunta}\nRESPUESTA:")
    return "\n".join(partes)


# ---------- herramienta ----------
def extraer_estructura(pregunta, ejemplos, llm):
    """El modelo convierte la pregunta en un JSON de componentes; luego se valida."""
    partes = [
        "Convierte la pregunta en un JSON con la forma "
        '{"tipo": "serie" o "paralelo", "componentes": [número o JSON anidado]}. '
        "Los números son disponibilidades (0.999 o 99.9). "
        "Si hay N componentes iguales, repite el número N veces. "
        "Responde SOLO con el JSON.",
        "",
    ]
    for e in ejemplos:
        partes.append(f"Pregunta: {e['pregunta']}\nJSON: {e['respuesta']}\n")
    partes.append(f"Pregunta: {pregunta}\nJSON:")
    texto = llm("\n".join(partes))
    texto = re.sub(r"```(?:json)?", "", texto).strip()
    inicio, fin = texto.find("{"), texto.rfind("}")
    if inicio == -1 or fin == -1:
        return None
    try:
        return json.loads(texto[inicio:fin + 1])
    except json.JSONDecodeError:
        return None


def formatear_calculo(r):
    return (
        f"Disponibilidad total: {r['porcentaje']} % "
        f"(unas {r['caida_horas_anio']} horas de caída al año, {r['caida_minutos_anio']} min).\n"
        "Fórmulas: en serie A = A1 × A2 × … × An; "
        "en paralelo A = 1 − (1−A1) × (1−A2) × … × (1−An).\n"
        "Fuentes: [F01, p. 11-12]"
    )


# ---------- trazas ----------
def guardar_traza(traza, ruta=RUTA_TRAZAS):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "a", encoding="utf-8") as f:
        f.write(json.dumps(traza, ensure_ascii=False) + "\n")


# ---------- caminos de decisión ----------
def _via_herramienta(pregunta, traza, banco, llm):
    ejemplos = elegir_ejemplos("calculo", pregunta, banco, n=3)
    traza["ejemplos_usados"] = [e["id"] for e in ejemplos]
    estructura = extraer_estructura(pregunta, ejemplos, llm)
    traza["herramienta"] = {"nombre": "calcular_disponibilidad", "entrada": estructura}
    if estructura is None:
        traza["herramienta"]["salida"] = {"ok": False, "error": "No se pudo extraer la estructura"}
        return MSG_CALCULO_FALLO
    resultado = calcular_disponibilidad(estructura)
    traza["herramienta"]["salida"] = resultado
    if not resultado["ok"]:
        return f"No pude calcularlo: {resultado['error']}. " + MSG_CALCULO_FALLO
    return formatear_calculo(resultado)



def _via_rag(pregunta, clas, traza, banco, llm, buscar):

    fragmentos, consulta_en = recuperar(
        pregunta, buscar, llm
    )

    traza["consulta_reescrita"] = consulta_en

    traza["fragmentos"] = [
        {
            "fuente_id": f["fuente_id"],
            "pagina_impresa": f["pagina_impresa"],
            "distancia": f["distancia"]
        }
        for f in fragmentos
    ]

    # Verificar que existan fragmentos relevantes.
    if not fragmentos or min(
        f["distancia"] for f in fragmentos
    ) > UMBRAL_DISTANCIA:

        traza["decision_final"] = "rechazo_por_distancia"
        return MSG_SIN_INFO

    # Seleccionar ejemplos según el tipo de pregunta.
    ejemplos = elegir_ejemplos(
        clas["tipo"], pregunta, banco
    )

    traza["ejemplos_usados"] = [
        e["id"] for e in ejemplos
    ]

    traza["decision_final"] = "respuesta_con_fragmentos"

    # Construir el prompt y generar la respuesta.
    prompt = armar_prompt_rag(
        pregunta, fragmentos, ejemplos
    )

    respuesta = llm(prompt).strip()

    # Eliminar el prefijo "Respuesta:" si aparece.
    respuesta = re.sub(
        r"^\s*respuesta:\s*",
        "",
        respuesta,
        flags=re.IGNORECASE
    )

    # Controlar el rechazo generado por el modelo.
    if respuesta.lower().startswith("no encuentro"):

        traza["decision_final"] = "rechazo_por_modelo"
        return MSG_SIN_INFO

    return respuesta



def responder(pregunta, usuario=None, llm=None, buscar=None, banco=None,
              ruta_trazas=RUTA_TRAZAS):
    """Devuelve (respuesta, traza). Las funciones llm y buscar se pueden reemplazar en pruebas."""
    llm = llm or _llm_real
    buscar = buscar or _buscar_real
    banco = cargar_banco() if banco is None else banco
    inicio = time.time()

    clas = clasificar(pregunta)
    traza = {
        "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "usuario": hashlib.sha256(str(usuario).encode()).hexdigest()[:10] if usuario else None,
        "pregunta": pregunta,
        "clasificacion": clas,
    }
    try:
        if clas["accion"] == "directo":
            traza["decision_final"] = "respuesta_directa"
            respuesta = MSG_SALUDO
        elif clas["accion"] == "herramienta":
            traza["decision_final"] = "herramienta"
            respuesta = _via_herramienta(pregunta, traza, banco, llm)
        else:
            respuesta = _via_rag(pregunta, clas, traza, banco, llm, buscar)
    except Exception as e:
        traza["error"] = f"{type(e).__name__}: {e}"
        respuesta = MSG_ERROR

    traza["respuesta"] = respuesta
    traza["latencia_s"] = round(time.time() - inicio, 2)
    guardar_traza(traza, ruta_trazas)
    return respuesta, traza


if __name__ == "__main__":
    import sys
    pregunta = " ".join(sys.argv[1:]) or "¿Qué es un presupuesto de errores?"
    respuesta, traza = responder(pregunta)
    print(f"\n{respuesta}\n")
    print("--- traza ---")
    print("regla:", traza["clasificacion"]["regla"], "| tipo:", traza["clasificacion"]["tipo"])
    for f in traza.get("fragmentos", []):
        print(f'  [{f["fuente_id"]}, p. {f["pagina_impresa"]}] distancia {f["distancia"]}')
    print("latencia:", traza["latencia_s"], "s")
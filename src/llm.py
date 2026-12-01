
import os
import time
import threading

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

_cliente = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(timeout=30000),   # 30 s por llamada (en milisegundos)
)
_CONFIG = types.GenerateContentConfig(temperature=0.2)

# Control de frecuencia de solicitudes a Gemini.
INTERVALO_MINIMO = 5.0
_ultima_solicitud = None
_bloqueo = threading.Lock()


def esperar_cuota():
    global _ultima_solicitud

    with _bloqueo:
        if _ultima_solicitud is not None:
            transcurrido = (
                time.monotonic() - _ultima_solicitud
            )

            espera = INTERVALO_MINIMO - transcurrido

            if espera > 0:
                time.sleep(espera)

        _ultima_solicitud = time.monotonic()


def _llamar(modelo, prompt):
    esperar_cuota()

    r = _cliente.models.generate_content(
        model=modelo,
        contents=prompt,
        config=_CONFIG
    )

    return r.text or ""


def _modelos():
    """Modelos en orden de preferencia.

    LLM_MODELOS="a,b,c" tiene prioridad; si no existe se usan LLM_MODEL y LLM_MODEL_RESPALDO.
    """
    lista = os.getenv("LLM_MODELOS")
    if lista:
        return [m.strip() for m in lista.split(",") if m.strip()]
    return [m for m in (os.getenv("LLM_MODEL"), os.getenv("LLM_MODEL_RESPALDO")) if m]


def generar(prompt):
    """Pide una respuesta al primer modelo; si falla (cuota, tiempo, saturación) prueba el siguiente."""
    ultimo_error = None
    for modelo in _modelos():
        try:
            return _llamar(modelo, prompt)
        except Exception as e:
            ultimo_error = e
    raise ultimo_error or RuntimeError("No hay modelos configurados: define LLM_MODELOS o LLM_MODEL")


if __name__ == "__main__":
    print(generar("Responde solo con la palabra: listo"))
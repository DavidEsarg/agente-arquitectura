"""Conexión con el modelo de lenguaje (Gemini). Es el único archivo que conoce al proveedor."""
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

_cliente = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(timeout=30000),   # 30 s por llamada (en milisegundos)
)
_CONFIG = types.GenerateContentConfig(temperature=0.2)


def _llamar(modelo, prompt):
    r = _cliente.models.generate_content(model=modelo, contents=prompt, config=_CONFIG)
    return r.text or ""


def generar(prompt):
    """Pide una respuesta al modelo principal; si falla, prueba con el de respaldo."""
    principal = os.getenv("LLM_MODEL")
    respaldo = os.getenv("LLM_MODEL_RESPALDO")
    try:
        return _llamar(principal, prompt)
    except Exception:
        if not respaldo:
            raise
        return _llamar(respaldo, prompt)


if __name__ == "__main__":
    print(generar("Responde solo con la palabra: listo"))
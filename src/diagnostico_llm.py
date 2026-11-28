import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
cliente = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(timeout=25000),   # 25 segundos (en milisegundos)
)

actual = os.getenv("LLM_MODEL")
nombres = []
for m in cliente.models.list():
    n = m.name.replace("models/", "")
    if any(x in n for x in ("image", "tts", "live", "audio", "embedding", "robotics", "computer")):
        continue
    if "flash" in n or "lite" in n:
        nombres.append(n)
if actual in nombres:
    nombres.remove(actual)
nombres = ([actual] if actual else []) + nombres[:7]

print(f"Probando {len(nombres)} modelos (máximo 25 s cada uno)\n")
for n in nombres:
    t = time.time()
    try:
        r = cliente.models.generate_content(model=n, contents="Responde solo: ok")
        pensados = getattr(r.usage_metadata, "thoughts_token_count", None)
        print(f"{n}: {round(time.time() - t, 1)} s | respuesta={r.text.strip()[:20]!r} | tokens de razonamiento={pensados}")
    except Exception as e:
        print(f"{n}: {round(time.time() - t, 1)} s | ERROR {type(e).__name__}: {str(e)[:120]}")
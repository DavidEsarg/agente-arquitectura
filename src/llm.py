import os
from dotenv import load_dotenv
from google import genai

load_dotenv()
_cliente = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODELO = os.getenv("LLM_MODEL")


def generar(prompt, sistema=None):
    """Única función que habla con el modelo. Cambiar de proveedor = cambiar solo esto."""
    config = {"system_instruction": sistema} if sistema else None
    r = _cliente.models.generate_content(
        model=MODELO, contents=prompt, config=config
    )
    return r.text


if __name__ == "__main__":
    print(generar("Responde solo con la palabra: listo"))

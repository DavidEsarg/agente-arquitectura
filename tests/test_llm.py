import importlib
import sys
import types

import pytest


@pytest.fixture
def llm(monkeypatch):
    """Importa llm.py con paquetes simulados: no necesita llave ni red."""
    google = types.ModuleType("google")
    genai = types.ModuleType("google.genai")
    tipos = types.ModuleType("google.genai.types")
    genai.Client = lambda **kw: object()
    tipos.HttpOptions = lambda **kw: None
    tipos.GenerateContentConfig = lambda **kw: None
    genai.types = tipos
    google.genai = genai
    dotenv = types.ModuleType("dotenv")
    dotenv.load_dotenv = lambda *a, **k: None
    for nombre, modulo in [("google", google), ("google.genai", genai),
                           ("google.genai.types", tipos), ("dotenv", dotenv)]:
        monkeypatch.setitem(sys.modules, nombre, modulo)
    sys.modules.pop("llm", None)
    modulo_llm = importlib.import_module("llm")
    yield modulo_llm
    sys.modules.pop("llm", None)


def simular(llm, monkeypatch, fallan):
    llamados = []

    def falso(modelo, prompt):
        llamados.append(modelo)
        if modelo in fallan:
            raise RuntimeError(f"429 en {modelo}")
        return f"respuesta de {modelo}"

    monkeypatch.setattr(llm, "_llamar", falso)
    return llamados


def test_usa_el_primer_modelo_de_la_lista(llm, monkeypatch):
    monkeypatch.setenv("LLM_MODELOS", "a, b ,c")
    llamados = simular(llm, monkeypatch, fallan=set())
    assert llm.generar("x") == "respuesta de a" and llamados == ["a"]


def test_pasa_al_siguiente_cuando_uno_falla(llm, monkeypatch):
    monkeypatch.setenv("LLM_MODELOS", "a,b,c")
    llamados = simular(llm, monkeypatch, fallan={"a", "b"})
    assert llm.generar("x") == "respuesta de c" and llamados == ["a", "b", "c"]


def test_si_todos_fallan_lanza_el_ultimo_error(llm, monkeypatch):
    monkeypatch.setenv("LLM_MODELOS", "a,b")
    simular(llm, monkeypatch, fallan={"a", "b"})
    with pytest.raises(RuntimeError, match="429 en b"):
        llm.generar("x")


def test_sigue_funcionando_con_llm_model_y_respaldo(llm, monkeypatch):
    monkeypatch.delenv("LLM_MODELOS", raising=False)
    monkeypatch.setenv("LLM_MODEL", "principal")
    monkeypatch.setenv("LLM_MODEL_RESPALDO", "respaldo")
    llamados = simular(llm, monkeypatch, fallan={"principal"})
    assert llm.generar("x") == "respuesta de respaldo" and llamados == ["principal", "respaldo"]


def test_sin_modelos_configurados_da_un_error_claro(llm, monkeypatch):
    for v in ("LLM_MODELOS", "LLM_MODEL", "LLM_MODEL_RESPALDO"):
        monkeypatch.delenv(v, raising=False)
    with pytest.raises(RuntimeError, match="No hay modelos configurados"):
        llm.generar("x")
import json
import agent

FRAG = {"fuente_id": "F03", "titulo": "Release It!", "pagina_pdf": 110,
        "pagina_impresa": 98, "texto": "Circuit breakers are effective at guarding against integration points.",
        "distancia": 0.15}
BANCO = agent.cargar_banco(agent.RUTA_BANCO)


class LLMFalso:
    """Modelo simulado: guarda los prompts y responde según lo que le pidan."""
    def __init__(self, respuesta_json=None, respuesta_final="Respuesta [F03, p. 98]"):
        self.prompts = []
        self.respuesta_json = respuesta_json
        self.respuesta_final = respuesta_final

    def __call__(self, prompt):
        self.prompts.append(prompt)
        if "Responde SOLO con el JSON" in prompt:
            return self.respuesta_json
        if "consulta de búsqueda corta" in prompt:
            return "circuit breaker pattern"
        return self.respuesta_final


def buscar_falso(distancia=0.15):
    def _buscar(consulta, k):
        return [dict(FRAG, distancia=distancia)]
    return _buscar


def test_saludo_no_usa_el_modelo(tmp_path):
    llm = LLMFalso()
    resp, traza = agent.responder("Hola", llm=llm, buscar=buscar_falso(),
                                  banco=BANCO, ruta_trazas=tmp_path / "t.jsonl")
    assert resp == agent.MSG_SALUDO
    assert llm.prompts == []
    assert traza["decision_final"] == "respuesta_directa"


def test_calculo_usa_la_herramienta(tmp_path):
    llm = LLMFalso(respuesta_json='{"tipo": "serie", "componentes": [0.999, 0.999, 0.999]}')
    resp, traza = agent.responder("Calcula la disponibilidad de 3 servicios al 99.9% en serie",
                                  llm=llm, buscar=buscar_falso(), banco=BANCO,
                                  ruta_trazas=tmp_path / "t.jsonl")
    assert "99.7003" in resp
    assert traza["herramienta"]["salida"]["ok"] is True
    assert traza["clasificacion"]["regla"] == "R1_calculo"


def test_calculo_con_json_invalido(tmp_path):
    llm = LLMFalso(respuesta_json="no sé")
    resp, traza = agent.responder("Calcula la disponibilidad de 3 servicios al 99.9% en serie",
                                  llm=llm, buscar=buscar_falso(), banco=BANCO,
                                  ruta_trazas=tmp_path / "t.jsonl")
    assert resp == agent.MSG_CALCULO_FALLO
    assert traza["herramienta"]["salida"]["ok"] is False


def test_calculo_con_valores_imposibles(tmp_path):
    llm = LLMFalso(respuesta_json='{"tipo": "serie", "componentes": [0.9, 150]}')
    resp, traza = agent.responder("Calcula la disponibilidad de dos servicios al 99.9% en serie",
                                  llm=llm, buscar=buscar_falso(), banco=BANCO,
                                  ruta_trazas=tmp_path / "t.jsonl")
    assert resp.startswith("No pude calcularlo")


def test_rag_responde_con_fragmentos_y_guarda_traza(tmp_path):
    llm = LLMFalso()
    ruta = tmp_path / "t.jsonl"
    resp, traza = agent.responder("¿Qué es un circuit breaker?", usuario=12345,
                                  llm=llm, buscar=buscar_falso(), banco=BANCO, ruta_trazas=ruta)
    assert resp == "Respuesta [F03, p. 98]"
    assert traza["decision_final"] == "respuesta_con_fragmentos"
    assert traza["fragmentos"][0]["fuente_id"] == "F03"
    assert traza["consulta_reescrita"] == "circuit breaker pattern"
    assert traza["usuario"] and traza["usuario"] != "12345"      # id anonimizado
    linea = json.loads(ruta.read_text(encoding="utf-8").splitlines()[0])
    assert linea["pregunta"] == "¿Qué es un circuit breaker?"
    prompt_final = llm.prompts[-1]
    assert "FRAGMENTOS" in prompt_final and "[F03, p. 98]" in prompt_final
    assert "ej-conc-001" in traza["ejemplos_usados"]


def test_rag_rechaza_si_los_fragmentos_estan_lejos(tmp_path):
    llm = LLMFalso()
    resp, traza = agent.responder("¿Cuál es la capital de Francia?", llm=llm,
                                  buscar=buscar_falso(distancia=0.55), banco=BANCO,
                                  ruta_trazas=tmp_path / "t.jsonl")
    assert resp == agent.MSG_SIN_INFO
    assert traza["decision_final"] == "rechazo_por_distancia"
    assert not any("FRAGMENTOS" in p for p in llm.prompts)


def test_error_del_modelo_no_rompe_el_agente(tmp_path):
    def llm_roto(prompt):
        raise RuntimeError("sin conexión")
    resp, traza = agent.responder("Calcula la disponibilidad de 3 servicios al 99.9% en serie",
                                  llm=llm_roto, buscar=buscar_falso(), banco=BANCO,
                                  ruta_trazas=tmp_path / "t.jsonl")
    assert resp == agent.MSG_ERROR
    assert "RuntimeError" in traza["error"]


def test_elegir_ejemplos_filtra_por_tipo():
    ej = agent.elegir_ejemplos("calculo", "disponibilidad en serie", BANCO, n=2)
    assert len(ej) == 2 and all(e["tipo"] == "calculo" for e in ej)
    assert agent.elegir_ejemplos("tipo_que_no_existe", "algo", BANCO) == []



def test_si_el_modelo_dice_que_no_encuentra_se_usa_el_mensaje_estandar(tmp_path):
    llm = LLMFalso(respuesta_final="No encuentro esa información en el corpus.\n\nFuentes: Ninguna")
    resp, traza = agent.responder("¿Cuál es la capital de Francia?", llm=llm,
                                  buscar=buscar_falso(distancia=0.17), banco=BANCO,
                                  ruta_trazas=tmp_path / "t.jsonl")
    assert resp == agent.MSG_SIN_INFO
    assert traza["decision_final"] == "rechazo_por_modelo"


def test_se_quita_el_prefijo_respuesta(tmp_path):
    llm = LLMFalso(respuesta_final="Respuesta: Es un patrón [F03, p. 98].")
    resp, _ = agent.responder("¿Qué es un circuit breaker?", llm=llm, buscar=buscar_falso(),
                              banco=BANCO, ruta_trazas=tmp_path / "t.jsonl")
    assert resp == "Es un patrón [F03, p. 98]."
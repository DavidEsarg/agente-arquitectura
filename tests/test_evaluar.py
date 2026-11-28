import evaluar

ITEM_RAG = {"id": "t1", "tipo": "conceptual", "pregunta": "¿Qué es X?", "fuente_esperada": "F04",
            "paginas_esperadas": [143, 145], "respuesta_esperada": "...", "accion_esperada": "rag"}
ITEM_CALC = {"id": "t2", "tipo": "calculo", "pregunta": "Calcula", "fuente_esperada": "F01",
             "paginas_esperadas": [11, 12], "respuesta_esperada": "99.94001 % (315 min)",
             "accion_esperada": "herramienta"}
ITEM_FUERA = {"id": "t3", "tipo": "fuera_corpus", "pregunta": "¿Arepas?", "fuente_esperada": None,
              "paginas_esperadas": [], "respuesta_esperada": "", "accion_esperada": "rechazo"}


def traza(tipo="conceptual", fragmentos=None, decision="respuesta_con_fragmentos", herramienta=None):
    t = {"clasificacion": {"tipo": tipo, "regla": "R5"}, "fragmentos": fragmentos or [],
         "decision_final": decision, "latencia_s": 5.0}
    if herramienta:
        t["herramienta"] = herramienta
    return t


def test_citas_con_rangos_y_varias_fuentes():
    c = evaluar.citas("Algo [F02, p. 35, F02, p. 36] y [F01, p. 11-12]. Fuentes: [F03, p. 97–98]")
    assert ("F02", {35}) in c and ("F02", {36}) in c
    assert ("F01", {11, 12}) in c and ("F03", {97, 98}) in c


def test_rango_de_paginas_incluye_la_del_medio():
    assert evaluar.paginas_aceptadas(ITEM_RAG) == {143, 144, 145}


def test_recuperacion_exacta_y_cercana():
    frs = [{"fuente_id": "F04", "pagina_impresa": 144, "distancia": 0.1}]
    r = evaluar.evaluar_pregunta(ITEM_RAG, "Texto [F04, p. 144].\n\nFuentes: [F04, p. 144]", traza(fragmentos=frs))
    assert r["recupero_ok"] and r["cita_ok"] and r["termina_en_fuentes"] and r["clasificacion_ok"]
    frs2 = [{"fuente_id": "F04", "pagina_impresa": 146, "distancia": 0.1}]
    r2 = evaluar.evaluar_pregunta(ITEM_RAG, "Texto", traza(fragmentos=frs2))
    assert not r2["recupero_ok"] and r2["recupero_cerca"] and not r2["termina_en_fuentes"]


def test_herramienta_correcta_e_incorrecta():
    ok = traza("calculo", herramienta={"salida": {"ok": True, "porcentaje": 99.94001}})
    assert evaluar.evaluar_pregunta(ITEM_CALC, "x\nFuentes: [F01, p. 11-12]", ok)["herramienta_ok"] is True
    mal = traza("calculo", herramienta={"salida": {"ok": True, "porcentaje": 99.0}})
    assert evaluar.evaluar_pregunta(ITEM_CALC, "x", mal)["herramienta_ok"] is False
    sin = traza("calculo")
    assert evaluar.evaluar_pregunta(ITEM_CALC, "x", sin)["herramienta_ok"] is False


def test_fuera_del_corpus():
    r = evaluar.evaluar_pregunta(ITEM_FUERA, "No encuentro...", traza(decision="rechazo_por_modelo"))
    assert r["rechazo_ok"] is True and r["clasificacion_ok"] is None
    r2 = evaluar.evaluar_pregunta(ITEM_FUERA, "Las arepas...", traza())
    assert r2["rechazo_ok"] is False


def test_resumen_y_markdown():
    frs = [{"fuente_id": "F04", "pagina_impresa": 144, "distancia": 0.1}]
    rs = [evaluar.evaluar_pregunta(ITEM_RAG, "T [F04, p. 144]\nFuentes: [F04, p. 144]", traza(fragmentos=frs)),
          evaluar.evaluar_pregunta(ITEM_FUERA, "No encuentro", traza(decision="rechazo_por_modelo"))]
    res = evaluar.resumen(rs)
    assert res["recuperacion_exacta"] == (1, 1) and res["rechazo_fuera_corpus"] == (1, 1)
    md = evaluar.a_markdown("Prueba", "con ejemplos", 4, res, rs)
    assert "| t1 |" in md and "100 %" in md


def test_ejecutar_usa_la_funcion_de_respuesta():
    llamadas = []
    def falso(pregunta):
        llamadas.append(pregunta)
        return "No encuentro", traza(decision="rechazo_por_modelo")
    rs = evaluar.ejecutar([ITEM_FUERA], falso)
    assert llamadas == ["¿Arepas?"] and rs[0]["rechazo_ok"] is True
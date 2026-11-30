import json
import banco

FRAG = {"fuente_id": "F04", "titulo": "Fundamentals", "pagina_pdf": 60, "pagina_impresa": 40,
        "texto": "Connascence is a measure of coupling between components.", "distancia": 0.1}


def llm_falso(prompt):
    if "consulta de búsqueda corta" in prompt:
        return "connascence"
    return "Es una medida de acoplamiento [F04, p. 40].\n\nFuentes: [F04, p. 40]"


def buscar_falso(consulta, k):
    return [dict(FRAG)]


def preparar(tmp_path, preguntas):
    p = tmp_path / "preguntas.txt"
    p.write_text("\n".join(preguntas) + "\n", encoding="utf-8")
    return p


def test_borradores_asignan_ids_y_se_pueden_reanudar(tmp_path):
    p = preparar(tmp_path, ["conceptual|¿Qué es la conascencia?", "seleccion|¿Cuándo conviene X?"])
    salida = tmp_path / "b.jsonl"
    banco_existente = [{"id": "ej-conc-002", "tipo": "conceptual", "pregunta": "x", "respuesta": "y"}]
    b = banco.generar_borradores(llm_falso, buscar_falso, banco_existente, p, salida, mostrar=lambda *a: None)
    assert [x["id"] for x in b] == ["ej-conc-003", "ej-sel-001"]
    assert all(x["estado"] == "pendiente" for x in b)
    b2 = banco.generar_borradores(llm_falso, buscar_falso, banco_existente, p, salida, mostrar=lambda *a: None)
    assert len(b2) == 2                                  # no repite preguntas ya hechas


def test_no_encuentro_queda_descartada(tmp_path):
    p = preparar(tmp_path, ["conceptual|¿Qué es algo raro?"])
    b = banco.generar_borradores(lambda pr: "No encuentro esa información en el corpus.",
                                 buscar_falso, [], p, tmp_path / "b.jsonl", mostrar=lambda *a: None)
    assert b[0]["estado"] == "sin_informacion"


def test_un_error_de_la_api_no_detiene_el_proceso(tmp_path):
    def llm_roto(prompt):
        raise RuntimeError("sin red")
    p = preparar(tmp_path, ["conceptual|¿Qué es A?", "conceptual|¿Qué es B?"])
    b = banco.generar_borradores(llm_roto, buscar_falso, [], p, tmp_path / "b.jsonl", mostrar=lambda *a: None)
    assert len(b) == 2 and all(x["estado"] == "error" for x in b)


def test_revision_edicion_y_consolidacion(tmp_path):
    p = preparar(tmp_path, ["conceptual|¿Qué es la conascencia?", "conceptual|¿Qué es la cohesión?"])
    b = banco.generar_borradores(llm_falso, buscar_falso, [], p, tmp_path / "b.jsonl", mostrar=lambda *a: None)
    rev = tmp_path / "rev.md"
    assert banco.escribir_revision(b, rev) == 2
    texto = rev.read_text(encoding="utf-8")
    texto = texto.replace("- [ ] aprobado", "- [x] aprobado", 1)                 # aprueba solo la primera
    texto = texto.replace("Es una medida de acoplamiento", "Mide el acoplamiento", 1)  # y la edita
    rev.write_text(texto, encoding="utf-8")
    calculo = tmp_path / "calc.jsonl"
    calculo.write_text(json.dumps({"id": "ej-calc-004", "tipo": "calculo", "pregunta": "q",
                                   "respuesta": '{"tipo": "serie", "componentes": [0.99, 0.99]}'}) + "\n",
                       encoding="utf-8")
    ruta_banco = tmp_path / "banco.jsonl"
    banco.consolidar(rev, ruta_banco, calculo, mostrar=lambda *a: None)
    entradas = banco.leer_jsonl(ruta_banco)
    assert [e["id"] for e in entradas] == ["ej-conc-001", "ej-calc-004"]
    assert entradas[0]["respuesta"].startswith("Mide el acoplamiento")
    banco.consolidar(rev, ruta_banco, calculo, mostrar=lambda *a: None)         # idempotente
    assert len(banco.leer_jsonl(ruta_banco)) == 2


def test_verificar_detecta_fuga_formato_y_tamano(tmp_path):
    eva = tmp_path / "eva.json"
    eva.write_text(json.dumps([{"id": "ev-01", "pregunta": "¿Qué es un quantum de arquitectura?"}]), encoding="utf-8")
    ruta = tmp_path / "banco.jsonl"
    for e in [
        {"id": "ej-conc-001", "tipo": "conceptual", "pregunta": "¿Qué es un quantum de arquitectura?",
         "respuesta": "Texto [F04, p. 3].\n\nFuentes: [F04, p. 3]"},
        {"id": "ej-conc-002", "tipo": "conceptual", "pregunta": "¿Qué es la cohesión?",
         "respuesta": "Texto sin citas"},
        {"id": "ej-calc-001", "tipo": "calculo", "pregunta": "calcula",
         "respuesta": '{"tipo": "serie", "componentes": [2, 0.5]}'},
    ]:
        banco.agregar_jsonl(ruta, e)
    out = []
    p = banco.verificar(ruta, [eva], minimo=100, mostrar=out.append)
    texto = " ".join(p)
    assert "IDÉNTICA a ev-01" in texto
    assert "ej-conc-002: sin citas" in texto
    assert "mínimo es 100" in texto


def test_verificar_banco_correcto_sin_problemas(tmp_path):
    ruta = tmp_path / "banco.jsonl"
    banco.agregar_jsonl(ruta, {"id": "ej-conc-001", "tipo": "conceptual", "pregunta": "¿Qué es A?",
                               "respuesta": "Algo [F01, p. 2].\n\nFuentes: [F01, p. 2]"})
    assert banco.verificar(ruta, [], minimo=1, mostrar=lambda *a: None) == []

def test_sin_reescritura_usa_una_llamada_por_pregunta(tmp_path):
    llamadas = []

    def llm_contador(prompt):
        llamadas.append(prompt)
        return llm_falso(prompt)

    p = preparar(tmp_path, ["conceptual|¿Qué es A?", "conceptual|¿Qué es B?"])
    banco.generar_borradores(llm_contador, buscar_falso, [], p, tmp_path / "b1.jsonl",
                             mostrar=lambda *a: None, reescribir_consulta=False)
    assert len(llamadas) == 2                  # solo la redacción de cada borrador
    llamadas.clear()
    banco.generar_borradores(llm_contador, buscar_falso, [], p, tmp_path / "b2.jsonl",
                             mostrar=lambda *a: None, reescribir_consulta=True)
    assert len(llamadas) == 4                  # reescritura + redacción


def test_por_revisar_excluye_lo_ya_consolidado():
    borradores = [{"id": "ej-conc-003", "estado": "pendiente"}, {"id": "ej-conc-004", "estado": "pendiente"}]
    assert [b["id"] for b in banco.por_revisar(borradores, [{"id": "ej-conc-003"}])] == ["ej-conc-004"]


def test_normaliza_fuentes_pegada_al_parrafo():
    r = banco.normalizar_respuesta("Es una medida [F02, p. 38]. Fuentes: [F02, p. 38]")
    assert r == "Es una medida [F02, p. 38].\n\nFuentes: [F02, p. 38]"


def test_normaliza_negritas_y_singular():
    r = banco.normalizar_respuesta("Texto [F04, p. 3].\n\n**Fuente:** [F04, p. 3]")
    assert r == "Texto [F04, p. 3].\n\nFuentes: [F04, p. 3]"


def test_construye_fuentes_con_las_citas_del_texto_sin_repetir():
    r = banco.normalizar_respuesta("Uno [F04, p. 3]. Dos [F03, p. 97–98]. Tres [F04, p. 3].")
    assert r.endswith("\n\nFuentes: [F04, p. 3], [F03, p. 97-98]")


def test_no_toca_lo_que_ya_esta_bien_ni_inventa_fuentes():
    ok = "Texto [F01, p. 2].\n\nFuentes: [F01, p. 2]"
    assert banco.normalizar_respuesta(ok) == ok
    assert banco.normalizar_respuesta("Texto sin ninguna cita") == "Texto sin ninguna cita"


def test_la_palabra_fuentes_dentro_del_texto_no_se_confunde():
    r = banco.normalizar_respuesta("Según las fuentes: el SLO es un objetivo [F02, p. 38] y se mide.")
    assert r.startswith("Según las fuentes: el SLO es un objetivo [F02, p. 38] y se mide.")
    assert r.endswith("\n\nFuentes: [F02, p. 38]")


def test_normalizar_banco_hace_copia_y_no_toca_el_calculo(tmp_path):
    ruta = tmp_path / "banco.jsonl"
    banco.agregar_jsonl(ruta, {"id": "ej-conc-001", "tipo": "conceptual", "pregunta": "p",
                               "respuesta": "Algo [F01, p. 2]. Fuentes: [F01, p. 2]"})
    calc = {"id": "ej-calc-001", "tipo": "calculo", "pregunta": "q",
            "respuesta": '{"tipo": "serie", "componentes": [0.9, 0.9]}'}
    banco.agregar_jsonl(ruta, calc)
    assert banco.normalizar_banco(ruta, mostrar=lambda *a: None) == 1
    assert (tmp_path / "banco.antes_de_normalizar.jsonl").exists()
    entradas = banco.leer_jsonl(ruta)
    assert entradas[0]["respuesta"].endswith("\n\nFuentes: [F01, p. 2]") and entradas[1] == calc
    assert banco.verificar(ruta, [], minimo=1, mostrar=lambda *a: None) == []

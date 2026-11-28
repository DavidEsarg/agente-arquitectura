"""Evaluación del agente con las preguntas de data/evaluacion.json (o comparacion.json).

Uso:
  python3 src/evaluar.py                               # evaluación completa, con ejemplos
  python3 src/evaluar.py data/comparacion.json         # las 10 de comparación, con ejemplos
  python3 src/evaluar.py data/comparacion.json --sin-ejemplos
Mide: clasificación, recuperación (Top-K), herramienta, rechazo, citas y latencia.
"""
import json
import re
import statistics
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RUTA_TRAZAS_EVAL = RAIZ / "data" / "trazas_evaluacion.jsonl"

PATRON_CITA = re.compile(r"(F\d{2})\s*,\s*p\.\s*(\d+)(?:\s*[-–]\s*(\d+))?")
PATRON_PORCENTAJE = re.compile(r"(\d+(?:\.\d+)?)\s*%")


def paginas_aceptadas(item):
    """Dos números = rango inclusivo (ej. [143, 145]); uno solo = esa página."""
    p = item.get("paginas_esperadas", [])
    if len(p) == 2:
        return set(range(p[0], p[1] + 1))
    return set(p)


def citas(texto):
    """Devuelve [(fuente, {páginas})] con todas las citas [F03, p. 98] del texto."""
    resultado = []
    for fuente, a, b in PATRON_CITA.findall(texto):
        a = int(a)
        b = int(b) if b else a
        resultado.append((fuente, set(range(a, b + 1))))
    return resultado


def evaluar_pregunta(item, respuesta, traza):
    aceptadas = paginas_aceptadas(item)
    fuente = item.get("fuente_esperada")
    accion = item["accion_esperada"]
    decision = str(traza.get("decision_final", ""))
    r = {"id": item["id"], "tipo": item["tipo"], "pregunta": item["pregunta"],
         "respuesta": respuesta, "latencia_s": traza.get("latencia_s"),
         "regla": traza["clasificacion"]["regla"]}

    # 1. ¿El clasificador eligió el tipo esperado? (no aplica a preguntas fuera del corpus)
    r["clasificacion_ok"] = None if item["tipo"] == "fuera_corpus" else (
        traza["clasificacion"]["tipo"] == item["tipo"])

    if accion == "rag":
        # 2. ¿Entre los K fragmentos recuperados está la página esperada?
        frs = traza.get("fragmentos", [])
        r["recupero_ok"] = any(f["fuente_id"] == fuente and f["pagina_impresa"] in aceptadas
                               for f in frs)
        r["recupero_cerca"] = any(f["fuente_id"] == fuente and
                                  any(abs(f["pagina_impresa"] - p) <= 1 for p in aceptadas)
                                  for f in frs)
        r["rechazo_indebido"] = decision.startswith("rechazo")
    elif accion == "herramienta":
        # 3. ¿Usó la herramienta y el resultado coincide con el esperado?
        salida = (traza.get("herramienta") or {}).get("salida") or {}
        m = PATRON_PORCENTAJE.search(item["respuesta_esperada"])
        esperado = float(m.group(1)) if m else None
        r["herramienta_ok"] = bool(salida.get("ok")) and esperado is not None and \
            abs(salida["porcentaje"] - esperado) <= 1e-4
    else:
        # 4. Pregunta fuera del corpus: ¿se negó a responder?
        r["rechazo_ok"] = decision.startswith("rechazo")

    # 5. Formato y citas (no aplican a los rechazos)
    if accion != "rechazo":
        lineas = [l for l in respuesta.splitlines() if l.strip()]
        r["termina_en_fuentes"] = bool(lineas) and lineas[-1].strip().lower().startswith("fuentes:")
        r["cita_ok"] = any(f == fuente and (pags & aceptadas) for f, pags in citas(respuesta))
    return r


def _tasa(resultados, clave):
    valores = [r[clave] for r in resultados if r.get(clave) is not None]
    return sum(valores), len(valores)


def resumen(resultados):
    lat = [r["latencia_s"] for r in resultados if r.get("latencia_s") is not None]
    return {
        "clasificacion": _tasa(resultados, "clasificacion_ok"),
        "recuperacion_exacta": _tasa(resultados, "recupero_ok"),
        "recuperacion_cercana": _tasa(resultados, "recupero_cerca"),
        "rechazos_indebidos": _tasa(resultados, "rechazo_indebido"),
        "herramienta": _tasa(resultados, "herramienta_ok"),
        "rechazo_fuera_corpus": _tasa(resultados, "rechazo_ok"),
        "termina_en_fuentes": _tasa(resultados, "termina_en_fuentes"),
        "cita_correcta": _tasa(resultados, "cita_ok"),
        "latencia_media_s": round(statistics.mean(lat), 1) if lat else None,
        "latencia_max_s": round(max(lat), 1) if lat else None,
    }


def _fmt(par):
    ok, total = par
    return f"{ok}/{total} ({round(100 * ok / total)} %)" if total else "n/a"


def _marca(valor):
    return "n/a" if valor is None else ("sí" if valor else "NO")


def a_markdown(titulo, condicion, k, res, resultados):
    lineas = [
        f"# {titulo}", "",
        f"Fecha: {date.today().isoformat()} | Condición: {condicion} | Top-K = {k}", "",
        "## Resumen", "",
        "| Métrica | Resultado |", "|---|---|",
        f"| Clasificación correcta | {_fmt(res['clasificacion'])} |",
        f"| Recuperación: página esperada entre los {k} fragmentos | {_fmt(res['recuperacion_exacta'])} |",
        f"| Recuperación con tolerancia de ±1 página | {_fmt(res['recuperacion_cercana'])} |",
        f"| Rechazos indebidos (pregunta del corpus rechazada) | {_fmt(res['rechazos_indebidos'])} |",
        f"| Herramienta: resultado correcto | {_fmt(res['herramienta'])} |",
        f"| Preguntas fuera del corpus rechazadas | {_fmt(res['rechazo_fuera_corpus'])} |",
        f"| La respuesta termina con «Fuentes:» | {_fmt(res['termina_en_fuentes'])} |",
        f"| Cita la fuente y página esperadas | {_fmt(res['cita_correcta'])} |",
        f"| Latencia media / máxima | {res['latencia_media_s']} s / {res['latencia_max_s']} s |",
        "", "## Detalle por pregunta", "",
        "| ID | Tipo | Clasif. | Recuperó | Herram. | Rechazo | Fuentes | Cita | Latencia |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in resultados:
        lineas.append(
            f"| {r['id']} | {r['tipo']} | {_marca(r.get('clasificacion_ok'))} | "
            f"{_marca(r.get('recupero_ok'))} | {_marca(r.get('herramienta_ok'))} | "
            f"{_marca(r.get('rechazo_ok'))} | {_marca(r.get('termina_en_fuentes'))} | "
            f"{_marca(r.get('cita_ok'))} | {r['latencia_s']} s |")
    return "\n".join(lineas) + "\n"


def ejecutar(items, responder_fn):
    resultados = []
    for i, item in enumerate(items, 1):
        print(f"[{i}/{len(items)}] {item['id']}: {item['pregunta'][:70]}", flush=True)
        respuesta, traza = responder_fn(item["pregunta"])
        resultados.append(evaluar_pregunta(item, respuesta, traza))
    return resultados


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sin_ejemplos = "--sin-ejemplos" in sys.argv
    ruta = Path(args[0]) if args else RAIZ / "data" / "evaluacion.json"
    items = json.loads(ruta.read_text(encoding="utf-8"))

    from agent import responder, K
    banco = [] if sin_ejemplos else None          # None = usar el banco de data/
    condicion = "sin ejemplos" if sin_ejemplos else "con ejemplos"

    def responder_fn(pregunta):
        return responder(pregunta, banco=banco, ruta_trazas=RUTA_TRAZAS_EVAL)

    resultados = ejecutar(items, responder_fn)
    res = resumen(resultados)
    nombre = f"{ruta.stem}_{'sin' if sin_ejemplos else 'con'}_ejemplos"
    (RAIZ / "data" / f"resultados_{nombre}.json").write_text(
        json.dumps({"resumen": res, "preguntas": resultados}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    md = a_markdown(f"Resultados: {ruta.stem}", condicion, K, res, resultados)
    (RAIZ / "docs").mkdir(exist_ok=True)
    (RAIZ / "docs" / f"resultados_{nombre}.md").write_text(md, encoding="utf-8")
    print("\n" + md)
    print(f"Guardado en docs/resultados_{nombre}.md y data/resultados_{nombre}.json")


if __name__ == "__main__":
    main()
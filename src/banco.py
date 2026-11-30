"""Herramientas para construir el banco de ejemplos (Ruta 2).

Flujo:
  python3 src/banco.py borradores   # redacta un borrador por pregunta (con RAG + modelo)
  python3 src/banco.py revision     # genera docs/revision_borradores.md para revisar
  (editas las respuestas en ese archivo y marcas [x] las que apruebas)
  python3 src/banco.py consolidar   # agrega al banco lo aprobado y los ejemplos de cálculo
  python3 src/banco.py verificar    # comprueba tamaño, formato, citas y separación
"""
import json
import re
import sys
from pathlib import Path

from agent import _buscar_real, _llm_real, armar_prompt_rag, cargar_banco, elegir_ejemplos, recuperar
from clasificador import normalizar
from tools import calcular_disponibilidad

RAIZ = Path(__file__).resolve().parent.parent
RUTA_PREGUNTAS = RAIZ / "data" / "preguntas_banco.txt"
RUTA_BORRADORES = RAIZ / "data" / "borradores_banco.jsonl"
RUTA_REVISION = RAIZ / "docs" / "revision_borradores.md"
RUTA_BANCO = RAIZ / "data" / "banco_ejemplos.jsonl"
RUTA_CALCULO = RAIZ / "data" / "banco_calculo.jsonl"
RUTAS_SEPARACION = [RAIZ / "data" / "evaluacion.json", RAIZ / "data" / "comparacion.json"]
PREFIJOS = {"conceptual": "conc", "seleccion": "sel", "compromisos": "comp", "calculo": "calc"}
TIPOS = ["conceptual", "seleccion", "compromisos", "calculo"]
PATRON_CITA = re.compile(r"\[F\d{2},\s*p\.\s*\d+")


# ---------- utilidades ----------
def leer_jsonl(ruta):
    ruta = Path(ruta)
    if not ruta.exists():
        return []
    return [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines() if l.strip()]


def agregar_jsonl(ruta, registro):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")


def siguiente_id(tipo, usados):
    prefijo = PREFIJOS[tipo]
    numeros = [int(m.group(1)) for i in usados
               if (m := re.fullmatch(rf"ej-{prefijo}-(\d+)", i))]
    return f"ej-{prefijo}-{(max(numeros) if numeros else 0) + 1:03d}"


def _palabras(texto):
    return {p for p in normalizar(texto).split() if len(p) > 3}


def similitud(a, b):
    A, B = _palabras(a), _palabras(b)
    union = A | B
    return len(A & B) / len(union) if union else 0.0


# ---------- 1. borradores ----------
def _sin_modelo(prompt):
    """Hace fallar la reescritura de la consulta: así solo se busca con la pregunta original."""
    raise RuntimeError("reescritura desactivada")


def generar_borradores(llm=None, buscar=None, banco=None, ruta_preguntas=RUTA_PREGUNTAS,
                       ruta_borradores=RUTA_BORRADORES, mostrar=print, reescribir_consulta=True):
    llm = llm or _llm_real
    buscar = buscar or _buscar_real
    banco = cargar_banco() if banco is None else banco
    existentes = leer_jsonl(ruta_borradores)
    hechas = {b["pregunta"] for b in existentes}
    usados = {e["id"] for e in banco} | {b["id"] for b in existentes}
    lineas = [l for l in Path(ruta_preguntas).read_text(encoding="utf-8").splitlines() if "|" in l]
    for n, linea in enumerate(lineas, 1):
        tipo, pregunta = [x.strip() for x in linea.split("|", 1)]
        if pregunta in hechas:
            continue
        mostrar(f"[{n}/{len(lineas)}] {pregunta[:80]}")
        borrador = {"id": siguiente_id(tipo, usados), "tipo": tipo, "pregunta": pregunta,
                    "respuesta": "", "estado": "pendiente", "fragmentos": []}
        try:
            fragmentos, _ = recuperar(pregunta, buscar, llm if reescribir_consulta else _sin_modelo)
            borrador["fragmentos"] = [{"fuente_id": f["fuente_id"], "pagina_impresa": f["pagina_impresa"],
                                       "texto": f["texto"]} for f in fragmentos]
            if not fragmentos:
                borrador["estado"] = "sin_informacion"
            else:
                ejemplos = elegir_ejemplos(tipo, pregunta, banco)
                r = llm(armar_prompt_rag(pregunta, fragmentos, ejemplos)).strip()
                r = re.sub(r"^\s*respuesta:\s*", "", r, flags=re.IGNORECASE)
                borrador["respuesta"] = r
                if r.lower().startswith("no encuentro"):
                    borrador["estado"] = "sin_informacion"
        except Exception as e:                      # un fallo de la API no detiene el resto
            borrador["estado"] = "error"
            borrador["error"] = f"{type(e).__name__}: {e}"
            mostrar(f"   error: {borrador['error']}")
        usados.add(borrador["id"])
        agregar_jsonl(ruta_borradores, borrador)
    return leer_jsonl(ruta_borradores)


# ---------- 2. revisión ----------
def escribir_revision(borradores, ruta=RUTA_REVISION):
    pendientes = [b for b in borradores if b["estado"] == "pendiente"]
    sin_info = [b for b in borradores if b["estado"] != "pendiente"]
    partes = [
        "# Revisión de borradores del banco de ejemplos", "",
        "Para cada pregunta: lee los fragmentos, corrige la respuesta (3 a 6 líneas, cada afirmación",
        "con [ID, p. N] y una línea final «Fuentes: ...») y marca `[x] aprobado` solo si lo que dice",
        "está en las páginas citadas. Deja sin marcar lo que no puedas sostener.", "",
        f"Pendientes: {len(pendientes)} | Sin información en el corpus o con error: {len(sin_info)}", "",
    ]
    for b in pendientes:
        partes += [f"## {b['id']} | {b['tipo']}", "", f"**Pregunta:** {b['pregunta']}", "",
                   "**Respuesta (edítala aquí):**", "```respuesta", b["respuesta"], "```", "",
                   "**Fragmentos recuperados:**", ""]
        for f in b["fragmentos"]:
            texto = " ".join(f["texto"].split())[:650]
            partes.append(f"> [{f['fuente_id']}, p. {f['pagina_impresa']}] {texto}")
            partes.append(">")
        partes += ["", "- [ ] aprobado", "", "---", ""]
    if sin_info:
        partes += ["## Descartadas automáticamente", ""]
        partes += [f"- {b['id']}: {b['pregunta']} ({b['estado']})" for b in sin_info]
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    Path(ruta).write_text("\n".join(partes) + "\n", encoding="utf-8")
    return len(pendientes)


def leer_revision(ruta=RUTA_REVISION):
    texto = Path(ruta).read_text(encoding="utf-8")
    resultado = {}
    for bloque in re.split(r"(?m)^## ", texto)[1:]:
        cab = re.match(r"(ej-[a-z]+-\d+) \| (\w+)", bloque)
        resp = re.search(r"```respuesta\n(.*?)\n```", bloque, re.DOTALL)
        preg = re.search(r"\*\*Pregunta:\*\* (.+)", bloque)
        if not (cab and resp and preg):
            continue
        resultado[cab.group(1)] = {
            "id": cab.group(1), "tipo": cab.group(2), "pregunta": preg.group(1).strip(),
            "respuesta": resp.group(1).strip(),
            "aprobado": bool(re.search(r"- \[[xX]\] aprobado", bloque)),
        }
    return resultado


def por_revisar(borradores, banco):
    """Borradores que todavía no están en el banco (lo ya aprobado no se vuelve a mostrar)."""
    ids = {e["id"] for e in banco}
    return [b for b in borradores if b["id"] not in ids]


# ---------- 3. consolidar ----------
def consolidar(ruta_revision=RUTA_REVISION, ruta_banco=RUTA_BANCO, ruta_calculo=RUTA_CALCULO,
               mostrar=print):
    ids = {e["id"] for e in leer_jsonl(ruta_banco)}
    nuevos = 0
    if Path(ruta_revision).exists():
        for e in leer_revision(ruta_revision).values():
            if e["aprobado"] and e["id"] not in ids and e["respuesta"]:
                agregar_jsonl(ruta_banco, {k: e[k] for k in ("id", "tipo", "pregunta", "respuesta")})
                ids.add(e["id"]); nuevos += 1
    for e in leer_jsonl(ruta_calculo):
        if e["id"] not in ids:
            agregar_jsonl(ruta_banco, e); ids.add(e["id"]); nuevos += 1
    mostrar(f"Agregadas al banco: {nuevos} entradas. Total ahora: {len(leer_jsonl(ruta_banco))}")
    return nuevos


# ---------- 3b. normalizar el formato ----------
PATRON_CITA_TEXTO = re.compile(r"(F\d{2})\s*,\s*p\.\s*(\d+(?:\s*[-–]\s*\d+)?)")
PATRON_ROTULO = re.compile(r"(?i)\b(?:fuentes?|referencias?)\s*:")
PATRON_APA = re.compile(r"\(\d{4}[a-z]?\)\.")


def _citas_en(texto):
    """Citas [F04, p. 3] del texto, sin repetir y en orden de aparición."""
    vistas = []
    for fuente, pagina in PATRON_CITA_TEXTO.findall(texto):
        pagina = re.sub(r"\s*[-–]\s*", "-", pagina)
        cita = f"[{fuente}, p. {pagina}]"
        if cita not in vistas:
            vistas.append(cita)
    return vistas


def _inicio_de_fuentes(t):
    """Último rótulo «Fuentes:» que abre una sección (al inicio de línea o tras un punto),
    no el que aparece en medio de una frase («según las fuentes: ...»)."""
    ultimo = None
    for m in PATRON_ROTULO.finditer(t):
        antes = t[:m.start()].rstrip(" \t")
        if not antes or antes.endswith(("\n", ".", "]", ")")):
            ultimo = m
    return ultimo


def normalizar_respuesta(texto):
    """Deja la respuesta con el cuerpo y, al final, una línea «Fuentes: [..], [..]».

    Quita negritas, descarta la sección de fuentes original (incluidas las referencias
    bibliográficas tipo APA que algunos modelos añaden) y la reconstruye con las citas
    [ID, p. N] que la propia respuesta ya incluye: no inventa fuentes.
    """
    t = texto.replace("\r\n", "\n").strip()
    t = re.sub(r"\*\*|__", "", t)
    m = _inicio_de_fuentes(t)
    cuerpo = t[:m.start()].rstrip() if m else t
    lineas = cuerpo.split("\n")
    while lineas and (not lineas[-1].strip() or (PATRON_APA.search(lineas[-1]) and "[F" not in lineas[-1])):
        lineas.pop()                                  # referencias APA sueltas al final
    cuerpo = "\n".join(lineas).rstrip()
    citas = _citas_en(t)
    if not cuerpo or not citas:
        return t
    return cuerpo + "\n\nFuentes: " + ", ".join(citas)


def normalizar_banco(ruta_banco=RUTA_BANCO, mostrar=print):
    import shutil
    ruta = Path(ruta_banco)
    shutil.copy(ruta, ruta.with_name(ruta.stem + ".antes_de_normalizar.jsonl"))
    cambiados = 0
    entradas = leer_jsonl(ruta)
    for e in entradas:
        if e["tipo"] == "calculo":
            continue
        nuevo = normalizar_respuesta(e["respuesta"])
        if nuevo != e["respuesta"]:
            e["respuesta"] = nuevo
            cambiados += 1
    ruta.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entradas), encoding="utf-8")
    mostrar(f"Entradas con el formato corregido: {cambiados} de {len(entradas)}. "
            f"Copia previa: {ruta.stem}.antes_de_normalizar.jsonl")
    return cambiados


# ---------- 4. verificar ----------
def verificar(ruta_banco=RUTA_BANCO, rutas_separacion=RUTAS_SEPARACION, minimo=100, mostrar=print):
    banco = leer_jsonl(ruta_banco)
    problemas = []
    conteo = {t: 0 for t in TIPOS}
    ids = set()
    for e in banco:
        conteo[e["tipo"]] = conteo.get(e["tipo"], 0) + 1
        if e["id"] in ids:
            problemas.append(f"{e['id']}: id repetido")
        ids.add(e["id"])
        if e["tipo"] == "calculo":
            try:
                if not calcular_disponibilidad(json.loads(e["respuesta"]))["ok"]:
                    problemas.append(f"{e['id']}: la herramienta rechaza la estructura")
            except json.JSONDecodeError:
                problemas.append(f"{e['id']}: la respuesta no es JSON válido")
        else:
            if not PATRON_CITA.search(e["respuesta"]):
                problemas.append(f"{e['id']}: sin citas [F0X, p. N]")
            ultima = [l for l in e["respuesta"].splitlines() if l.strip()][-1:] or [""]
            if not ultima[0].strip().lower().startswith("fuentes:"):
                problemas.append(f"{e['id']}: no termina con la línea «Fuentes:»")
    separacion = []
    for ruta in rutas_separacion:
        if Path(ruta).exists():
            separacion += [(it["id"], it["pregunta"]) for it in json.loads(Path(ruta).read_text(encoding="utf-8"))]
    for e in banco:
        for rid, rq in separacion:
            s = similitud(e["pregunta"], rq)
            if normalizar(e["pregunta"]) == normalizar(rq):
                problemas.append(f"{e['id']}: IDÉNTICA a {rid} (fuga de datos)")
            elif s >= 0.5:
                problemas.append(f"{e['id']}: muy parecida a {rid} (similitud {s:.2f}); revísala")
    if len(banco) < minimo:
        problemas.append(f"el banco tiene {len(banco)} entradas y el mínimo es {minimo}")
    mostrar(f"Entradas: {len(banco)} | por tipo: {conteo}")
    mostrar("Sin problemas." if not problemas else f"{len(problemas)} problema(s):")
    for p in problemas:
        mostrar("  - " + p)
    return problemas


if __name__ == "__main__":
    comando = sys.argv[1] if len(sys.argv) > 1 else ""
    if comando == "borradores":
        generar_borradores(reescribir_consulta="--sin-reescritura" not in sys.argv)
    elif comando == "revision":
        if RUTA_REVISION.exists() and "--forzar" not in sys.argv:
            print("Ya existe docs/revision_borradores.md. Volver a generarlo borraría tus ediciones y "
                  "aprobaciones.\nSi estás seguro, ejecuta: python3 src/banco.py revision --forzar")
        else:
            n = escribir_revision(por_revisar(leer_jsonl(RUTA_BORRADORES), leer_jsonl(RUTA_BANCO)))
            print(f"Revisión generada con {n} borradores: {RUTA_REVISION}")
    elif comando == "consolidar":
        consolidar()
    elif comando == "normalizar":
        normalizar_banco()
    elif comando == "verificar":
        verificar()
    else:
        print(__doc__)
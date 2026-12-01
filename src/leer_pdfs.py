import json
from pathlib import Path
import pymupdf  

RAIZ = Path(__file__).resolve().parent.parent   
CONFIG = RAIZ / "corpus" / "corpus_config.json"


def cargar_config():
    with open(CONFIG, encoding="utf-8") as f:
        return json.load(f)


def leer_paginas(fuente):
    """Devuelve una lista con una entrada por cada página elegida."""
    ruta = RAIZ / fuente["archivo"]
        # Permite indexar documentos propios en Markdown.
    if ruta.suffix.lower() == ".md":
        texto = ruta.read_text(encoding="utf-8")

        return [{
            "fuente_id": fuente["id"],
            "pagina_pdf": 1,
            "pagina_impresa": 1,
            "texto": texto
        }]
    rangos = fuente.get("paginas_pdf")
    offset = fuente.get("offset_impreso", 0)

    doc = pymupdf.open(ruta)
    if rangos is None:                       
        rangos = [[1, doc.page_count]]

    paginas = []
    for inicio, fin in rangos:
        for n in range(inicio, fin + 1):
            texto = doc[n - 1].get_text()    
            paginas.append({
                "fuente_id": fuente["id"],
                "pagina_pdf": n,
                "pagina_impresa": n - offset,
                "texto": texto,
            })
    doc.close()
    return paginas


if __name__ == "__main__":
    config = cargar_config()
    for fuente in config["fuentes"]:
        if "archivo" not in fuente:          # Azure tiene varios archivos
            print(f'{fuente["id"]}: (varios archivos, se procesa después)')
            continue
        ruta = RAIZ / fuente["archivo"]
        if not ruta.exists():
            print(f'{fuente["id"]}: NO ENCUENTRO {ruta.name}')
            continue

        paginas = leer_paginas(fuente)
        vacias = sum(1 for p in paginas if len(p["texto"].strip()) < 50)
        total = sum(len(p["texto"]) for p in paginas)
        primera = paginas[0]
        muestra = " ".join(primera["texto"].split())[:100]
        print(f'{fuente["id"]}: {len(paginas)} páginas, {total} caracteres, {vacias} casi vacías')
        print(f'   primera: PDF {primera["pagina_pdf"]} (impresa {primera["pagina_impresa"]}): {muestra}')
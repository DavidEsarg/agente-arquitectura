import re
import chromadb
from leer_pdfs import cargar_config, leer_paginas, RAIZ
from rag import RUTA_CHROMA, COLECCION, get_modelo

RUIDO = [
    "Pilar de fiabilidad AWS Well-Architected Framework",
    "www.it-ebooks.info",
    "report erratum • discuss",
]


def limpiar(texto):
    """Quita encabezados repetidos y une palabras cortadas por guion de fin de línea."""
    for r in RUIDO:
        texto = texto.replace(r, " ")
    # "microker‐ nel" -> "microkernel"
    texto = re.sub(r"([a-záéíóúñ])[‐\-]\s+([a-záéíóúñ])", r"\1\2", texto)
    return texto


def fragmentar(texto, tam=1200, solape=200):
    """Corta un texto en fragmentos de ~tam caracteres con solape."""
        texto = " ".join(limpiar(texto).split())  # limpia y quita saltos de línea sobrantes     
    if len(texto) < 80:
        return []
    frags = []
    ini = 0
    while ini < len(texto):
        fin = min(ini + tam, len(texto))
        if fin < len(texto):                 
            corte = texto.rfind(". ", ini + tam // 2, fin)
            if corte != -1:
                fin = corte + 1
        frag = texto[ini:fin].strip()
        if len(frag) >= 80:
            frags.append(frag)
        if fin >= len(texto):
            break
        ini = max(fin - solape, ini + 1)
    return frags


def main():
    config = cargar_config()
    textos, metas, ids = [], [], []

    for fuente in config["fuentes"]:
        if "archivo" not in fuente:
            continue
        if not (RAIZ / fuente["archivo"]).exists():
            print(f'{fuente["id"]}: archivo no encontrado, se omite')
            continue
        antes = len(textos)
        for pag in leer_paginas(fuente):
            for i, frag in enumerate(fragmentar(pag["texto"])):
                textos.append(frag)
                ids.append(f'{pag["fuente_id"]}-p{pag["pagina_pdf"]}-c{i}')
                metas.append({
                    "fuente_id": pag["fuente_id"],
                    "titulo": fuente["titulo"],
                    "idioma": fuente["idioma"],
                    "pagina_pdf": pag["pagina_pdf"],
                    "pagina_impresa": pag["pagina_impresa"],
                })
        print(f'{fuente["id"]}: {len(textos) - antes} fragmentos')

    print(f"\nGenerando embeddings de {len(textos)} fragmentos (puede tardar varios minutos)...")
    vectores = get_modelo().encode(
        ["passage: " + t for t in textos],
        batch_size=32,
        normalize_embeddings=True,
        show_progress_bar=True,
    ).tolist()

    cliente = chromadb.PersistentClient(path=RUTA_CHROMA)
    try:
        cliente.delete_collection(COLECCION)   # reconstruye desde cero
    except Exception:
        pass
    col = cliente.create_collection(COLECCION, metadata={"hnsw:space": "cosine"})
    for i in range(0, len(textos), 256):
        col.add(
            ids=ids[i:i + 256],
            documents=textos[i:i + 256],
            embeddings=vectores[i:i + 256],
            metadatas=metas[i:i + 256],
        )
    print(f"\nListo: {col.count()} fragmentos indexados en {RUTA_CHROMA}")


if __name__ == "__main__":
    main()
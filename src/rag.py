from pathlib import Path
import chromadb
from sentence_transformers import SentenceTransformer

RAIZ = Path(__file__).resolve().parent.parent
RUTA_CHROMA = str(RAIZ / "data" / "chroma")
COLECCION = "arquitectura"
MODELO = "intfloat/multilingual-e5-small"

_modelo = None


def get_modelo():
    """Carga el modelo de embeddings una sola vez."""
    global _modelo
    if _modelo is None:
        _modelo = SentenceTransformer(MODELO)
    return _modelo


def get_coleccion():
    cliente = chromadb.PersistentClient(path=RUTA_CHROMA)
    return cliente.get_or_create_collection(
        COLECCION, metadata={"hnsw:space": "cosine"}
    )


def buscar(pregunta, k=4):
    """Devuelve los k fragmentos más cercanos a la pregunta."""
    vector = get_modelo().encode(
        "query: " + pregunta, normalize_embeddings=True
    ).tolist()
    res = get_coleccion().query(query_embeddings=[vector], n_results=k)
    resultados = []
    for texto, meta, dist in zip(
        res["documents"][0], res["metadatas"][0], res["distances"][0]
    ):
        resultados.append({
            "texto": texto,
            "fuente_id": meta["fuente_id"],
            "titulo": meta["titulo"],
            "pagina_pdf": meta["pagina_pdf"],
            "pagina_impresa": meta["pagina_impresa"],
            "distancia": round(dist, 3),
        })
    return resultados


if __name__ == "__main__":
    import sys
    pregunta = " ".join(sys.argv[1:]) or "¿Qué es el patrón circuit breaker?"
    print(f"Pregunta: {pregunta}\n")
    for r in buscar(pregunta):
        resumen = " ".join(r["texto"].split())[:250]
        print(f'[{r["fuente_id"]}, p. {r["pagina_impresa"]}] (distancia {r["distancia"]})')
        print(f"   {resumen}...\n")
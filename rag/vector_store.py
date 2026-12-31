"""Almacenamiento y búsqueda de fragmentos en ChromaDB (base vectorial local).

Cada fragmento se guarda con su texto, su embedding y metadatos
{"fuente": nombre_archivo, "chunk_id": posición}. Esos metadatos son los que
después permiten citar de qué documento y fragmento sale cada respuesta.
"""
import logging
from collections import Counter
from typing import Any

import chromadb

from rag import config

logger = logging.getLogger(__name__)

_coleccion: chromadb.Collection | None = None  # se abre una sola vez (patrón lazy)


def obtener_coleccion() -> chromadb.Collection:
    """Abre (o crea) la colección persistente en disco, configurada con distancia coseno."""
    global _coleccion
    if _coleccion is None:
        config.CHROMA_DIR.mkdir(parents=True, exist_ok=True)
        cliente = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
        # "cosine" hace que distancia = 1 - similitud coseno:
        # 0 = mismo significado; cuanto más alta, menos relacionados.
        _coleccion = cliente.get_or_create_collection(
            name=config.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info("Colección ChromaDB lista: %s", config.COLLECTION_NAME)
    return _coleccion


def guardar_chunks(
    ids: list[str],
    textos: list[str],
    embeddings: list[list[float]],
    metadatas: list[dict[str, Any]],
) -> None:
    """Inserta o actualiza fragmentos (upsert: un ID repetido se sobrescribe en vez de fallar)."""
    if not ids:
        return
    obtener_coleccion().upsert(ids=ids, documents=textos, embeddings=embeddings, metadatas=metadatas)


def buscar_similares(query_embedding: list[float], top_k: int = config.TOP_K) -> list[dict[str, Any]]:
    """Devuelve los top_k fragmentos más cercanos al embedding de la pregunta, del más al menos parecido."""
    coleccion = obtener_coleccion()
    total = coleccion.count()
    if total == 0:
        return []

    resultados = coleccion.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, total),  # Chroma falla si se piden más resultados de los que hay
        include=["documents", "metadatas", "distances"],
    )
    # Chroma admite varias preguntas a la vez y responde listas de listas;
    # como se envía una sola pregunta, se toma la posición [0] de cada campo.
    return [
        {
            "id": doc_id,
            "texto": texto,
            "fuente": meta.get("fuente", "desconocida"),
            "chunk_id": meta.get("chunk_id", -1),
            "distancia": round(float(distancia), 4),
        }
        for doc_id, texto, meta, distancia in zip(
            resultados["ids"][0],
            resultados["documents"][0],
            resultados["metadatas"][0],
            resultados["distances"][0],
        )
    ]


def listar_fuentes() -> dict[str, int]:
    """Devuelve {nombre_archivo: cantidad_de_fragmentos} de todo lo indexado."""
    coleccion = obtener_coleccion()
    if coleccion.count() == 0:
        return {}
    # Solo se piden los metadatos: no hace falta cargar textos ni vectores en memoria.
    metadatas = coleccion.get(include=["metadatas"])["metadatas"]
    return dict(Counter(meta.get("fuente", "desconocida") for meta in metadatas))


def eliminar_fuente(nombre_archivo: str) -> None:
    """Elimina todos los fragmentos de un documento."""
    obtener_coleccion().delete(where={"fuente": nombre_archivo})


def contar_chunks() -> int:
    """Devuelve el número total de fragmentos indexados."""
    return obtener_coleccion().count()


# Prueba aislada: python -m rag.vector_store
# Guarda 2 fragmentos de ejemplo, busca, lista y al final borra lo que creó.
if __name__ == "__main__":
    from rag import llm_provider

    t1 = "Los colaboradores tienen 15 días hábiles de vacaciones pagadas al año."
    t2 = "La prensa francesa usa una proporción de 30 gramos de café por 450 ml de agua."
    guardar_chunks(
        ids=["demo_0", "demo_1"],
        textos=[t1, t2],
        embeddings=[llm_provider.generar_embedding(t1), llm_provider.generar_embedding(t2)],
        metadatas=[{"fuente": "demo_prueba.txt", "chunk_id": 0}, {"fuente": "demo_prueba.txt", "chunk_id": 1}],
    )
    print("Fuentes guardadas:", listar_fuentes())

    pregunta = "¿Cuántos días de descanso anual tengo?"
    print(f"\nResultados para '{pregunta}':")
    for r in buscar_similares(llm_provider.generar_embedding(pregunta), top_k=2):
        print(f" - [{r['id']}] distancia={r['distancia']} | {r['texto']}")

    eliminar_fuente("demo_prueba.txt")
    print("\nDespués de eliminar demo_prueba.txt -> fragmentos:", contar_chunks())

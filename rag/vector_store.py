import logging
from typing import Any
import chromadb
from rag import config

logger = logging.getLogger(__name__)

#guardar coleccion en cache(patron lazy)
_coleccion = None

def obtener_coleccion():
    """Abre o crea la coleccion persistente en ChromaDB usando la distanci de coseno"""
    global _coleccion
    if _coleccion is None:
        # Asegurar que exita la carptea y convertir el parh a str
        config.CHROMA_DIR.mkdir(parents=True, exist_ok=True)
        cliente = chromadb.PersistentClient(path=str(config.CHROMA_DIR))

        # ¡Clave! hnsw:space = "cosine" hace que distancia = 1 - similitud_coseno
        # (0.0 = idéntico, más cerca de 1.0 = menos relacionado)

        _coleccion = cliente.get_or_create_collection(
            name = config.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        logger.info("Coleccion ChromaDB lista: %s", config.COLLECTION_NAME)
    return _coleccion

def guardar_chunks(
    ids: list[str],
    textos: list[str],
    embeddings: list[list[float]],
    metadatas: list[dict[str, Any]],
) -> None:
    """Inserta o actualiza chunks en la colección (upsert evita errores por IDs repetidos)."""
    if not ids:
        return

    coleccion = obtener_coleccion()
    coleccion.upsert(
        ids=ids,
        documents=textos,
        embeddings=embeddings,
        metadatas= metadatas,
    )

def buscar_similares(
        query_embedding: list[float],
        top_k: int = config.TOP_K,
    ) -> list[dict[str, Any]]:
    """Devuelve los fragmentos más cercanos al embedding de la pregunta."""
    coleccion = obtener_coleccion()
    total = coleccion.count()
    if total ==  0:
        return []

    #
    n_resultados = min(top_k, total)

    resultados = coleccion.query(
        query_embeddings=[query_embedding],
        n_results=n_resultados,
        include=["documents", "metadatas", "distances"]
    )
# ChromaDB devuelve listas dentro de listas (porque permite varias preguntas a la vez).
# Como mandamos 1 sola pregunta, sacamos la posición [0]
    ids = resultados["ids"][0]
    documentos = resultados["documents"][0]
    metadatas = resultados["metadatas"][0]
    distancias = resultados["distances"][0]

    fragmentos: list[dict[str, Any]] = []
    for doc_id, texto, meta, distancia in zip(ids, documentos, metadatas, distancias):
        fragmentos.append(
            {
                "id": doc_id,
                "texto": texto,
                "fuente": meta.get("fuente", "desconocida"),
                "chunk_id": meta.get("chunk_id", -1),
                "distancia": round(float(distancia), 4),
            }
        )
    return fragmentos


def listar_fuentes() -> dict[str, int]:
    """Devuelve un diccionario {nombre_archivo: cantidad_de_chunks}."""
    coleccion = obtener_coleccion()
    if coleccion.count() == 0:
        return {}

    # Solo pedimos metadatas (no cargamos textos ni vectores en memoria)
    datos = coleccion.get(include=["metadatas"])
    conteo: dict[str, int] = {}
    for meta in datos["metadatas"]:
        fuente = meta.get("fuente", "desconocida")
        conteo[fuente] = conteo.get(fuente, 0) + 1
    return conteo


def eliminar_fuente(nombre_archivo: str) -> None:
    """Elimina todos los chunks asociados a un documento específico."""
    coleccion = obtener_coleccion()
    coleccion.delete(where={"fuente": nombre_archivo})


def contar_chunks() -> int:
    """Devuelve el número total de chunks indexados."""
    return obtener_coleccion().count()


# Prueba rápida aislada (guarda 2 chunks, busca, lista y al final borra la prueba)
if __name__ == "__main__":
    from rag import llm_provider

    t1 = "Los colaboradores tienen 15 días hábiles de vacaciones pagadas al año."
    t2 = "La prensa francesa usa una proporción de 30 gramos de café por 450 ml de agua."

    guardar_chunks(
        ids=["demo_0", "demo_1"],
        textos=[t1, t2],
        embeddings=[
            llm_provider.generar_embedding(t1),
            llm_provider.generar_embedding(t2),
        ],
        metadatas=[
            {"fuente": "demo_prueba.txt", "chunk_id": 0},
            {"fuente": "demo_prueba.txt", "chunk_id": 1},
        ],
    )

    print("Fuentes guardadas:", listar_fuentes())

    pregunta_vec = llm_provider.generar_embedding("¿Cuántos días de descanso anual tengo?")
    resultados = buscar_similares(pregunta_vec, top_k=2)
    print("\nResultados para '¿Cuántos días de descanso anual tengo?':")
    for r in resultados:
        print(f" - [{r['id']}] distancia={r['distancia']} | {r['texto']}")

    # Limpiamos los datos de prueba para dejar chroma_db limpio
    eliminar_fuente("demo_prueba.txt")
    print("\nDespués de eliminar demo_prueba.txt -> chunks:", contar_chunks())

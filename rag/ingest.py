"""Ingesta de documentos: extraer texto -> limpiar -> dividir en fragmentos -> embeddings -> ChromaDB.

Uso desde la raíz del proyecto (indexa todo data/documentos/):
    python -m rag.ingest
"""
import logging
import re
from pathlib import Path
from typing import Any

from docx import Document
from pypdf import PdfReader

from rag import config, llm_provider, vector_store

logger = logging.getLogger(__name__)


def extraer_texto(ruta: Path) -> str:
    """Lee un archivo .txt, .md, .pdf o .docx y devuelve su texto plano."""
    extension = ruta.suffix.lower()

    if extension in {".txt", ".md"}:
        # utf-8-sig también lee archivos guardados con BOM (habitual en el Bloc de notas).
        return ruta.read_text(encoding="utf-8-sig")

    if extension == ".pdf":
        # extract_text() devuelve None en páginas sin texto (por ejemplo, imágenes escaneadas).
        return "\n".join(pagina.extract_text() or "" for pagina in PdfReader(ruta).pages)

    if extension == ".docx":
        return "\n".join(p.text for p in Document(str(ruta)).paragraphs if p.text.strip())

    raise ValueError(f"Formato no soportado: {extension}")


def limpiar_texto(texto: str) -> str:
    """Colapsa saltos de línea y espacios repetidos en un solo espacio."""
    return re.sub(r"\s+", " ", texto).strip()


def dividir_en_chunks(
    texto: str,
    chunk_size: int = config.CHUNK_SIZE,
    overlap: int = config.CHUNK_OVERLAP,
) -> list[str]:
    """Divide el texto en fragmentos de chunk_size caracteres que se solapan overlap caracteres.

    El solapamiento evita que una idea que cae justo en un corte quede partida
    entre dos fragmentos sin que ninguno la contenga completa.
    """
    # shortcut: corta por caracteres y puede partir palabras; cambiar a cortes por oración o párrafo si la recuperación lo necesita.
    if chunk_size <= 0:
        raise ValueError("chunk_size debe ser mayor que 0.")
    if not 0 <= overlap < chunk_size:
        raise ValueError("overlap debe ser >= 0 y menor que chunk_size.")

    texto = texto.strip()
    paso = chunk_size - overlap
    fragmentos = (texto[inicio : inicio + chunk_size].strip() for inicio in range(0, len(texto), paso))
    return [f for f in fragmentos if f]


def indexar_archivo(ruta: Path) -> int:
    """Indexa un documento en ChromaDB y devuelve cuántos fragmentos guardó.

    Si el documento ya estaba indexado, su versión anterior se reemplaza.
    """
    if not ruta.is_file():
        raise FileNotFoundError(f"No se encontró el archivo: {ruta}")

    chunks = dividir_en_chunks(limpiar_texto(extraer_texto(ruta)))
    if not chunks:
        logger.warning("El archivo %s no contiene texto extraíble.", ruta.name)
        return 0

    ids: list[str] = []
    embeddings: list[list[float]] = []
    metadatas: list[dict[str, Any]] = []
    for i, chunk in enumerate(chunks):
        ids.append(f"{ruta.name}_chunk_{i}")
        embeddings.append(llm_provider.generar_embedding(chunk))
        metadatas.append({"fuente": ruta.name, "chunk_id": i})

    # La versión anterior se borra solo cuando ya están todos los embeddings nuevos:
    # si la API falla a mitad de camino, el índice conserva el documento viejo.
    # Borrarla evita "fragmentos fantasma" si la versión nueva es más corta.
    vector_store.eliminar_fuente(ruta.name)
    vector_store.guardar_chunks(ids=ids, textos=chunks, embeddings=embeddings, metadatas=metadatas)
    logger.info("Indexado %s -> %d fragmentos", ruta.name, len(chunks))
    return len(chunks)


def indexar_directorio(directorio: Path = config.DOCS_DIR) -> dict[str, int]:
    """Indexa todos los archivos soportados de la carpeta; un archivo que falla no detiene a los demás."""
    if not directorio.exists():
        logger.warning("La carpeta %s no existe.", directorio)
        return {}

    resumen: dict[str, int] = {}
    for ruta in sorted(directorio.iterdir()):
        if ruta.is_file() and ruta.suffix.lower() in config.ALLOWED_EXTENSIONS:
            try:
                resumen[ruta.name] = indexar_archivo(ruta)
            except Exception:
                logger.exception("No se pudo indexar %s", ruta.name)
                resumen[ruta.name] = 0
    return resumen


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    print("Indexando documentos en:", config.DOCS_DIR)
    resumen = indexar_directorio()
    print("\nResumen por archivo:")
    for archivo, cantidad in resumen.items():
        print(f" - {archivo}: {cantidad} fragmentos")
    print("Total de fragmentos en ChromaDB:", vector_store.contar_chunks())

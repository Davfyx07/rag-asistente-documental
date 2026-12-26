import logging
import re
from pathlib import Path

from docx import Document
from pypdf import PdfReader

import config
import llm_provider
import vector_store

logger = logging.getLogger(__name__)

def extraer_texto(ruta: Path) -> str:
    """Lee un archivo .txt, .md, .pdf o .docx y devuelve su texto
    plano."""
    extension = ruta.suffix.lower()

    if extension in {".txt", ".md"}:
        return ruta.read_text(encoding="utf-8")

    if extension == ".pdf":
        lector = PdfReader(str(ruta))
        paginas = [pagina.extract_text() or "" for pagina in lector.pages]
        return "\n".join(paginas)

    if extension == ".docx":
        documento = Document(str(ruta))
        parrafos = [p.text for p in documento.paragraphs if p.text.strip()]
        return "\n".join(parrafos)

    raise ValueError(f"Formato no soportado: {extension}")

def limpiar_texto(texto: str) -> str:
    """Colapsa saltos de línea y espacios repetidos para generar chunks
    más limpios."""
    return re.sub(r"\s+", " ", texto).strip()

def dividir_en_chunks(
    texto: str,
    chunk_size: int = config.CHUNK_SIZE,
    overlap: int = config.CHUNK_OVERLAP
) -> list[str]:
    """Divide un texto largo en fragmentos con solapamiento (overlap)."""
    if chunk_size <= 0:
        raise ValueError("chunk_size debe ser mayor a 0")
    if not (0 <= overlap < chunk_size):
        raise ValueError("overlap debe ser >= 0 y menor que chunk_size.")

    texto = texto.strip()
    if not texto:
        return[]

    chunks: list[str] = []
    inicio = 0
    paso = chunk_size - overlap

    while inicio < len(texto):
        fragmento = texto[inicio : inicio + chunk_size].strip()
        if fragmento:
            chunks.append(fragmento)
        inicio += paso

    return chunks

def indexar_archivo(ruta: Path) -> int:
    """Procesa un solo documento y lo guarda en ChromaDB. Devuelve
    cuántos chunks guardó."""
    if not ruta.exists() or not ruta.is_file():
        raise FileNotFoundError(f"No se encontró el archivo: {ruta}")

    texto_crudo = extraer_texto(ruta)
    texto_limpio = limpiar_texto(texto_crudo)
    chunks = dividir_en_chunks(texto_limpio)

    if not chunks:
        logger.warning("El archivo %s no contiene texto extraíble.",
        ruta.name)
        return 0

    # Borramos chunks anteriores del mismo archivo para evitar "chunks fantasma"
    # si el archivo fue reemplazado por una versión más corta.


    ids: list[str] = []
    embeddings: list[list[float]] = []
    metadatas: list[dict] = []

    for i, chunk in enumerate(chunks):
        ids.append(f"{ruta.name}_chunk_{i}")
        embeddings.append(llm_provider.generar_embedding(chunk))
        metadatas.append({"fuente": ruta.name, "chunk_id": i})

    vector_store.eliminar_fuente(ruta.name)
    vector_store.guardar_chunks(
        ids=ids,
        textos=chunks,
        embeddings=embeddings,
        metadatas=metadatas,
    )
    logger.info("Indexado %s -> %d chunks", ruta.name, len(chunks))
    return len(chunks)


def indexar_directorio(directorio: Path = config.DOCS_DIR) -> dict[str, int]:
    """Indexa todos los archivos soportados dentro de la carpeta
    indicada."""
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
        print(f" - {archivo}: {cantidad} chunks")
    print("Total de chunks en ChromaDB:", vector_store.contar_chunks())

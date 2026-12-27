import logging
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, UploadFile
from pydantic import BaseModel, Field

from rag import config, ingest, rag_engine, vector_store

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="Asistente de consulta documental (RAG)")


class PreguntaEntrada(BaseModel):
    """Lo que el cliente debe enviar a POST /preguntar. Pydantic lo valida antes de llegar al código."""
    pregunta: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=config.TOP_K, ge=1, le=10)


@app.get("/health")
def health() -> dict[str, Any]:
    """Estado del servicio y configuración activa."""
    return {
        "estado": "ok",
        "embed_provider": config.EMBED_PROVIDER,
        "llm_provider": config.LLM_PROVIDER,
        "chat_model": config.CHAT_MODEL,
        "chunks_indexados": vector_store.contar_chunks(),
        "max_distance": config.MAX_DISTANCE,
        "top_k": config.TOP_K,
    }


@app.get("/documentos")
def listar_documentos() -> dict[str, int]:
    """Documentos indexados y cuántos chunks tiene cada uno."""
    return vector_store.listar_fuentes()


@app.post("/documentos")
def subir_documento(archivo: UploadFile) -> dict[str, Any]:
    """Guarda un archivo en data/documentos/ y lo indexa. Si ya existía uno con el mismo nombre, lo reemplaza."""
    nombre = Path(archivo.filename or "").name  # .name descarta rutas como "../../algo"
    if Path(nombre).suffix.lower() not in config.ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Extensión no permitida. Usa: {', '.join(sorted(config.ALLOWED_EXTENSIONS))}")

    contenido = archivo.file.read()
    if len(contenido) > config.MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(413, f"El archivo supera el límite de {config.MAX_FILE_SIZE_MB} MB.")

    ruta = config.DOCS_DIR / nombre
    ruta.write_bytes(contenido)
    try:
        chunks = ingest.indexar_archivo(ruta)
    except Exception as error:
        logger.exception("No se pudo indexar %s", nombre)
        raise HTTPException(500, f"No se pudo indexar {nombre}: {error}")
    return {"archivo": nombre, "chunks": chunks}


@app.delete("/documentos/{nombre}")
def eliminar_documento(nombre: str) -> dict[str, str]:
    """Borra el archivo de data/documentos/ y sus fragmentos del índice."""
    nombre = Path(nombre).name  # mismo saneamiento que al subir
    ruta = config.DOCS_DIR / nombre
    if nombre not in vector_store.listar_fuentes() and not ruta.exists():
        raise HTTPException(404, f"No existe el documento {nombre}.")
    vector_store.eliminar_fuente(nombre)
    ruta.unlink(missing_ok=True)
    return {"eliminado": nombre}


@app.post("/preguntar")
def preguntar(entrada: PreguntaEntrada) -> dict[str, Any]:
    """Responde una pregunta usando solo los documentos indexados."""
    try:
        return rag_engine.responder_pregunta(entrada.pregunta, entrada.top_k)
    except ValueError as error:
        raise HTTPException(400, str(error))

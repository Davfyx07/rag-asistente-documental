"""API REST del asistente (FastAPI).

Ejecutar desde la raíz del proyecto:  uvicorn api:app --reload
Documentación interactiva:            http://127.0.0.1:8000/docs

Endpoints:
    GET    /health              estado del servicio y configuración activa
    GET    /documentos          documentos indexados y sus fragmentos
    POST   /documentos          sube un archivo y lo indexa
    DELETE /documentos/{nombre} borra un documento y sus fragmentos
    POST   /preguntar           responde una pregunta con sus fuentes
"""
import logging
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, UploadFile
from pydantic import BaseModel, Field

from rag import config, ingest, rag_engine, vector_store

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Asistente de consulta documental (RAG)",
    description="Responde preguntas usando solo los documentos indexados y devuelve los fragmentos que usó.",
    version="1.0.0",
)


# --- Modelos: Pydantic valida la entrada antes de que llegue al código y documenta la salida en /docs ---
class PreguntaEntrada(BaseModel):
    pregunta: str = Field(min_length=1, max_length=1000, examples=["¿Cuántos días de vacaciones tengo?"])
    top_k: int = Field(default=config.TOP_K, ge=1, le=10, description="Fragmentos a recuperar antes de filtrar.")


class Fuente(BaseModel):
    id: str
    texto: str
    fuente: str = Field(description="Nombre del documento.")
    chunk_id: int = Field(description="Posición del fragmento dentro del documento.")
    distancia: float = Field(description="Distancia coseno a la pregunta: 0 = idéntico.")


class RespuestaSalida(BaseModel):
    pregunta: str
    respuesta: str
    fuentes: list[Fuente]


def _nombre_seguro(nombre: str) -> str:
    """Se queda solo con el nombre del archivo: "../../.env" pasa a ".env", nunca sale de DOCS_DIR."""
    return Path(nombre).name


# --- Endpoints (son def y no async def: FastAPI los ejecuta en hilos y las llamadas lentas no bloquean el servidor) ---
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
    """Documentos indexados y cuántos fragmentos tiene cada uno."""
    return vector_store.listar_fuentes()


@app.post("/documentos")
def subir_documento(archivo: UploadFile) -> dict[str, Any]:
    """Guarda el archivo en data/documentos/ y lo indexa. Si ya existe uno con el mismo nombre, lo reemplaza."""
    nombre = _nombre_seguro(archivo.filename or "")
    if Path(nombre).suffix.lower() not in config.ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Extensión no permitida. Usa: {', '.join(sorted(config.ALLOWED_EXTENSIONS))}")

    contenido = archivo.file.read()
    if len(contenido) > config.MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(413, f"El archivo supera el límite de {config.MAX_FILE_SIZE_MB} MB.")

    config.DOCS_DIR.mkdir(parents=True, exist_ok=True)
    ruta = config.DOCS_DIR / nombre
    anterior = ruta.read_bytes() if ruta.exists() else None
    ruta.write_bytes(contenido)
    try:
        chunks = ingest.indexar_archivo(ruta)
    except Exception as error:
        # Si la indexación falla, el índice conserva la versión anterior (ver ingest.indexar_archivo);
        # se deja la carpeta igual para que archivo e índice no queden desalineados.
        if anterior is None:
            ruta.unlink(missing_ok=True)
        else:
            ruta.write_bytes(anterior)
        logger.exception("No se pudo indexar %s", nombre)
        raise HTTPException(500, f"No se pudo indexar {nombre}: {error}") from error
    return {"archivo": nombre, "chunks": chunks}


@app.delete("/documentos/{nombre}")
def eliminar_documento(nombre: str) -> dict[str, str]:
    """Borra el archivo de data/documentos/ y sus fragmentos del índice."""
    nombre = _nombre_seguro(nombre)
    ruta = config.DOCS_DIR / nombre
    if nombre not in vector_store.listar_fuentes() and not ruta.is_file():  # is_file: ".." o "" no son documentos
        raise HTTPException(404, f"No existe el documento {nombre}.")
    vector_store.eliminar_fuente(nombre)
    ruta.unlink(missing_ok=True)
    return {"eliminado": nombre}


@app.post("/preguntar", response_model=RespuestaSalida)
def preguntar(entrada: PreguntaEntrada) -> dict[str, Any]:
    """Responde una pregunta usando solo los documentos indexados."""
    try:
        return rag_engine.responder_pregunta(entrada.pregunta, entrada.top_k)
    except ValueError as error:
        raise HTTPException(400, str(error)) from error

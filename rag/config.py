import logging
import os
from dotenv import load_dotenv
from pathlib import Path
from typing import Final #probando beunas practicas, peude ser eliminado y seguri unsaod el type hints osea VARIBLES: tipo = declaracion normal

# Raíz del proyecto: config.py vive en rag/, así que subimos dos niveles.
# __file__ es la ruta de config.py; .resolve() la vuelve absoluta; .parent sube una carpeta.
BASE_DIR = Path(__file__).resolve().parent.parent
# load_dotenv devuelve False si no encuentra el archivo: avisamos en vez de fallar en silencio.
if not load_dotenv(BASE_DIR / ".env"):
    logging.getLogger(__name__).warning("No se encontró %s; se usan los valores por defecto.", BASE_DIR / ".env")



#----proeedore y modelos----
# .lower().strip() normaozar lo que escriben, y evitar erreoes con mayusculas o espacios
LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "ollama").strip().lower()
EMBED_PROVIDER: str = os.getenv("EMBED_PROVIDER", "ollama").strip().lower()
EMBED_MODEL: str = os.getenv("EMBED_MODEL", "nomic-embed-text:latest").strip().lower()
CHAT_MODEL: str = os.getenv("CHAT_MODEL", "qwen2.5:1.5b").strip().lower()
OLLAMA_URL: str = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").strip().lower()

#--Rutas y BD vectorais
# Path para que sea multi OS (Windows, Linux y Mac)
DOCS_DIR: Path = BASE_DIR / os.getenv("DOCS_DIR", "data/documentos")
CHROMA_DIR: Path = BASE_DIR / os.getenv("CHROMA_DIR", "data/chroma_db")
COLLECTION_NAME: str = os.getenv("COLLECTION_NAME", "documentos_internos")

#Parametros de chunking y RAG
# os.getenv() siempre deveuvle str (texto) por lo cual toca convertrilos a int/float

CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "500"))
CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "100"))
TOP_K: int = int(os.getenv("TOP_K", "3"))
MAX_DISTANCE: float = float(os.getenv("MAX_DISTANCE", "0.75"))

#Reflas de archivo y apis
# set{} validamso las exteninoes
#ALLOWED_EXTENSION: set[str] = {".txt", ".md", ".pdf", ".docx"} metodo dcon type hints
ALLOWED_EXTENSIONS: Final[frozenset[str]] = frozenset({".txt", ".md", ".pdf", ".docx"})
MAX_FILE_SIZE_MB: int = int(os.getenv("MAX_FILE_SIZE_MB", "50"))
API_URL: str = os.getenv("API_URL", "http://127.0.0.1:8000")

#Validacion temprana("fail fast"): si el chunking no tiene setnido,
# el progrma avisa con antelacion/inmediatees

if CHUNK_SIZE <= 0:
    raise ValueError("CHUNK_SIZE debe ser mayor a 0")
if not (0 <= CHUNK_OVERLAP < CHUNK_SIZE):
    raise ValueError("CHUNK_OVERLAP debe ser >= 0 y menor que CHUNK_SIZE.")

"""Configuración central del proyecto.

Todos los valores se leen del archivo .env (ver .env.example) y, si una variable
no está definida, se usa el valor por defecto de este archivo. El resto de módulos
importa estas constantes en lugar de leer el entorno por su cuenta.
"""
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

# Raíz del proyecto: este archivo vive en rag/, así que se sube un nivel más.
BASE_DIR = Path(__file__).resolve().parent.parent

# load_dotenv devuelve False si no encuentra el archivo: se avisa en vez de fallar en silencio.
# Ojo: no sobrescribe variables que ya existan en la terminal ($env:VARIABLE en PowerShell).
if not load_dotenv(BASE_DIR / ".env"):
    logging.getLogger(__name__).warning("No se encontró %s; se usan los valores por defecto.", BASE_DIR / ".env")

PROVEEDORES = {"gemini", "ollama"}

# --- Proveedores y modelos ---
# Embeddings y chat se configuran por separado: cambiar el modelo de embeddings obliga
# a reindexar (los vectores viejos no son comparables), cambiar el de chat no.
EMBED_PROVIDER: str = os.getenv("EMBED_PROVIDER", "gemini").strip().lower()
EMBED_MODEL: str = os.getenv("EMBED_MODEL", "gemini-embedding-001").strip()
LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
CHAT_MODEL: str = os.getenv("CHAT_MODEL", "gemini-3.5-flash-lite").strip()
OLLAMA_URL: str = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").strip()

# --- Rutas (Path funciona igual en Windows, Linux y macOS) ---
DOCS_DIR: Path = BASE_DIR / os.getenv("DOCS_DIR", "data/documentos")
CHROMA_DIR: Path = BASE_DIR / os.getenv("CHROMA_DIR", "data/chroma_db")
COLLECTION_NAME: str = os.getenv("COLLECTION_NAME", "documentos_internos")

# --- Chunking y recuperación (os.getenv siempre devuelve texto, por eso int() y float()) ---
CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "500"))
CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "100"))
TOP_K: int = int(os.getenv("TOP_K", "3"))
# Distancia coseno máxima para aceptar un fragmento como relevante (0 = idéntico).
# 0.32 está calibrado para gemini-embedding-001: si cambias de modelo, recalíbralo.
MAX_DISTANCE: float = float(os.getenv("MAX_DISTANCE", "0.32"))

# --- Archivos y API ---
ALLOWED_EXTENSIONS = frozenset({".txt", ".md", ".pdf", ".docx"})
MAX_FILE_SIZE_MB: int = int(os.getenv("MAX_FILE_SIZE_MB", "50"))
API_URL: str = os.getenv("API_URL", "http://127.0.0.1:8000").strip().rstrip("/")

# --- Validación temprana ("fail fast"): un valor imposible detiene el programa al arrancar ---
if EMBED_PROVIDER not in PROVEEDORES or LLM_PROVIDER not in PROVEEDORES:
    raise ValueError(f"EMBED_PROVIDER y LLM_PROVIDER deben ser uno de: {', '.join(sorted(PROVEEDORES))}.")
if CHUNK_SIZE <= 0:
    raise ValueError("CHUNK_SIZE debe ser mayor que 0.")
if not 0 <= CHUNK_OVERLAP < CHUNK_SIZE:
    raise ValueError("CHUNK_OVERLAP debe ser >= 0 y menor que CHUNK_SIZE.")
if TOP_K < 1:
    raise ValueError("TOP_K debe ser al menos 1.")
if not 0 < MAX_DISTANCE <= 2:  # la distancia coseno va de 0 a 2
    raise ValueError("MAX_DISTANCE debe estar entre 0 (excluido) y 2.")

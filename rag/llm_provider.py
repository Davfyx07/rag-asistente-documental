"""Único punto de contacto con los modelos: embeddings y generación de texto.

El resto del proyecto llama a generar_embedding() y generar_respuesta() sin saber
qué proveedor hay detrás. Cambiar entre Gemini (API) y Ollama (local) es solo
cambiar EMBED_PROVIDER / LLM_PROVIDER en el .env.
"""
import logging

import ollama
from google import genai
from google.genai import types

from rag import config

logger = logging.getLogger(__name__)

# Los clientes se crean la primera vez que se usan y luego se reutilizan (patrón lazy).
_cliente_ollama: ollama.Client | None = None
_cliente_gemini: genai.Client | None = None


def _obtener_cliente_ollama() -> ollama.Client:
    """Devuelve el cliente de Ollama, creándolo solo la primera vez."""
    global _cliente_ollama
    if _cliente_ollama is None:
        _cliente_ollama = ollama.Client(host=config.OLLAMA_URL)
    return _cliente_ollama


def _obtener_cliente_gemini() -> genai.Client:
    """Devuelve el cliente de Gemini, que lee GEMINI_API_KEY del entorno."""
    global _cliente_gemini
    if _cliente_gemini is None:
        # El SDK no reintenta por defecto. La capa gratuita permite unos 100 embeddings
        # por minuto y responde 429 al pasarse: con estos reintentos (esperas de 10 a 60 s)
        # una ingesta grande termina sola en lugar de fallar a la mitad.
        _cliente_gemini = genai.Client(
            http_options=types.HttpOptions(
                retry_options=types.HttpRetryOptions(attempts=6, initial_delay=10, max_delay=60)
            )
        )
    return _cliente_gemini


def generar_embedding(texto: str) -> list[float]:
    """Convierte un texto en un vector numérico con el proveedor de embeddings configurado.

    Documentos y preguntas deben pasar por el mismo modelo: solo así sus vectores
    viven en el mismo espacio y la distancia entre ellos significa algo.
    """
    texto_limpio = texto.strip()
    if not texto_limpio:
        raise ValueError("No se puede generar un embedding de un texto vacío.")

    if config.EMBED_PROVIDER == "gemini":
        respuesta = _obtener_cliente_gemini().models.embed_content(
            model=config.EMBED_MODEL,
            contents=texto_limpio,
        )
        return respuesta.embeddings[0].values

    if config.EMBED_PROVIDER == "ollama":
        respuesta = _obtener_cliente_ollama().embed(model=config.EMBED_MODEL, input=texto_limpio)
        return respuesta["embeddings"][0]

    raise ValueError(f"Proveedor de embeddings no soportado: {config.EMBED_PROVIDER}")


def generar_respuesta(system_prompt: str, user_prompt: str) -> str:
    """Envía las reglas (system) y el contexto con la pregunta (user) al LLM y devuelve su texto.

    Se usa temperatura 0 para que el modelo se ciña al contexto en lugar de improvisar.
    """
    if config.LLM_PROVIDER == "gemini":
        respuesta = _obtener_cliente_gemini().models.generate_content(
            model=config.CHAT_MODEL,
            contents=user_prompt,
            config=types.GenerateContentConfig(system_instruction=system_prompt, temperature=0),
        )
        # .text es None cuando Gemini no devuelve texto (por ejemplo, si bloquea la respuesta).
        return (respuesta.text or "").strip()

    if config.LLM_PROVIDER == "ollama":
        respuesta = _obtener_cliente_ollama().chat(
            model=config.CHAT_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            options={"temperature": 0},
        )
        return respuesta["message"]["content"].strip()

    raise ValueError(f"Proveedor LLM no soportado: {config.LLM_PROVIDER}")


# Prueba rápida de conexión con los modelos: python -m rag.llm_provider
if __name__ == "__main__":
    vector = generar_embedding("Prueba rápida de embeddings")
    print(f"Embedding OK -> {len(vector)} dimensiones")
    texto = generar_respuesta(
        system_prompt="Responde en español y en una sola oración corta.",
        user_prompt="¿Qué significa la sigla RAG?",
    )
    print(f"Chat OK -> {texto}")

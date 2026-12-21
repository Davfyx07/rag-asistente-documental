import logging
import ollama
import config

logger = logging.getLogger(__name__) #Recirbir o mostrar mensajes de INFO o ERROR
_cliente_ollama: ollama.Client | None = None #guardar el cliente par poder reutilizar sin crear uno de neuvo

def _obtener_cliente_ollama() -> ollama.Client:
    """Devuelve el cliente de Ollama (lo crea solo la primera vez que se necesita)."""
    global _cliente_ollama
    if _cliente_ollama is None:
        _cliente_ollama = ollama.Client(host=config.OLLAMA_URL)
    return _cliente_ollama

def generar_embedding(texto:str) -> list[float]:
    """Convierte un texto en un vector numérico usando el proveedor configurado."""
    texto_limpio = texto.strip()
    if not texto_limpio:
        raise ValueError("no se peude gerar un embedding con texto vacio")

    if config.LLM_PROVIDER == "ollama":
        cliente = _obtener_cliente_ollama()
        respuesta = cliente.embed(model=config.EMBED_MODEL, input=texto_limpio)
        return respuesta["embeddings"][0]
    raise ValueError(f"Proveedor de embeddings no soportado: {config.LLM_PROVIDER}")

def generar_respuesta(system_prompt:str, user_prompt:str) -> str:
    """Envía instrucciones y pregunta al LLM y devuelve la respuesta en texto."""
    if config.LLM_PROVIDER == "ollama":
        cliente = _obtener_cliente_ollama()
        respuesta = cliente.chat(
            model=config.CHAT_MODEL,
            messages=[
                # "system" define las reglas de comportamiento (no inventar, citar fuentes)
                {"role": "system", "content": system_prompt},
                # "user" lleva el contexto recuperado + la pregunta del usuario
                {"role": "user", "content": user_prompt},
            ],
            #temepratira baja evitar que qque einvete, repsuestas más fieles
            options={"temperature": 0.1}
        )
        return respuesta["message"]["content"].strip()
    raise ValueError(f"Proveedor LLM no soportado: {config.LLM_PROVIDER}")
# Bloque de prueba rápida: solo se ejecuta si corres `python llm_provider.py` directamente,
# NO cuando otro archivo hace `import llm_provider`.
if __name__ == "__main__":
    vec = generar_embedding("Prueba rápida de embeddings")
    print(f"Embedding OK -> {len(vec)} dimensiones")

    texto = generar_respuesta(
        system_prompt="Responde en español y en una sola oración corta.",
        user_prompt="¿Qué significa la sigla RAG?",
    )
    print(f"Chat OK -> {texto}")

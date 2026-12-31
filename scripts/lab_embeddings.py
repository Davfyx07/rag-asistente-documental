"""Mini laboratorio de embeddings: compara frases por similitud coseno.

Sirve para ver con números por qué el RAG funciona: dos frases con el mismo
significado quedan cerca aunque no compartan palabras.

Ejecutar desde la raíz del proyecto:  python -m scripts.lab_embeddings
Usa el mismo proveedor y modelo que el RAG (EMBED_PROVIDER / EMBED_MODEL del .env).
"""
import numpy as np

from rag.llm_provider import generar_embedding


def similitud_coseno(v1: list[float], v2: list[float]) -> float:
    """Producto punto dividido por el producto de las normas: cerca de 1 = mismo significado."""
    a, b = np.array(v1), np.array(v2)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


if __name__ == "__main__":
    frase_a = "¿Cuántos días de vacaciones tengo al año?"
    frase_b = "El personal cuenta con 15 días de descanso anuales"
    frase_c = "Cómo cambiar la contraseña del servidor de correo"

    vec_a, vec_b, vec_c = (generar_embedding(f) for f in (frase_a, frase_b, frase_c))

    print(f"Dimensiones del vector: {len(vec_a)}")
    print(f"Primeros 5 números de la frase A: {vec_a[:5]}")
    print("-" * 50)
    print(f"Similitud A vs B (mismo tema, distintas palabras): {similitud_coseno(vec_a, vec_b):.4f}")
    print(f"Similitud A vs C (temas diferentes):               {similitud_coseno(vec_a, vec_c):.4f}")

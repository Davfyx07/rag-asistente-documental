import os
import numpy as np
from dotenv import load_dotenv
import ollama


load_dotenv() #cargar las varibels del env
EMBED_MODEL = os.environ["EMBED_MODEL"]#asignarlo a la constante
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")

cliente = ollama.Client(host=OLLAMA_URL)


def similitud_coseno(v1: list[float], v2: list[float]) -> float:
    # Se convierte las listas de Python a arreglos de numpy para hacer cuentas rápidas
    a, b = np.array(v1), np.array(v2)

    # Producto punto / (tamaño de a * tamaño de b)
	# Resultado cercano a 1.0 -> significado muy parecido
    # Resultado cercano a 0.0 -> poco o nada relacionados
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))
#Pedir/llmar embedding a ollama
def obtener_embedding(text:str) -> list[float]:
    # ollama.embed() puede recibir un texto o una lista de textos. Cambiar a cliente.embed por el tema de la ulr
    # Por eso siempre devuelve una lista de vectores en respuesta["embeddings"].
    # Como mandamos 1 solo texto, tomamos el primero con [0].
    respuesta = cliente.embed(model=EMBED_MODEL, input=text)
    return respuesta["embeddings"][0]

frase_a = "¿Cuantos dias de vacaciones tengo al año?"
frase_b = "El personal cuenta con 15 dias de descanso anuales"
frase_c = "Cómo cambiar la contraseña del servidor de correo"

vec_a = obtener_embedding(frase_a)
vec_b = obtener_embedding(frase_b)
vex_c = obtener_embedding(frase_c)
#como se ve el embedding
print(f"Cantidad de números(dimensiones): {len(vec_a)}")
print(f"Primeros 5 números de la frase a: {vec_a[:5]}")
print("-" * 50)

#significado
sim_ab = similitud_coseno(vec_a, vec_b)
sim_ac = similitud_coseno(vec_a, vex_c)

print(f"Similitud A vs B (mismo tema, distintas palabras): {sim_ab:.4f}")
print(f"Similitud A vs C (temas diferentes): {sim_ac:.4f}")

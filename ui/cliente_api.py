"""Cliente HTTP de la API. La interfaz no importa la lógica RAG: todo pasa por aquí."""
from typing import Any

import requests

from rag.config import API_URL


class ErrorAPI(Exception):
    """Fallo de la API con un mensaje listo para mostrar al usuario."""


def llamar_api(metodo: str, ruta: str, timeout: float, **kwargs: Any) -> Any:
    """Hace una petición a la API y devuelve el JSON; cada fallo se traduce a un mensaje que dice cómo resolverlo."""
    try:
        respuesta = requests.request(metodo, f"{API_URL}{ruta}", timeout=timeout, **kwargs)
    except requests.ConnectionError:
        raise ErrorAPI(
            f"No hay conexión con la API en {API_URL}. Inicia el servidor con `uvicorn api:app --reload` "
            "y vuelve a intentarlo."
        ) from None
    except requests.Timeout:
        raise ErrorAPI("La API tardó demasiado en responder. Vuelve a intentarlo en un momento.") from None

    if not respuesta.ok:
        try:
            detalle = respuesta.json().get("detail")
        except ValueError:  # la respuesta de error no era JSON
            detalle = None
        if isinstance(detalle, list):  # 422: Pydantic devuelve una lista de errores de validación
            detalle = "La pregunta debe tener entre 1 y 1000 caracteres."
        raise ErrorAPI(detalle or f"La API respondió con un error ({respuesta.status_code}).")
    return respuesta.json()

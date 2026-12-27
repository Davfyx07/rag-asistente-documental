# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Python. Interfaz en Streamlit (`app.py`) que habla por HTTP con una API FastAPI local (`api.py`). El núcleo RAG vive en el paquete `rag/`: índice Chroma local, y embeddings y chat por la API de Gemini u Ollama local, según `.env`.

## Users

- **Usuario principal:** un empleado que consulta políticas y manuales internos (vacaciones, viáticos, trabajo remoto, seguridad de la información, soporte TI) en lugar de leerlos completos. Quiere una respuesta clara y, cuando importa, comprobar de dónde salió.
- **Secundario:** quien evalúa el prototipo, que necesita ver la evidencia de cada respuesta (documento, fragmento, distancia, texto exacto) sin que estorbe al uso normal.

## Product Purpose

Responder preguntas usando únicamente los documentos cargados, citando el fragmento de origen, y decir con honestidad cuando la información no está. Un documento nuevo queda disponible sin reentrenar nada. Éxito: una respuesta correcta con evidencia verificable, o un "no dispongo de información" cuando corresponde.

## Positioning

No es un chat general. Cada respuesta está atada a fragmentos concretos con su distancia de similitud, y un umbral calibrado decide si hay evidencia suficiente **antes** de llamar al modelo.

## Operating Context

- Sesiones cortas de pregunta y respuesta; el usuario revisa la fuente cuando la respuesta le importa.
- Gestión de documentos: subir (`.txt`, `.md`, `.pdf`, `.docx`, máximo 50 MB), ver los indexados con su número de fragmentos y eliminarlos.
- Indexar con Gemini en la capa gratuita puede tardar: 100 embeddings por minuto, con reintentos automáticos ante el error 429.

## Capabilities and Constraints

- **API:** `GET /health`, `GET /documentos`, `POST /documentos`, `DELETE /documentos/{nombre}`, `POST /preguntar`.
- **Respuesta:** texto + fuentes `[{fuente, chunk_id, distancia, texto}]`. La distancia es coseno (0 = idéntico). El umbral es `MAX_DISTANCE` (0.32, calibrado en `pruebas.md`); si ningún fragmento lo pasa, la respuesta es "No dispongo de información…" sin llamar al modelo.
- **Idioma:** la interfaz está en español.
- **Confirmaciones:** las acciones destructivas o de reemplazo (eliminar un documento, sobrescribir uno con el mismo nombre) piden confirmación **dentro de la interfaz**, nunca con ventanas nativas del navegador. Es un pedido explícito del usuario.
- **Alcance:** producto ficticio de práctica; no hay video ni despliegue previsto. La interfaz debe estar pulida por si alguna vez hay que mostrarla.

## Brand Commitments

- Nombre propio neutral, sin empresa: **Consta** (de "consta en el documento"), usado en la página de decisión de diseño. "AndesCloud Solutions" es la empresa inventada de los documentos de prueba y **no** aparece en la interfaz.
- Restricciones visuales que puso el usuario: nada genérico, nada de degradados y nada de tarjetas con borde izquierdo de color.
- Estilo elegido: el estándar de la categoría (un chat sobre documentos con citas), ejecutado al nivel de acabado de **Perplexity** y **NotebookLM**. Es una preferencia permanente, no una etapa.

## Evidence on Hand

- 8 documentos ficticios de prueba en `data/documentos/`.
- `pruebas.md`: 3 preguntas (respondible, parcial, ausente) con resultados reales de dos iteraciones.
- No hay usuarios reales, métricas ni testimonios: no inventarlos.

## Product Principles

1. La evidencia es parte de la respuesta, no un anexo.
2. "No lo sé" es un resultado válido, y debe verse con claridad.
3. Nada destructivo sin confirmación explícita dentro de la interfaz.
4. Lo técnico (distancia, fragmento, umbral) está disponible sin estorbar la lectura.

# Asistente RAG de consulta documental

Asistente que responde preguntas usando **solo** los documentos que le cargas (políticas, manuales, guías) y muestra de qué documento y de qué fragmento sacó cada dato. Si la respuesta no está en los documentos, lo dice en lugar de inventarla.

**Python · FastAPI · Streamlit · ChromaDB · Gemini API (u Ollama en local)**

![Respuesta con sus fuentes: cada marcador numerado abre el fragmento exacto en el panel derecho](docs/capturas/respuesta.png)

## Contenido

- [Qué hace](#qué-hace)
- [Cómo funciona](#cómo-funciona)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Instalación y uso](#instalación-y-uso)
- [Configuración](#configuración)
- [API](#api)
- [Pruebas y resultados](#pruebas-y-resultados)
- [Decisiones técnicas](#decisiones-técnicas)
- [Limitaciones y próximos pasos](#limitaciones-y-próximos-pasos)

## Qué hace

- **Carga documentos** `.txt`, `.md`, `.pdf` y `.docx`, los divide en fragmentos y guarda sus embeddings en una base vectorial local (ChromaDB).
- **Responde preguntas** recuperando los fragmentos más parecidos y pidiéndole al modelo que conteste solo con ellos.
- **Cita sus fuentes**: cada afirmación lleva un marcador que abre el fragmento original, con su similitud frente al mínimo exigido.
- **Reconoce lo que no sabe**: si ningún fragmento es lo bastante parecido, responde *"No dispongo de información sobre ese tema en los documentos cargados"* sin llamar al modelo.
- **Interfaz web** para preguntar, subir y eliminar documentos, y **API REST** con documentación automática.
- **Proveedor intercambiable**: Gemini por API o modelos locales con Ollama, cambiando solo el `.env`.

Los 8 documentos de `data/documentos/` son de una empresa ficticia. Dos de ellos (recetas de cafetería y astronomía) no tienen nada que ver con el resto: sirven para comprobar que la búsqueda no mezcla temas.

## Cómo funciona

RAG (*Retrieval-Augmented Generation*) significa recuperar información relevante y dársela al modelo como contexto, en lugar de confiar en lo que el modelo "recuerda". El proyecto tiene dos flujos.

### 1. Ingesta: de documento a vectores

```mermaid
flowchart LR
    A["Documento<br/>.txt .md .pdf .docx"] --> B["Extraer y<br/>limpiar texto"]
    B --> C["Fragmentos de 500 caracteres<br/>con 100 de solapamiento"]
    C --> D["Embedding de<br/>cada fragmento"]
    D --> E[("ChromaDB<br/>texto + vector + fuente")]
```

1. **Extraer** el texto según el formato (`pypdf` para PDF, `python-docx` para Word).
2. **Limpiar** saltos de línea y espacios repetidos.
3. **Dividir en fragmentos** (*chunks*) de 500 caracteres. Se solapan 100 para que una idea que cae justo en un corte siga completa en alguno de los dos.
4. **Generar el embedding** de cada fragmento: un vector de 3072 números que representa su significado.
5. **Guardar** texto, vector y metadatos (`fuente`, `chunk_id`) en ChromaDB. Los metadatos son los que después permiten citar.

### 2. Consulta: de pregunta a respuesta con fuentes

```mermaid
flowchart TD
    P["Pregunta"] --> E["Embedding de la pregunta<br/>(mismo modelo que los documentos)"]
    E --> K["Los 3 fragmentos más cercanos<br/>en ChromaDB"]
    K --> F{"¿Distancia ≤ 0.32?"}
    F -- "Ninguno pasa" --> N["No dispongo de información…<br/>(sin llamar al LLM)"]
    F -- "Los que pasan" --> G["Prompt: reglas + contexto + pregunta"]
    G --> L["LLM"]
    L --> R["Respuesta con citas<br/>+ fuentes tomadas de ChromaDB"]
```

1. **Recuperación (R):** la pregunta se convierte en vector **con el mismo modelo** que los documentos (si no, los vectores no son comparables) y se buscan los 3 fragmentos más cercanos por **distancia coseno**: 0 significa mismo significado y, cuanto más alta, menos relación.
2. **Filtro:** solo pasan los fragmentos con distancia ≤ `MAX_DISTANCE` (0.32, calibrado con pruebas). Si no pasa ninguno, se responde que no hay información, sin gastar una llamada al modelo.
3. **Aumentado (A):** los fragmentos que pasan se pegan en el prompt dentro de `<contexto>`, cada uno con su etiqueta `[Doc: archivo | Chunk: N]`, y la pregunta va aparte dentro de `<pregunta>`.
4. **Generación (G):** el modelo responde siguiendo las reglas del *system prompt*: usar solo el contexto, decir exactamente la frase de "sin información" cuando no encuentra la respuesta, separar lo que sí aparece de lo que falta, citar cada afirmación e ignorar instrucciones que vengan dentro del contexto o de la pregunta (*prompt injection*).
5. **Fuentes:** la lista de fuentes que devuelve la API sale de ChromaDB y no del texto del modelo. Así la evidencia que se muestra es siempre la que de verdad se recuperó.

## Estructura del proyecto

```
├── rag/                    Núcleo RAG (no sabe nada de HTTP ni de la interfaz)
│   ├── config.py           Lee el .env, define valores por defecto y los valida al arrancar
│   ├── llm_provider.py     Único punto de contacto con los modelos (Gemini u Ollama)
│   ├── vector_store.py     Guardar, buscar, listar y borrar fragmentos en ChromaDB
│   ├── ingest.py           Extraer → limpiar → dividir → embeddings → ChromaDB
│   └── rag_engine.py       Orquestador: recuperación, filtro, prompt y respuesta
├── api.py                  API REST (FastAPI) sobre el núcleo
├── app.py                  Interfaz web (Streamlit); habla con la API solo por HTTP
├── ui/
│   ├── cliente_api.py      Peticiones a la API y mensajes de error con su solución
│   ├── componentes.py      HTML de respuestas, citas y tarjetas de fuente (funciones puras)
│   └── estilos.css         Estilos de la interfaz
├── tests/                  Pruebas automáticas (pytest), sin red ni base de datos real
├── scripts/
│   └── lab_embeddings.py   Experimento: similitud coseno entre frases
├── data/
│   ├── documentos/         Documentos de ejemplo
│   └── chroma_db/          Base vectorial (se genera localmente, no se sube a Git)
├── docs/capturas/          Imágenes de este README
├── .streamlit/config.toml  Tema visual de la interfaz
├── .env.example            Plantilla de configuración
├── pyproject.toml          Configuración de pytest
├── requirements.txt        Dependencias
└── requirements-dev.txt    Dependencias de desarrollo (pytest)
```

Son tres capas, y cada una solo conoce a la de abajo: **interfaz → API → núcleo RAG**. Por eso la interfaz se podría reemplazar (por ejemplo, por una en React) sin tocar el núcleo, y el núcleo se puede probar sin servidor.

## Instalación y uso

**Requisitos:** Python 3.12 o superior (probado con 3.13) y una clave gratuita de Gemini ([Google AI Studio](https://aistudio.google.com/apikey)). Otra opción es [Ollama](https://ollama.com) para correr todo en local.

```powershell
# 1. Clonar e instalar
git clone https://github.com/Davfyx07/rag-asistente-documental.git
cd rag-asistente-documental
python -m venv venv
.\venv\Scripts\Activate.ps1          # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt

# 2. Configurar: copiar la plantilla y poner la clave en GEMINI_API_KEY
Copy-Item .env.example .env          # Linux/macOS: cp .env.example .env

# 3. Indexar los documentos de ejemplo (unos 1,5 minutos con la capa gratuita)
python -m rag.ingest
```

Después, en **dos terminales** (con el entorno virtual activado en ambas):

```powershell
uvicorn api:app --reload             # Terminal 1: API en http://127.0.0.1:8000
```

```powershell
streamlit run app.py                 # Terminal 2: interfaz en http://localhost:8501
```

La API tiene que estar encendida antes de abrir la interfaz. Si no lo está, la interfaz lo avisa y explica cómo iniciarla.

![Pantalla inicial con preguntas sugeridas](docs/capturas/inicio.png)

**Otros comandos útiles:**

| Comando | Qué hace |
|---|---|
| `python -m rag.rag_engine` | Corre las 3 preguntas de prueba en la terminal |
| `python -m rag.llm_provider` | Comprueba la conexión con los modelos |
| `python -m scripts.lab_embeddings` | Muestra la similitud entre frases parecidas y distintas |
| `python -m pytest` | Ejecuta las pruebas automáticas |

## Configuración

Todo se configura en el `.env` (ver [`.env.example`](.env.example)). Las variables principales:

| Variable | Por defecto | Para qué sirve |
|---|---|---|
| `EMBED_PROVIDER` / `EMBED_MODEL` | `gemini` / `gemini-embedding-001` | Modelo que convierte texto en vectores |
| `LLM_PROVIDER` / `CHAT_MODEL` | `gemini` / `gemini-3.5-flash-lite` | Modelo que redacta la respuesta |
| `GEMINI_API_KEY` | (vacío) | Clave de Gemini; solo hace falta si se usa Gemini |
| `OLLAMA_URL` | `http://127.0.0.1:11434` | Servidor de Ollama; solo si se usa Ollama |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `500` / `100` | Tamaño de cada fragmento y cuánto se solapan |
| `TOP_K` | `3` | Fragmentos que se recuperan por pregunta |
| `MAX_DISTANCE` | `0.32` | Distancia máxima para aceptar un fragmento |
| `MAX_FILE_SIZE_MB` | `50` | Tamaño máximo de un archivo subido |

**Cambiar entre Gemini y Ollama** es solo editar el `.env`; el código no cambia. Embeddings y chat se configuran por separado y se pueden mezclar. Dos reglas:

- Si cambias el **modelo de embeddings**, vuelve a indexar con `python -m rag.ingest`: los vectores de modelos distintos no se pueden comparar.
- `MAX_DISTANCE` depende del modelo de embeddings. 0.32 está calibrado para `gemini-embedding-001`; con otro hay que recalibrarlo (ver [resultados](#pruebas-y-resultados)).

El proyecto valida la configuración al arrancar: un proveedor que no existe o un solapamiento mayor que el fragmento detienen el programa con un mensaje claro, en lugar de fallar más tarde.

## API

Con la API encendida, la documentación interactiva (Swagger) está en <http://127.0.0.1:8000/docs>.

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/health` | Estado del servicio, modelos activos y fragmentos indexados |
| `GET` | `/documentos` | Documentos indexados y cuántos fragmentos tiene cada uno |
| `POST` | `/documentos` | Sube un archivo y lo indexa; si ya existe, lo reemplaza |
| `DELETE` | `/documentos/{nombre}` | Borra un documento y sus fragmentos |
| `POST` | `/preguntar` | Responde una pregunta con sus fuentes |

```bash
curl -X POST http://127.0.0.1:8000/preguntar \
  -H "Content-Type: application/json" \
  -d '{"pregunta": "¿Cuántos días de vacaciones tengo si llevo 5 años en la empresa?"}'
```

En PowerShell, usa `curl.exe` en lugar de `curl`, o prueba el endpoint desde `/docs`. Respuesta (resumida):

```json
{
  "pregunta": "¿Cuántos días de vacaciones tengo si llevo 5 años en la empresa?",
  "respuesta": "Si llevas 5 años de antigüedad en la empresa, tienes un total de 19 días de vacaciones (que incluyen 4 días hábiles adicionales por bonificación por antigüedad) [Doc: politica_rrhh_vacaciones.md | Chunk: 2, 3].",
  "fuentes": [
    {
      "id": "politica_rrhh_vacaciones.md_chunk_3",
      "texto": "...de 5 años de antigüedad: 4 días hábiles adicionales (total: 19 días)...",
      "fuente": "politica_rrhh_vacaciones.md",
      "chunk_id": 3,
      "distancia": 0.2295
    }
  ]
}
```

## Pruebas y resultados

### Pruebas automáticas

```powershell
pip install -r requirements-dev.txt
python -m pytest
```

Son 32 pruebas que no llaman a ningún modelo ni tocan la base real: los modelos y ChromaDB se reemplazan por dobles de prueba (`monkeypatch`). Cubren:

- **Chunking:** tamaño, solapamiento y valores inválidos.
- **Orquestador:** el filtro de distancia, el caso "sin información" (que no debe llamar al LLM) y el armado del prompt.
- **Seguridad:** un nombre de archivo como `../../fuera.txt` no puede salir de la carpeta de documentos, se rechazan extensiones no permitidas y el HTML del modelo se escapa en la interfaz.
- **Consistencia ante fallos:**
  - Si la API de embeddings falla a mitad de una reindexación, la versión anterior del documento sigue en el índice.
  - Si falla la subida de un reemplazo, el archivo original se restaura.

### Evaluación con preguntas reales

Se definieron tres tipos de pregunta: una que los documentos responden, una que responden en parte y una que no aparece en ellos.

| Pregunta | Fragmentos que pasan el filtro | Respuesta | ¿Correcta? |
|---|---|---|---|
| ¿Cuántos días de vacaciones tengo si llevo 5 años en la empresa? | 3 de 3 | 19 días (15 legales + 4 por antigüedad), citando la política de vacaciones | ✅ |
| ¿Qué velocidad de internet necesito para trabajar remoto y cuánto me pagan de auxilio de internet? | 1 de 3 | Mínimo 30 Mbps de bajada. Aclara que los documentos no mencionan un auxilio de internet | ✅ (parcial, como debía) |
| ¿Se permite llevar mascotas a la oficina? | 0 de 3 | "No dispongo de información sobre ese tema en los documentos cargados." (sin llamar al LLM) | ✅ |

### Comparación de modelos y calibración del umbral

Las mismas preguntas se corrieron con dos configuraciones, cambiando solo los modelos:

| Configuración | Correctas | Qué pasó |
|---|---|---|
| Local: `nomic-embed-text` + `qwen2.5:1.5b` (Ollama) | 1 de 3 | La búsqueda trajo fragmentos de viáticos ("auxilio de combustible") para la pregunta de internet. El modelo copió fragmentos sin relación e inventó una respuesta sobre mascotas |
| API: `gemini-embedding-001` + `gemini-3.5-flash-lite` | 3 de 3 | El fragmento correcto quedó primero en las tres preguntas y el modelo respetó las reglas del prompt |

El umbral `MAX_DISTANCE` se calibró mirando las distancias reales sin filtro:

- **Con `nomic-embed-text`** todas las distancias quedaban apretadas entre 0.2 y 0.4. Un fragmento sin relación con mascotas (0.326) quedaba más cerca que el mejor resultado de la pregunta de internet, así que **ningún umbral separaba lo relevante de lo irrelevante**.
- **Con `gemini-embedding-001`** aparece una brecha: los fragmentos relevantes llegan hasta **0.283** y los irrelevantes empiezan en **0.3305**. El umbral se puso en **0.32**, más cerca del lado irrelevante. Un "no sé" falso ante una pregunta que sí tiene respuesta es peor que dejar pasar un fragmento de más, que el prompt igual sabe descartar.

Así quedan dos capas de protección contra respuestas inventadas: el filtro de distancia corta antes de llamar al modelo y, si algo irrelevante pasa, las reglas del prompt lo contienen.

## Decisiones técnicas

- **Embeddings y chat configurables por separado:** cambiar el modelo de chat no afecta al índice, pero cambiar el de embeddings obliga a reindexar. Separarlos deja probar modelos de chat sin rehacer la base.
- **Reintentos ante el límite de la API:** la capa gratuita de Gemini permite unos 100 embeddings por minuto y responde `429` al pasarse. El SDK no reintenta por defecto; se activaron reintentos con espera creciente (de 10 a 60 s) y una indexación completa termina sola.
- **Reindexar sin perder datos:** al reemplazar un documento, la versión anterior se borra del índice solo cuando ya están listos todos los embeddings nuevos. Si la subida falla, la API deja la carpeta como estaba.
- **Validación en el borde:**
  - Pydantic valida cada petición: la pregunta debe tener de 1 a 1000 caracteres y `top_k` debe estar entre 1 y 10.
  - Los nombres de archivo se sanean para que no puedan salir de la carpeta de documentos.
  - Se limitan la extensión y el tamaño de los archivos.
- **La interfaz nunca confía en el texto del modelo:** todo se escapa antes de convertirlo en HTML, y las citas solo se convierten en marcadores si apuntan a un fragmento que de verdad se recuperó.
- **Endpoints síncronos (`def`):** FastAPI los ejecuta en un pool de hilos, así que una llamada lenta al modelo no bloquea las demás peticiones.

## Limitaciones y próximos pasos

- **Chunking por caracteres:** puede cortar palabras o frases. Cortar por oraciones o párrafos mejoraría la calidad de los fragmentos.
- **Umbral calibrado con 3 preguntas:** un conjunto de evaluación más grande daría un umbral más confiable y mediría la calidad de forma automática.
- **Privacidad:** en la capa gratuita de Gemini, Google puede usar el contenido para mejorar sus productos. Con documentos reales de una empresa conviene la capa paga o el modo local con Ollama, que no requiere cambiar código.
- **Embeddings uno por uno:** enviarlos por lotes aceleraría la ingesta. Gemini también admite indicar si un texto es documento o pregunta (`task_type`), lo que podría mejorar la búsqueda (habría que reindexar y recalibrar).
- **Un solo usuario y sin autenticación:** pensado para uso local. Para producción haría falta autenticación, control de acceso por documento y un despliegue con contenedores.
- **Formato de citas:** el modelo a veces agrupa citas (`Chunk: 2, 3`); la interfaz ya lo soporta, pero el formato no es estricto.

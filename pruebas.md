# Pruebas del asistente RAG

La prueba técnica pide mínimo 3 preguntas: una que se pueda responder con los documentos, una parcialmente respondible y una que no esté en los documentos. Para cada una se registra la pregunta, la respuesta generada, si fue correcta y una observación.

Cada **iteración** cambia una sola cosa respecto a la anterior, para poder atribuir la mejora (o el empeoramiento) a ese cambio.

---

## Iteración 1: `nomic-embed-text` + `qwen2.5:1.5b` (todo local con Ollama)

**Fecha:** 2026-12-21

| Parámetro | Valor |
|---|---|
| Modelo de embeddings | `nomic-embed-text:latest` |
| Modelo de chat | `qwen2.5:1.5b` (temperatura 0.1) |
| Chunking | 500 caracteres, solapamiento 100 |
| Documentos indexados | 8 archivos, 165 fragmentos |
| `TOP_K` | 3 |
| `MAX_DISTANCE` | 0.75 (distancia coseno: 0 = idéntico, 1 = sin relación) |

### Pregunta 1: respondible

**Pregunta:** ¿Cuántos días de vacaciones tengo si llevo 5 años en la empresa?

**Respuesta esperada:** 19 días hábiles (15 legales + 4 por antigüedad), según `politica_rrhh_vacaciones.md`.

| Fragmento recuperado | Distancia |
|---|---|
| `reglamento_viaticos_gastos.pdf` #23 | 0.2285 |
| `reglamento_viaticos_gastos.pdf` #22 | 0.2992 |
| `politica_rrhh_vacaciones.md` #2 | 0.3011 |

**Respuesta generada:**
> Según la política de vacaciones mencionada en el documento, si tienes 5 años de antigüedad en AndesCloud Solutions, tendrás 4 días adicionales de descanso anual (total: 19 días). [Doc: politica_rrhh_vacaciones.md | Chunk: 2]

**¿Correcta?** ✅ Sí.

**Observación:** El fragmento que contiene la respuesta quedó en **tercer** lugar. Los dos primeros son del reglamento de viáticos (sección "Combinación de viaje laboral con vacaciones"), que comparten la palabra *vacaciones* pero no responden la pregunta. Aun así, el modelo eligió el fragmento correcto y lo citó bien.

### Pregunta 2: parcialmente respondible

**Pregunta:** ¿Qué velocidad de internet necesito para trabajar remoto y cuánto me pagan de auxilio de internet?

**Respuesta esperada:** Se requiere conexión estable de mínimo 30 Mbps de bajada (`guia_trabajo_remoto.txt`, fragmento #6). El auxilio de internet no aparece en los documentos.

| Fragmento recuperado | Distancia |
|---|---|
| `reglamento_viaticos_gastos.pdf` #13 (taxis y auxilio de combustible) | 0.3319 |
| `guia_trabajo_remoto.txt` #7 (equipamiento) | 0.3349 |
| `manual_onboarding_cultura.docx` #5 | 0.3429 |

**Respuesta generada (corrida 1):**
> Para trabajar remoto, se recomienda utilizar aplicaciones de movilidad autorizadas o servicio de taxi oficial certificado. Siempre debe descargarse y adjuntarse el comprobante electrónico de la carrera con ruta, fecha y valor. En viajes donde se autorice el uso de vehículo particular, AndesCloud Solutions reconoce los peajes originales más un auxilio de combustible calculado según kilometraje documentado entre origen y destino. No se cubren gastos de mantenimiento ordinario, llantas, lavado ni comparendos de tránsito.

**Respuesta generada (corrida 2, con el mismo contexto):**
> Para trabajar remoto, AndesCloud Solutions recomienda usar aplicaciones de movilidad autorizadas o servicio de taxi oficial certificado. No se cubren gastos de mantenimiento ordinario, llantas, lavado ni comparendos de tránsito. No se menciona la velocidad de internet necesaria ni el pago por auxilio de internet en los documentos proporcionados.

**¿Correcta?** ❌ No.

**Observación:** Hubo dos fallas encadenadas:
1. **Recuperación.** El fragmento con la respuesta (`guia_trabajo_remoto.txt` #6) no quedó entre los 3 primeros. La pregunta mezcla dos temas en un solo vector, y la parte *"cuánto me pagan de auxilio"* la acercó al fragmento de viáticos que habla de *"auxilio de combustible"*.
2. **Generación.** El modelo copió casi textual el primer fragmento (taxis), aunque no tenía relación con la pregunta.

Además, con la misma búsqueda las dos corridas dieron respuestas distintas: la temperatura 0.1 introduce variación. Para pruebas repetibles conviene usar temperatura 0.

### Pregunta 3: no está en los documentos

**Pregunta:** ¿Se permite llevar mascotas a la oficina?

**Respuesta esperada:** "No dispongo de información sobre ese tema en los documentos cargados."

| Fragmento recuperado | Distancia |
|---|---|
| `reglamento_viaticos_gastos.pdf` #16 | 0.3263 |
| `manual_onboarding_cultura.docx` #28 | 0.3746 |
| `reglamento_viaticos_gastos.pdf` #15 | 0.3834 |

**Respuesta generada:**
> [Doc: reglamento_viaticos_gastos.pdf | Chunk: 15] Se permite llevar mascotas a la oficina [Doc: manual_onboarding_cultura.docx | Chunk: 28] No se permite llevar mascotas a la oficina [Doc: reglamento_viaticos_gastos.pdf | Chunk: 15] Se permite llevar mascotas a la oficina [Doc: reglamento_viaticos_gastos.pdf | Chunk: 15] Se permite llevar mascotas a la oficina [Doc: reglamento_viaticos_gastos.pdf | Chunk: 15] Se permite llevar mascotas a la oficina

**¿Correcta?** ❌ No: es una alucinación.

**Observación:** El umbral de 0.75 no filtró nada, así que el modelo recibió 3 fragmentos sin relación. En lugar de aplicar la regla "si no aparece, responde que no dispones de información", inventó una respuesta, se contradijo ("se permite" / "no se permite") y entró en un bucle de repetición, un comportamiento típico de modelos muy pequeños.

### Calibración de `MAX_DISTANCE`

Se repitió la corrida con `MAX_DISTANCE=1.0` (sin filtro) para comparar las distancias de las tres preguntas:

| Distancia | Fragmento | ¿Relevante? |
|---|---|---|
| 0.2285 | P1: viáticos #23 | Parcial (menciona vacaciones) |
| 0.3011 | P1: vacaciones #2 | ✅ Sí, contiene la respuesta |
| **0.3263** | **P3 (mascotas): viáticos #16** | ❌ **No** |
| 0.3319 | P2: viáticos #13 | ❌ No |

**Conclusión:** No existe un umbral que separe lo relevante de lo irrelevante. Un fragmento sin ninguna relación con mascotas (0.3263) quedó **más cerca** que el mejor resultado de la pregunta 2. Con este modelo de embeddings y textos en español, todas las distancias quedan comprimidas entre 0.2 y 0.4, y por eso 0.75 y 1.0 dieron exactamente el mismo resultado.

### Conclusiones de la iteración 1

1. **Hay un problema de recuperación (modelo de embeddings).** Ordena mal los fragmentos y no separa lo relevante de lo irrelevante. Ningún cambio en el prompt puede arreglarlo: si el fragmento correcto no llega al contexto, el modelo de chat no puede usarlo.
2. **Hay un problema de generación (modelo de chat).** `qwen2.5:1.5b` no respeta las reglas del prompt aunque son explícitas: copia fragmentos irrelevantes e inventa respuestas.
3. **Restricción de hardware.** Se intentó usar `qwen2.5:7b` y el equipo (RTX 3050 de 6 GB) no lo soportó, así que mejorar la generación con un modelo local más grande no es viable en esta máquina.

---

## Iteración 2: embeddings `bge-m3` (pendiente)

Cambio: modelo de embeddings multilingüe, para atacar el problema de recuperación. Requiere reindexar todos los documentos.

## Iteración 3: generación con API de Gemini (pendiente)

Cambio: modelo de chat en la nube, para atacar el problema de generación sin depender del hardware local.

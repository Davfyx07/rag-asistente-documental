---
name: Consta
description: Respuestas desde tus documentos, con la evidencia de cada dato.
colors:
  accent-blue: "#2563EB"
  cite-ink: "#1D4ED8"
  cite-wash: "#EFF6FF"
  cite-wash-strong: "#DBEAFE"
  ink: "#111827"
  ink-quiet: "#374151"
  ink-secondary: "#4B5563"
  ink-muted: "#6B7280"
  canvas: "#FFFFFF"
  sidebar-paper: "#F9FAFB"
  surface-soft: "#F3F4F6"
  hairline: "#E5E7EB"
  hairline-strong: "#D1D5DB"
  danger: "#DC2626"
  danger-deep: "#B91C1C"
  online-green: "#16A34A"
typography:
  headline:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
    fontSize: "1.875rem"
    fontWeight: 650
    lineHeight: 1.2
    letterSpacing: "-0.025em"
  title:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
    fontSize: "1.35rem"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.02em"
  section:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 600
  body:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.7
  body-sm:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.35
  caption:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 400
    lineHeight: 1.6
  label:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 400
    fontFeature: "tnum"
  marker:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
    fontSize: "0.6875rem"
    fontWeight: 600
    lineHeight: 1
    fontFeature: "tnum"
rounded:
  xs: "4px"
  sm: "8px"
  base: "10px"
  md: "12px"
  lg: "16px"
  pill: "999px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "20px"
components:
  button-primary:
    backgroundColor: "{colors.accent-blue}"
    textColor: "{colors.canvas}"
    rounded: "{rounded.base}"
  button-danger:
    backgroundColor: "{colors.danger}"
    textColor: "{colors.canvas}"
    rounded: "{rounded.base}"
  button-danger-hover:
    backgroundColor: "{colors.danger-deep}"
  cite-marker:
    backgroundColor: "{colors.cite-wash}"
    textColor: "{colors.cite-ink}"
    typography: "{typography.marker}"
    rounded: "{rounded.pill}"
    padding: "1.6px 6px"
  cite-marker-hover:
    backgroundColor: "{colors.cite-wash-strong}"
  source-pill:
    backgroundColor: "{colors.cite-wash}"
    textColor: "{colors.cite-ink}"
    rounded: "{rounded.pill}"
  source-pill-selected:
    backgroundColor: "{colors.cite-wash-strong}"
    textColor: "{colors.cite-ink}"
  question-bubble:
    backgroundColor: "{colors.surface-soft}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    padding: "10.4px 16px"
  source-card:
    backgroundColor: "{colors.canvas}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "13.6px 16px 14.4px"
  no-evidence-notice:
    backgroundColor: "{colors.sidebar-paper}"
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.md}"
    padding: "13.6px 16px"
  file-type-badge:
    backgroundColor: "{colors.hairline}"
    textColor: "{colors.ink-quiet}"
    typography: "{typography.marker}"
    rounded: "{rounded.xs}"
  document-row-hover:
    backgroundColor: "{colors.surface-soft}"
    rounded: "{rounded.sm}"
---

# Design System: Consta

## Overview

**Creative North Star: "La nota al pie que se abre"**

Consta es el estándar de la categoría (un chat sobre documentos con citas) ejecutado sin ironía, a la altura de acabado de Perplexity y NotebookLM. La lectura manda: fondo blanco, tinta casi negra, una sola columna de respuesta de ancho legible y, al lado, la evidencia. Cada afirmación lleva un número pequeño en azul; al tocarlo, la tarjeta de su fuente se marca en la columna derecha con su similitud contra el mínimo exigido y el texto exacto del fragmento.

La densidad es de herramienta de trabajo, no de panel técnico: los datos técnicos (fragmento, distancia, umbral) están siempre visibles pero en tamaño de etiqueta y gris secundario, para que no compitan con la respuesta. Los controles son los widgets estándar de Streamlit 1.68 con el tema propio; el CSS solo ajusta lo que el tema no alcanza (citas, tarjetas de fuente, burbuja, lista de documentos).

Rechazos confirmados por el usuario: nada genérico, sin degradados, sin tarjetas con borde izquierdo de color, sin ventanas nativas del navegador (toda confirmación es un diálogo propio de la interfaz) y sin el nombre "AndesCloud" en la interfaz.

**Key Characteristics:**
- Un solo acento azul; todo lo demás es escala de grises fría.
- Plano: profundidad por bordes de 1px y fondos tonales, nunca por sombras.
- Evidencia en línea: marcador numerado en la respuesta, chips de fuente debajo, tarjeta con medidor a la derecha.
- Números tabulares en todo lo que se compara (similitud, distancia, conteos).
- "No lo sé" tiene su propio bloque, sereno y explicado.

## Colors

Escala de grises fría con un único azul que significa "evidencia o acción".

### Primary
- **Azul Evidencia** (accent-blue): botón primario, anillo de foco, barra de similitud y borde de la tarjeta de fuente activa.
- **Tinta de Cita** (cite-ink): texto de los marcadores numerados, chips de fuente y número de tarjeta.
- **Lavado de Cita** (cite-wash): fondo en reposo de marcadores, chips y número de tarjeta.
- **Lavado de Cita Fuerte** (cite-wash-strong): hover de marcadores y chips, chip seleccionado y color de selección de texto.

### Neutral
- **Tinta** (ink): texto principal, títulos, nombre de documento, marca del mínimo en el medidor.
- **Tinta Callada** (ink-quiet): texto del fragmento citado y de la etiqueta de tipo de archivo.
- **Gris Secundario** (ink-secondary): subtítulos, metadatos, conteos, explicación del estado vacío y del aviso sin evidencia.
- **Gris Apagado** (ink-muted): ícono de eliminar en reposo.
- **Lienzo** (canvas): fondo principal y de las tarjetas de fuente.
- **Papel Lateral** (sidebar-paper): barra lateral y fondo del aviso sin evidencia.
- **Superficie Suave** (surface-soft): burbuja de pregunta, hover de fila de documento, riel del medidor.
- **Filete** (hairline): bordes de 1px de tarjetas, divisor del estado del servicio, fondo de la etiqueta de tipo.
- **Filete Fuerte** (hairline-strong): borde discontinuo del panel vacío y barra de desplazamiento.

### Semánticos
- **Rojo Destructivo** (danger / danger-deep): solo acciones destructivas (botón "Eliminar" del diálogo, hover del ícono de eliminar) y el punto de servicio caído.
- **Verde En Línea** (online-green): solo el punto de "Servicio en línea".

### Named Rules
**The One Blue Rule.** El azul solo marca evidencia (citas, chips, medidor, tarjeta activa) o la acción principal. Nunca decora.

**The No Gradient Rule.** Todo color es plano. Ni fondos, ni botones, ni barras llevan degradado.

## Typography

**Body Font:** system-ui (con -apple-system, 'Segoe UI', Roboto, sans-serif)
**Icon Font:** Material Symbols Rounded (vía los íconos `:material/...:` de Streamlit)

**Character:** Una sola familia del sistema, de lectura neutra; la jerarquía sale de peso, tamaño y tracking negativo en los títulos, no de un contraste de familias.

### Hierarchy
- **Headline** (650, 1.875rem, 1.2, -0.025em): título del estado vacío y del estado sin conexión.
- **Title** (700, 1.35rem, -0.02em): la marca "Consta" en la barra lateral.
- **Section** (600, 0.9375rem): encabezados "Documentos" y "Fuentes", con su conteo al lado en 0.8125rem/500 gris.
- **Body** (400, 1rem, 1.7): la respuesta, limitada a 68ch; la pregunta en la burbuja usa 1.5.
- **Body-sm** (0.875rem): nombres de documento, nombre en tarjeta de fuente (600), subtítulo de marca, panel vacío.
- **Caption** (0.8125rem, 1.6): texto del fragmento citado (recortado a 4 líneas salvo en la tarjeta activa), "De: …", estado del servicio.
- **Label** (0.75rem, tabular): "Similitud 77%", "mínimo 68% · d = 0.2295", conteo de fragmentos.
- **Marker** (600, 0.6875rem, tabular): número de cita en superíndice (-0.35em) y etiqueta de tipo de archivo (mayúsculas, 0.04em).

### Named Rules
**The Tabular Evidence Rule.** Todo número que se compara (similitud, distancia, conteos, marcadores) usa `font-variant-numeric: tabular-nums`.

**The Pretty Wrap Rule.** Párrafos de respuesta, explicaciones y fragmentos usan `text-wrap: pretty`.

## Layout

Tres zonas en escritorio: barra lateral de documentos, columna de chat y columna "Fuentes" en proporción 1.75 : 1 con separación grande, dentro de un contenedor de máximo 1320px (padding superior 2.25rem). La columna de fuentes es pegajosa (top 1.25rem) y se desplaza por su cuenta hasta `100vh - 12rem`. La caja de pregunta queda fija abajo (`st.chat_input`, máximo 1000 caracteres).

La burbuja de pregunta se alinea a la derecha con ancho ajustado y máximo 85%; la respuesta y el aviso sin evidencia se limitan a 68ch. El ritmo de espaciado usa pasos de 4, 8, 12, 16 y 20px (en rem).

Por debajo de 640px la columna de fuentes desaparece: la fuente elegida se muestra bajo su propia respuesta y la burbuja usa el 100% del ancho. En dispositivos sin hover, el botón de eliminar de cada documento queda siempre visible y en flujo.

## Elevation & Depth

Sistema plano. El CSS propio no declara ninguna sombra: la profundidad sale de fondos tonales (lienzo blanco, barra lateral #F9FAFB, superficie suave #F3F4F6) y filetes de 1px. El estado "activo" de una tarjeta de fuente se marca con un anillo azul de 2px (borde de 1px más outline de 1px) que entra con 0.25s ease-out, no con elevación. Las únicas sombras visibles son las que Streamlit trae en sus diálogos y toasts.

### Named Rules
**The Ring Not Lift Rule.** Lo seleccionado se rodea, no se eleva: borde y outline en el azul de acento.

## Shapes

Esquinas suaves y consistentes: 4px para la etiqueta de tipo de archivo, 8px para la fila de documento, 10px como radio base del tema (botones, campos, uploader), 12px para tarjetas y avisos, 16px para la burbuja de pregunta (con la esquina inferior derecha en 4px, la cola del mensaje) y píldora completa para marcadores, chips, número de tarjeta y medidor. Los bordes son siempre de 1px y en los cuatro lados; el panel vacío usa borde discontinuo para leerse como "lugar por llenar".

### Named Rules
**The Four Sides Rule.** Un borde rodea la caja entera o no existe. Nunca una franja de color en un solo lado.

## Components

### Buttons
- **Shape:** radio base del tema (10px).
- **Primary:** fondo azul de acento, texto blanco; "Nueva consulta" a ancho completo con ícono `add`, deshabilitado sin conversación.
- **Secondary:** botón estándar del tema ("Indexar …", "Reintentar", "Cancelar", preguntas sugeridas con flecha a la derecha y texto en varias líneas).
- **Destructive:** el botón de confirmar eliminación es rojo (hover rojo profundo). El rojo nunca aparece en botones que no destruyen.
- **Tertiary icon:** ícono de eliminar por documento, gris apagado, invisible hasta hover/foco de la fila; rojo al pasar encima.
- **Focus:** outline de 2px azul de acento con 2px de separación en todo elemento enfocable.

### Chips (fuentes de la respuesta)
- **Style:** píldoras de `st.pills` en lavado de cita con texto tinta de cita y borde transparente: "1  nombre_documento · frag. 3".
- **State:** hover y seleccionado pasan a lavado fuerte; seleccionado suma borde azul de acento. Selección única; elegir una desmarca las de otras respuestas.

### Cita en línea (Signature Component)
Número en píldora de 0.6875rem en superíndice, pegado al texto. En la respuesta que muestra el panel es un enlace que abre y marca su tarjeta de fuente; en las demás es texto. Las citas del modelo `[Doc | Chunk]` siempre se reemplazan por estos números; el texto del modelo se escapa antes.

### Tarjeta de fuente con medidor (Signature Component)
- **Corner Style:** 12px.
- **Background:** lienzo blanco, borde filete de 1px.
- **Internal Padding:** 0.85rem 1rem 0.9rem.
- **Contenido:** número en píldora, nombre del documento (600), "fragmento N" a la derecha; medidor de 6px (riel superficie suave, relleno azul de acento, marca vertical en tinta en el mínimo exigido); línea de "Similitud X%" y "mínimo Y% · d = …"; fragmento entre puntos suspensivos recortado a 4 líneas.
- **Activa:** anillo azul de 2px y el fragmento completo.

### Burbuja de pregunta
Superficie suave, radio 16px con cola de 4px abajo a la derecha, alineada a la derecha, texto 1rem/1.5 en tinta.

### Aviso sin evidencia
Caja de papel lateral con borde filete completo, radio 12px, ícono `search_off` gris, título en 600 ("No encontré esto en tus documentos") y explicación en gris con el mínimo exigido. Nunca rojo: "no lo sé" no es un error.

### Lista de documentos
Fila con etiqueta de tipo en mayúsculas (fondo filete, 4px, ancho mínimo 2.9rem), nombre del documento sin extensión con cortes en los guiones bajos, conteo de fragmentos tabular a la derecha. Hover/foco: fondo superficie suave en 8px y el conteo cede su sitio al ícono de eliminar.

### Diálogos de confirmación
`st.dialog` con título que nombra la acción ("Eliminar documento", "Reemplazar documento", "Nueva consulta"), texto que dice qué se pierde con negritas en el objeto y la cantidad, y dos botones a ancho igual: "Cancelar" a la izquierda y la acción a la derecha.

### Estado del servicio
Al pie de la barra lateral, tras un filete superior: punto de 8px (verde en línea o rojo caído), "Servicio en línea" en 600 y debajo modelo, fragmentos y similitud mínima en caption gris.

### Inputs / Fields
Widgets estándar del tema (radio 10px, borde filete). El uploader oculta las instrucciones nativas y muestra un botón "Elegir archivo"; debajo, caption con formatos y límite de 50 MB.

## Do's and Don'ts

### Do:
- **Do** reservar el azul de acento (#2563EB) para evidencia y la acción principal.
- **Do** confirmar toda acción destructiva o de reemplazo con un `st.dialog` propio, con "Cancelar" y la acción nombrada.
- **Do** usar números tabulares en similitud, distancia, conteos y marcadores de cita.
- **Do** marcar la selección con anillo de 2px en el azul de acento, no con sombra.
- **Do** mostrar la ausencia de evidencia con el aviso neutro (papel lateral, borde completo, ícono `search_off`), explicando el mínimo exigido.
- **Do** limitar el texto de lectura a 68ch y transiciones a 0.15–0.25s ease-out, anuladas con `prefers-reduced-motion`.

### Don't:
- **Don't** usar degradados en ningún fondo, botón ni barra.
- **Don't** poner bordes de color en un solo lado de una tarjeta (el borde izquierdo de color está prohibido).
- **Don't** usar `alert`, `confirm` ni `prompt` del navegador.
- **Don't** mostrar "AndesCloud" ni ningún nombre de empresa en la interfaz; la marca es solo "Consta".
- **Don't** añadir sombras propias ni sombras de color.
- **Don't** poner etiquetas o kickers sobre los títulos.
- **Don't** usar el rojo fuera de acciones destructivas y del punto de servicio caído.

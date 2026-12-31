"""Funciones que convierten las respuestas de la API en HTML para la interfaz.

Son funciones puras (sin Streamlit), así que se pueden probar por separado.
Todo texto que viene del modelo o de los documentos se escapa antes de insertarlo.
"""
import html
import re
from typing import Any

# El modelo cita así: [Doc: archivo.md | Chunk: 2], [Doc: archivo.md | Chunk: 2, 3]
# o, a veces, [Doc: archivo.md | Chunk: 2, Chunk: 3]. Los tres formatos se aceptan.
PATRON_CITA = re.compile(r"\s*\[Doc:\s*([^|\]]+?)\s*\|\s*Chunk:\s*(\d+(?:\s*,\s*(?:Chunk:\s*)?\d+)*)\s*\]")
PATRON_NEGRITA = re.compile(r"\*\*(.+?)\*\*")
PATRON_MARKDOWN = re.compile(r"#{1,6}\s*|\*\*|__")


def plural(n: int, palabra: str) -> str:
    """'1 fragmento', '3 fragmentos'."""
    return f"{n} {palabra}" if n == 1 else f"{n} {palabra}s"


def respuesta_con_citas(texto: str, fuentes: list[dict[str, Any]], ancla: str | None) -> str:
    """Escapa el texto del modelo y cambia sus citas [Doc | Chunk] por marcadores numerados.

    El número de cada marcador es la posición de esa fuente en la lista `fuentes`.
    Una cita a un fragmento que no está en `fuentes` se descarta: solo se marca lo recuperado.
    Si la respuesta es la que muestra el panel, `ancla` es el prefijo de los id de sus tarjetas
    y cada marcador se vuelve un enlace a "#<ancla>-<n>".
    """
    numero = {(f["fuente"], f["chunk_id"]): n for n, f in enumerate(fuentes, start=1)}

    def reemplazar(cita: re.Match) -> str:
        doc = html.unescape(cita.group(1)).strip()
        posibles = [numero.get((doc, int(c))) for c in re.findall(r"\d+", cita.group(2))]
        nums = sorted({n for n in posibles if n})  # sin repetidos y en orden: "1 2", nunca "2 1"
        if ancla is None:
            return "".join(f'<span class="cita">{n}</span>' for n in nums)
        return "".join(f'<a class="cita" href="#{ancla}-{n}" title="Ver la fuente {n}">{n}</a>' for n in nums)

    seguro = html.escape(texto)  # nunca se inserta HTML del modelo sin escapar
    con_formato = PATRON_NEGRITA.sub(r"<strong>\1</strong>", PATRON_CITA.sub(reemplazar, seguro))
    parrafos = [p.strip().replace("\n", "<br>") for p in con_formato.split("\n\n") if p.strip()]
    return "".join(f"<p>{p}</p>" for p in parrafos)


def limpiar_fragmento(texto: str) -> str:
    """Quita la sintaxis Markdown (#, **, __) y marca con "…" que el fragmento es un recorte del documento."""
    return f"…{PATRON_MARKDOWN.sub('', texto).strip()}…"


def tarjeta_fuente(n: int, fuente: dict[str, Any], umbral: float, activa: bool, ancla: str | None = None) -> str:
    """HTML de una fuente: documento, fragmento, similitud frente al mínimo exigido y el texto exacto."""
    similitud = max(0.0, 1 - fuente["distancia"])
    minimo = 1 - umbral
    id_ancla = f' id="{ancla}"' if ancla else ""
    return f"""<div class="fuente{' activa' if activa else ''}"{id_ancla}>
<div class="fuente-cab"><span class="num">{n}</span><span class="fuente-doc">{html.escape(fuente["fuente"])}</span>
<span class="fuente-frag">fragmento {fuente["chunk_id"]}</span></div>
<div class="medidor" role="img" aria-label="Similitud {similitud:.0%}; el mínimo exigido es {minimo:.0%}">
<i style="width:{similitud * 100:.1f}%"></i><b style="left:{minimo * 100:.1f}%"></b></div>
<div class="medidor-txt"><span>Similitud {similitud:.0%}</span><span>mínimo {minimo:.0%} · d = {fuente["distancia"]:.4f}</span></div>
<p>{html.escape(limpiar_fragmento(fuente["texto"]))}</p></div>"""


def acortar(texto: str, largo: int = 26) -> str:
    """Recorta un texto largo con "…" para que quepa en un chip."""
    return texto if len(texto) <= largo else texto[: largo - 1] + "…"

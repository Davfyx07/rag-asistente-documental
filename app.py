"""Interfaz de Consta: chat sobre tus documentos, con la evidencia de cada respuesta.

Habla con la API (api.py) solo por HTTP; no importa la lógica RAG.
Ejecutar (con la API encendida):  streamlit run app.py
"""
import html
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote

import requests
import streamlit as st

from rag.config import API_URL

st.set_page_config(page_title="Consta", page_icon=":material/description:", layout="wide")

EXTENSIONES = ["txt", "md", "pdf", "docx"]
PREGUNTAS_SUGERIDAS = [
    "¿Cuántos días de vacaciones tengo si llevo 5 años en la empresa?",
    "¿Qué velocidad de internet necesito para trabajar remoto?",
    "¿Cuál es la longitud mínima de una contraseña?",
]
# El modelo cita así: [Doc: archivo.md | Chunk: 2] o [Doc: archivo.md | Chunk: 2, 3]
PATRON_CITA = re.compile(r"\s*\[Doc:\s*([^|\]]+?)\s*\|\s*Chunk:\s*([\d,\s]+)\]")

ESTILOS = """
<style>
::selection { background: #DBEAFE; color: #111827; }
* { scrollbar-width: thin; scrollbar-color: #D1D5DB transparent; }
:focus-visible { outline: 2px solid #2563EB !important; outline-offset: 2px; }
.stMainBlockContainer { max-width: 1320px; padding-top: 2.25rem; padding-bottom: 1.5rem; }
[data-testid="stSidebarContent"] { padding-top: .5rem; }
h1, h2, h3, h4, h5 { letter-spacing: -0.01em; }
.respuesta, .vacio-texto, .sin-info span, .fuente p, .panel-vacio, .panel-de { text-wrap: pretty; }

.marca { font-size: 1.35rem; font-weight: 700; letter-spacing: -0.02em; color: #111827; line-height: 1.2; }
.marca-sub { font-size: .875rem; color: #4B5563; margin: .15rem 0 .5rem; line-height: 1.4; }
.seccion { display: flex; align-items: baseline; gap: .4rem; font-size: .9375rem; font-weight: 600; color: #111827; margin: .75rem 0 .1rem; }
.seccion span { font-size: .8125rem; font-weight: 500; color: #4B5563; font-variant-numeric: tabular-nums; }

.st-key-lista_docs { gap: .3rem !important; }
[class*="st-key-doc_"] { position: relative; gap: .25rem !important; padding: .2rem .45rem; border-radius: 8px; transition: background-color .15s ease-out; }
[class*="st-key-doc_"] [data-testid="stElementContainer"]:has(button) { position: absolute; right: .3rem; top: 50%; transform: translateY(-50%); }
[class*="st-key-doc_"]:hover .doc-frag, [class*="st-key-doc_"]:focus-within .doc-frag { visibility: hidden; }
[class*="st-key-doc_"]:hover, [class*="st-key-doc_"]:focus-within { background: #F3F4F6; }
[class*="st-key-doc_"] button { color: #6B7280; opacity: 0; transition: opacity .15s ease-out, color .15s ease-out; }
[class*="st-key-doc_"]:hover button, [class*="st-key-doc_"]:focus-within button { opacity: 1; }
[class*="st-key-doc_"] button:hover { color: #DC2626; }
@media (hover: none) { [class*="st-key-doc_"] button { opacity: 1; }
    [class*="st-key-doc_"] [data-testid="stElementContainer"]:has(button) { position: static; transform: none; }
    [class*="st-key-doc_"]:hover .doc-frag, [class*="st-key-doc_"]:focus-within .doc-frag { visibility: visible; } }
[class*="st-key-doc_"] [data-testid="stElementContainer"]:has(.doc-fila) { flex: 1; min-width: 0; }
[class*="st-key-doc_"] [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
.doc-fila { display: flex; align-items: center; gap: .55rem; width: 100%; }
.ext { font-size: .6875rem; font-weight: 600; letter-spacing: .04em; text-transform: uppercase;
       color: #374151; background: #E5E7EB; border-radius: 4px; padding: .1rem .35rem; min-width: 2.9rem; text-align: center; }
.doc-nombre { font-size: .875rem; color: #111827; line-height: 1.35; flex: 1; min-width: 0; }
.doc-frag { font-size: .75rem; color: #4B5563; font-variant-numeric: tabular-nums; white-space: nowrap; }

.estado { font-size: .8125rem; color: #4B5563; line-height: 1.5; border-top: 1px solid #E5E7EB; padding-top: .9rem; margin-top: .5rem; }
.estado b { color: #111827; font-weight: 600; }
.punto { display: inline-block; width: .5rem; height: .5rem; border-radius: 50%; margin-right: .45rem; vertical-align: .05rem; }
.punto.ok { background: #16A34A; } .punto.caido { background: #DC2626; }

.vacio-titulo { font-size: 1.875rem; font-weight: 650; letter-spacing: -0.025em; color: #111827; margin: 2.75rem 0 .5rem; line-height: 1.2; }
.vacio-texto { font-size: 1rem; color: #4B5563; max-width: 34rem; line-height: 1.6; margin-bottom: 1.25rem; }

[class*="st-key-pregunta_"] { width: fit-content !important; max-width: 85%; margin-left: auto;
    background: #F3F4F6; border-radius: 16px 16px 4px 16px; padding: .65rem 1rem; }
[class*="st-key-pregunta_"] [data-testid="stMarkdownContainer"] p { margin: 0 !important; font-size: 1rem; line-height: 1.5; color: #111827; }
[class*="st-key-pregunta_"] [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
[data-testid="stButtonGroup"] div:has(> button) { flex-wrap: wrap; overflow: visible; row-gap: .4rem; }
.respuesta { font-size: 1rem; line-height: 1.7; color: #111827; max-width: 68ch; margin: .25rem 0 .6rem; }
.respuesta p { margin: 0 0 .6rem; }
.cita { display: inline; margin-left: .2rem; padding: .1rem .38rem; border-radius: 999px; background: #EFF6FF;
    color: #1D4ED8 !important; font-size: .6875rem; font-weight: 600; line-height: 1; position: relative; top: -.35em;
    text-decoration: none !important; font-variant-numeric: tabular-nums; transition: background-color .15s ease-out; }
.cita + .cita { margin-left: .15rem; }
a.cita:hover { background: #DBEAFE; }
.sin-info { display: flex; gap: .75rem; align-items: flex-start; background: #F9FAFB; border: 1px solid #E5E7EB;
    border-radius: 12px; padding: .85rem 1rem; max-width: 68ch; margin: .25rem 0 .6rem; }
.sin-info .icono { font-family: 'Material Symbols Rounded'; font-size: 1.25rem; color: #4B5563; line-height: 1.4; }
.sin-info b { display: block; color: #111827; font-weight: 600; margin-bottom: .15rem; }
.sin-info span { color: #4B5563; font-size: .9375rem; line-height: 1.55; }

[data-testid="stColumn"]:has(.st-key-panel_fuentes) { position: sticky; top: 1.25rem; align-self: flex-start;
    max-height: calc(100vh - 12rem); overflow-y: auto; padding: 0 .25rem 1.25rem 0; scroll-behavior: smooth; }
.panel-de { font-size: .8125rem; color: #4B5563; margin: 0 0 .9rem; line-height: 1.45; }
.panel-vacio { font-size: .875rem; color: #4B5563; line-height: 1.6; border: 1px dashed #D1D5DB; border-radius: 12px; padding: 1rem; }
.fuente { border: 1px solid #E5E7EB; outline: 1px solid transparent; border-radius: 12px; padding: .85rem 1rem .9rem;
    margin-bottom: .75rem; background: #FFFFFF; scroll-margin-top: .5rem; transition: border-color .25s ease-out, outline-color .25s ease-out; }
.fuente.activa, .fuente:target { border-color: #2563EB; outline-color: #2563EB; }
.fuente-cab { display: flex; align-items: baseline; gap: .5rem; margin-bottom: .6rem; }
.num { display: inline-flex; align-items: center; justify-content: center; min-width: 1.35rem; height: 1.35rem; border-radius: 999px;
       background: #EFF6FF; color: #1D4ED8; font-size: .75rem; font-weight: 600; font-variant-numeric: tabular-nums; flex: none; }
.fuente-doc { font-size: .875rem; font-weight: 600; color: #111827; overflow-wrap: anywhere; }
.fuente-frag { font-size: .75rem; color: #4B5563; margin-left: auto; white-space: nowrap; }
.medidor { position: relative; height: .375rem; background: #F3F4F6; border-radius: 999px; margin: .15rem 0 .4rem; }
.medidor i { position: absolute; inset: 0 auto 0 0; background: #2563EB; border-radius: 999px; }
.medidor b { position: absolute; top: -.2rem; width: 2px; height: .775rem; background: #111827; border-radius: 1px; }
.medidor-txt { display: flex; justify-content: space-between; font-size: .75rem; color: #4B5563; font-variant-numeric: tabular-nums; }
.fuente p { font-size: .8125rem; line-height: 1.6; color: #374151; margin: .6rem 0 0;
    display: -webkit-box; -webkit-line-clamp: 4; -webkit-box-orient: vertical; overflow: hidden; }
.fuente.activa p, .fuente:target p { display: block; }
.st-key-panel_fuentes:has(.fuente:target) .fuente.activa:not(:target) { border-color: #E5E7EB; outline-color: transparent; }
.st-key-panel_fuentes:has(.fuente:target) .fuente.activa:not(:target) p { display: -webkit-box; }
.fuente-movil { display: none; }
[data-testid="stButtonGroup"] button[data-variant="pills"] { background: #EFF6FF; color: #1D4ED8; border-color: transparent; }
[data-testid="stButtonGroup"] button[data-variant="pills"]:hover { background: #DBEAFE; }
[data-testid="stButtonGroup"] button[data-variant="pills"][aria-checked="true"] { background: #DBEAFE; border-color: #2563EB; color: #1D4ED8 !important; }
[data-testid="stButtonGroup"] button[data-variant="pills"] p { color: inherit !important; }
[class*="st-key-sugerida_"] button [data-testid="stMarkdownContainer"], [class*="st-key-sugerida_"] button p {
    white-space: normal; text-overflow: clip; overflow: visible; text-align: left; }
@media (prefers-reduced-motion: reduce) { * { transition: none !important; scroll-behavior: auto !important; } }
[data-testid="stFileUploaderDropzoneInstructions"] { display: none; }
[data-testid="stFileUploaderDropzone"] { padding: .75rem; }
[data-testid="stFileUploaderDropzone"] button, [data-testid="stFileUploaderDropzone"] button * { font-size: 0 !important; }
[data-testid="stFileUploaderDropzone"] button [data-testid="stIconMaterial"] { font-size: 1.125rem !important; }
[data-testid="stFileUploaderDropzone"] button::after { content: "Elegir archivo"; font-size: .875rem; margin-left: .4rem; }

.st-key-confirmar_eliminar button { background: #DC2626; border-color: #DC2626; }
.st-key-confirmar_eliminar button:hover { background: #B91C1C; border-color: #B91C1C; }
@media (max-width: 640px) { [data-testid="stColumn"]:has(.st-key-panel_fuentes) { display: none; }
    .fuente-movil { display: block; margin-top: .6rem; } [class*="st-key-pregunta_"] { max-width: 100%; } }
</style>
"""


class ErrorAPI(Exception):
    """Error de la API con un mensaje listo para mostrar al usuario."""


def llamar_api(metodo: str, ruta: str, timeout: float, **kwargs: Any) -> Any:
    """Hace una petición a la API y traduce cada fallo a un mensaje con su forma de resolverlo."""
    try:
        respuesta = requests.request(metodo, f"{API_URL}{ruta}", timeout=timeout, **kwargs)
    except requests.ConnectionError:
        raise ErrorAPI(f"No hay conexión con la API en {API_URL}. Inicia el servidor con `uvicorn api:app --reload` y vuelve a intentarlo.")
    except requests.Timeout:
        raise ErrorAPI("La API tardó demasiado en responder. Vuelve a intentarlo en un momento.")
    if not respuesta.ok:
        try:
            detalle = respuesta.json().get("detail")
        except ValueError:
            detalle = None
        if isinstance(detalle, list):  # errores de validación de Pydantic (422)
            detalle = "La pregunta debe tener entre 1 y 1000 caracteres."
        raise ErrorAPI(detalle or f"La API respondió con un error ({respuesta.status_code}).")
    return respuesta.json()


def respuesta_con_citas(texto: str, fuentes: list[dict[str, Any]], turno_en_panel: int | None) -> str:
    """Escapa el texto del modelo y cambia sus citas [Doc | Chunk] por marcadores numerados.

    Si la respuesta es la que muestra el panel, cada marcador es un enlace que abre su tarjeta de fuente.
    """
    numero = {(f["fuente"], f["chunk_id"]): n for n, f in enumerate(fuentes, start=1)}
    seguro = html.escape(texto)  # el texto viene del modelo: nunca se inserta HTML sin escapar

    def reemplazar(m: re.Match) -> str:
        doc = html.unescape(m.group(1)).strip()
        nums = [numero.get((doc, int(c))) for c in m.group(2).split(",") if c.strip().isdigit()]
        if turno_en_panel is None:
            return "".join(f'<span class="cita">{n}</span>' for n in sorted({n for n in nums if n}))
        return "".join(f'<a class="cita" href="#f{turno_en_panel}-{n}" title="Ver la fuente {n}">{n}</a>'
                       for n in sorted({n for n in nums if n}))

    con_citas = PATRON_CITA.sub(reemplazar, seguro)
    con_negritas = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", con_citas)
    parrafos = [p.strip().replace("\n", "<br>") for p in con_negritas.split("\n\n") if p.strip()]
    return "".join(f"<p>{p}</p>" for p in parrafos)


def limpiar_fragmento(texto: str) -> str:
    """Quita la sintaxis Markdown de los .md y marca que el fragmento es un recorte del documento."""
    return f"…{re.sub(r'#{1,6}\s*|\*\*|__', '', texto).strip()}…"


def tarjeta_fuente(n: int, fuente: dict[str, Any], umbral: float, activa: bool, ancla: str | None = None) -> str:
    """HTML de una fuente: documento, fragmento, similitud contra el mínimo exigido y el texto exacto."""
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
    return texto if len(texto) <= largo else texto[: largo - 1] + "…"


def avisar(tipo: str, texto: str) -> None:
    """Guarda un aviso para mostrarlo como toast en la siguiente ejecución (sobrevive al st.rerun)."""
    st.session_state.aviso = (tipo, texto)


def indexar(archivo: Any) -> None:
    with st.spinner(f"Indexando {archivo.name}. Con la capa gratuita de Gemini puede tardar hasta 2 minutos."):
        try:
            r = llamar_api("POST", "/documentos", timeout=600, files={"archivo": (archivo.name, archivo.getvalue())})
        except ErrorAPI as error:
            avisar("error", str(error))
            st.rerun()
    avisar("ok", f"{r['archivo']} indexado: {r['chunks']} fragmentos")
    st.session_state.subida_n += 1  # cambia la key del uploader para vaciarlo
    st.rerun()


@st.dialog("Reemplazar documento")
def confirmar_reemplazo(archivo: Any) -> None:
    st.markdown(f"Ya existe **{archivo.name}** en el índice. Si continúas, se reemplazará por el archivo nuevo y se volverán a generar sus fragmentos.")
    c1, c2 = st.columns(2)
    if c1.button("Cancelar", use_container_width=True, key="cancelar_reemplazo"):
        st.rerun()
    if c2.button("Reemplazar", type="primary", icon=":material/sync:", use_container_width=True, key="confirmar_reemplazo"):
        indexar(archivo)


@st.dialog("Eliminar documento")
def confirmar_eliminacion(nombre: str, fragmentos: int) -> None:
    st.markdown(f"Se borrará **{nombre}** y sus **{fragmentos} fragmentos** del índice. Las respuestas ya no podrán citarlo.")
    st.caption("Esta acción no se puede deshacer.")
    c1, c2 = st.columns(2)
    if c1.button("Cancelar", use_container_width=True, key="cancelar_eliminar"):
        st.rerun()
    if c2.button("Eliminar", type="primary", icon=":material/delete:", use_container_width=True, key="confirmar_eliminar"):
        try:
            llamar_api("DELETE", f"/documentos/{quote(nombre)}", timeout=30)
        except ErrorAPI as error:
            st.error(str(error))
            return
        avisar("ok", f"{nombre} eliminado")
        st.rerun()


@st.dialog("Nueva consulta")
def confirmar_nueva_consulta() -> None:
    st.markdown("Se borrará la conversación de esta pantalla. Tus documentos no cambian.")
    c1, c2 = st.columns(2)
    if c1.button("Cancelar", use_container_width=True, key="cancelar_nueva"):
        st.rerun()
    if c2.button("Empezar de nuevo", type="primary", use_container_width=True, key="confirmar_nueva"):
        st.session_state.turnos = []
        st.session_state.sel = None
        st.rerun()


def seleccionar_fuente(i: int) -> None:
    """Al elegir una cita, la muestra en el panel de fuentes y desmarca las de otras respuestas."""
    st.session_state.sel = (i, st.session_state[f"citas_{i}"])
    for k in range(len(st.session_state.turnos)):
        if k != i and f"citas_{k}" in st.session_state:
            st.session_state[f"citas_{k}"] = None


# ---------- estado ----------
st.session_state.setdefault("turnos", [])
st.session_state.setdefault("sel", None)  # (índice de la respuesta, número de fuente o None)
st.session_state.setdefault("subida_n", 0)
st.markdown(ESTILOS, unsafe_allow_html=True)

if aviso := st.session_state.pop("aviso", None):
    st.toast(aviso[1], icon=":material/check_circle:" if aviso[0] == "ok" else ":material/error:")

try:
    salud = llamar_api("GET", "/health", timeout=5)
    documentos: dict[str, int] = llamar_api("GET", "/documentos", timeout=10)
    error_conexion = None
except ErrorAPI as error:
    salud, documentos, error_conexion = None, {}, str(error)
umbral = salud["max_distance"] if salud else 0.32

# ---------- barra lateral: documentos ----------
with st.sidebar:
    st.markdown('<div class="marca">Consta</div><div class="marca-sub">Respuestas desde tus documentos</div>', unsafe_allow_html=True)
    if st.button("Nueva consulta", icon=":material/add:", type="primary", use_container_width=True,
                 disabled=not st.session_state.turnos):
        confirmar_nueva_consulta()

    st.markdown(f'<div class="seccion">Documentos <span>{len(documentos)}</span></div>', unsafe_allow_html=True)
    if not documentos and not error_conexion:
        st.caption("Todavía no hay documentos indexados. Sube el primero abajo.")
    with st.container(key="lista_docs"):
        for nombre, fragmentos in sorted(documentos.items()):
            ruta = Path(nombre)
            with st.container(key=f"doc_{nombre}", horizontal=True, vertical_alignment="center", wrap=False):
                st.markdown(f'<div class="doc-fila" title="{html.escape(nombre)} · {fragmentos} fragmentos">'
                            f'<span class="ext">{html.escape(ruta.suffix.lstrip("."))}</span>'
                            f'<span class="doc-nombre">{html.escape(ruta.stem).replace("_", "_<wbr>")}</span>'
                            f'<span class="doc-frag">{fragmentos}</span></div>', unsafe_allow_html=True)
                if st.button(":material/delete:", key=f"eliminar_{nombre}", help=f"Eliminar {nombre}", type="tertiary"):
                    confirmar_eliminacion(nombre, fragmentos)

    archivo = st.file_uploader("Agregar documento", type=EXTENSIONES, key=f"subida_{st.session_state.subida_n}",
                               disabled=bool(error_conexion))
    st.caption(".txt, .md, .pdf o .docx, hasta 50 MB.")
    if archivo and st.button(f"Indexar {archivo.name}", icon=":material/upload_file:", use_container_width=True):
        if Path(archivo.name).name in documentos:
            confirmar_reemplazo(archivo)
        else:
            indexar(archivo)

    if salud:
        st.markdown(f'<div class="estado"><span class="punto ok"></span><b>Servicio en línea</b><br>'
                    f'{html.escape(salud["chat_model"])} · {salud["chunks_indexados"]} fragmentos<br>'
                    f'Similitud mínima {1 - umbral:.0%}</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="estado"><span class="punto caido"></span><b>Sin conexión con la API</b></div>', unsafe_allow_html=True)

# ---------- área principal: chat + fuentes ----------
respondidos = [i for i, t in enumerate(st.session_state.turnos) if t.get("respuesta") is not None]
sel = st.session_state.sel
i_sel = sel[0] if sel and sel[0] in respondidos else (respondidos[-1] if respondidos else None)
activa = sel[1] if sel and sel[0] == i_sel else None

col_chat, col_fuentes = st.columns([1.75, 1], gap="large")

with col_chat:
    if error_conexion:
        st.markdown('<div class="vacio-titulo">No hay conexión con el servicio</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="vacio-texto">{html.escape(error_conexion).replace("`", "")}</div>', unsafe_allow_html=True)
        st.button("Reintentar", icon=":material/refresh:")
    elif not st.session_state.turnos:
        st.markdown('<div class="vacio-titulo">¿Qué quieres saber?</div>'
                    '<div class="vacio-texto">Consta responde solo con lo que dicen tus documentos y te muestra '
                    'de qué fragmento sacó cada dato. Si no lo encuentra, te lo dice.</div>', unsafe_allow_html=True)
        for sugerida in PREGUNTAS_SUGERIDAS:
            if st.button(sugerida, icon=":material/arrow_forward:", icon_position="right", key=f"sugerida_{sugerida}"):
                st.session_state.turnos.append({"pregunta": sugerida, "respuesta": None})
                st.rerun()

    for i, turno in enumerate(st.session_state.turnos):
        with st.container(key=f"pregunta_{i}"):
            st.markdown(f'<p>{html.escape(turno["pregunta"])}</p>', unsafe_allow_html=True)

        if turno.get("error"):
            st.error(turno["error"], icon=":material/error:")
            if st.button("Reintentar", icon=":material/refresh:", key=f"reintentar_{i}"):
                turno.update(respuesta=None, error=None)
                st.rerun()
        elif turno["respuesta"] is None:
            with st.spinner("Buscando en tus documentos…"):
                try:
                    r = llamar_api("POST", "/preguntar", timeout=180, json={"pregunta": turno["pregunta"]})
                    turno.update(respuesta=r["respuesta"], fuentes=r["fuentes"])
                    st.session_state.sel = (i, None)
                except ErrorAPI as error:
                    turno["error"] = str(error)
            st.rerun()
        elif not turno["fuentes"]:
            st.markdown('<div class="sin-info"><span class="icono">search_off</span><div><b>No encontré esto en tus documentos</b>'
                        f'<span>Ningún fragmento alcanzó la similitud mínima del {1 - umbral:.0%}, así que no se le preguntó al modelo. '
                        'Prueba con otras palabras o sube el documento que lo contiene.</span></div></div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="respuesta">{respuesta_con_citas(turno["respuesta"], turno["fuentes"], i if i == i_sel else None)}</div>',
                        unsafe_allow_html=True)
            fuentes = turno["fuentes"]
            st.pills("Fuentes de esta respuesta", options=list(range(1, len(fuentes) + 1)), key=f"citas_{i}",
                     format_func=lambda n, f=fuentes: f"{n}  {acortar(Path(f[n - 1]['fuente']).stem)} · frag. {f[n - 1]['chunk_id']}",
                     selection_mode="single", on_change=seleccionar_fuente, args=(i,), label_visibility="collapsed")
            if i == i_sel and activa:  # en el celular el panel se oculta: la fuente elegida va bajo su respuesta
                st.markdown(f'<div class="fuente-movil">{tarjeta_fuente(activa, fuentes[activa - 1], umbral, True)}</div>',
                            unsafe_allow_html=True)

with col_fuentes:
    with st.container(key="panel_fuentes"):
        st.markdown('<div class="seccion">Fuentes</div>', unsafe_allow_html=True)
        if i_sel is None:
            st.markdown('<div class="panel-vacio">Aquí verás los fragmentos que respaldan cada respuesta: '
                        'de qué documento salen, qué tan parecidos son a tu pregunta y su texto exacto.</div>', unsafe_allow_html=True)
        else:
            turno = st.session_state.turnos[i_sel]
            st.markdown(f'<div class="panel-de">De: {html.escape(turno["pregunta"])}</div>', unsafe_allow_html=True)
            if not turno["fuentes"]:
                st.markdown('<div class="panel-vacio">Sin fuentes: ningún fragmento fue lo bastante parecido a la pregunta.</div>',
                            unsafe_allow_html=True)
            for n, fuente in enumerate(turno["fuentes"], start=1):
                st.markdown(tarjeta_fuente(n, fuente, umbral, activa == n, f"f{i_sel}-{n}"), unsafe_allow_html=True)

st.chat_input("Pregunta sobre tus documentos…", key="entrada", max_chars=1000, disabled=bool(error_conexion),
              on_submit=lambda: st.session_state.turnos.append({"pregunta": st.session_state.entrada, "respuesta": None}))

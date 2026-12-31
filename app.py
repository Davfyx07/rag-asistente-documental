"""Interfaz web (Streamlit): chat sobre los documentos, con la evidencia de cada respuesta.

Habla con la API (api.py) solo por HTTP, así que la API debe estar encendida.
Ejecutar desde la raíz del proyecto:  streamlit run app.py

Streamlit vuelve a ejecutar este archivo de arriba abajo con cada interacción;
lo que debe sobrevivir entre ejecuciones (la conversación, la fuente elegida)
vive en st.session_state.
"""
import html
from pathlib import Path
from typing import Any
from urllib.parse import quote

import streamlit as st

from rag import config
from ui.cliente_api import ErrorAPI, llamar_api
from ui.componentes import acortar, plural, respuesta_con_citas, tarjeta_fuente

st.set_page_config(page_title="RAG", page_icon=":material/description:", layout="wide")

ESTILOS = Path(__file__).parent / "ui" / "estilos.css"
EXTENSIONES = sorted(e.lstrip(".") for e in config.ALLOWED_EXTENSIONS)
PREGUNTAS_SUGERIDAS = [
    "¿Cuántos días de vacaciones tengo si llevo 5 años en la empresa?",
    "¿Qué velocidad de internet necesito para trabajar remoto?",
    "¿Cuál es la longitud mínima de una contraseña?",
]


# ---------- acciones ----------
def avisar(tipo: str, texto: str) -> None:
    """Guarda un aviso para mostrarlo como toast en la siguiente ejecución (sobrevive a st.rerun)."""
    st.session_state.aviso = (tipo, texto)


def indexar(archivo: Any) -> None:
    """Sube el archivo a la API, que lo guarda y lo indexa."""
    with st.spinner(f"Indexando {archivo.name}. Con la capa gratuita de Gemini puede tardar hasta 2 minutos."):
        try:
            r = llamar_api("POST", "/documentos", timeout=600, files={"archivo": (archivo.name, archivo.getvalue())})
        except ErrorAPI as error:
            avisar("error", str(error))
        else:
            avisar("ok", f"{r['archivo']} indexado: {plural(r['chunks'], 'fragmento')}")
            st.session_state.subida_n += 1  # cambiar la key del uploader lo vacía
    st.rerun()


def seleccionar_fuente(i: int) -> None:
    """Al elegir un chip, su fuente queda resaltada en el panel."""
    st.session_state.sel = (i, st.session_state[f"citas_{i}"])


# ---------- diálogos de confirmación (en la app, nunca alertas del navegador) ----------
@st.dialog("Reemplazar documento")
def confirmar_reemplazo(archivo: Any) -> None:
    st.markdown(f"Ya existe **{archivo.name}** en el índice. Si continúas, se reemplazará por el archivo nuevo "
                "y se volverán a generar sus fragmentos.")
    c1, c2 = st.columns(2)
    if c1.button("Cancelar", width="stretch", key="cancelar_reemplazo"):
        st.rerun()
    if c2.button("Reemplazar", type="primary", icon=":material/sync:", width="stretch", key="confirmar_reemplazo"):
        indexar(archivo)


@st.dialog("Eliminar documento")
def confirmar_eliminacion(nombre: str, fragmentos: int) -> None:
    st.markdown(f"Se borrará **{nombre}** y sus **{plural(fragmentos, 'fragmento')}** del índice. Las respuestas ya no podrán citarlo.")
    st.caption("Esta acción no se puede deshacer.")
    c1, c2 = st.columns(2)
    if c1.button("Cancelar", width="stretch", key="cancelar_eliminar"):
        st.rerun()
    if c2.button("Eliminar", type="primary", icon=":material/delete:", width="stretch", key="confirmar_eliminar"):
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
    if c1.button("Cancelar", width="stretch", key="cancelar_nueva"):
        st.rerun()
    if c2.button("Empezar de nuevo", type="primary", width="stretch", key="confirmar_nueva"):
        st.session_state.turnos = []
        st.session_state.sel = None
        st.rerun()


# ---------- estado ----------
# turnos: [{"pregunta", "respuesta", "fuentes", "error"}]; respuesta None = pendiente de pedir a la API.
st.session_state.setdefault("turnos", [])
st.session_state.setdefault("sel", None)  # (índice de la respuesta, número de fuente o None)
st.session_state.setdefault("subida_n", 0)

# Solo pueden quedar marcados los chips de la respuesta elegida. Se limpia aquí,
# antes de crear los widgets, porque Streamlit no deja cambiarlos después.
turno_elegido = st.session_state.sel[0] if st.session_state.sel else None
for clave in [c for c in st.session_state if str(c).startswith("citas_") and c != f"citas_{turno_elegido}"]:
    st.session_state[clave] = None
st.markdown(f"<style>{ESTILOS.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

if aviso := st.session_state.pop("aviso", None):
    st.toast(aviso[1], icon=":material/check_circle:" if aviso[0] == "ok" else ":material/error:")

try:
    salud = llamar_api("GET", "/health", timeout=5)
    documentos: dict[str, int] = llamar_api("GET", "/documentos", timeout=10)
    error_conexion = None
except ErrorAPI as error:
    salud, documentos, error_conexion = None, {}, str(error)
umbral = salud["max_distance"] if salud else config.MAX_DISTANCE

# ---------- barra lateral: documentos y estado ----------
with st.sidebar:
    st.markdown('<div class="marca">RAG</div><div class="marca-sub">Respuestas desde tus documentos</div>',
                unsafe_allow_html=True)
    if st.button("Nueva consulta", icon=":material/add:", type="primary", width="stretch",
                 disabled=not st.session_state.turnos):
        confirmar_nueva_consulta()

    st.markdown(f'<div class="seccion">Documentos <span>{len(documentos)}</span></div>', unsafe_allow_html=True)
    if not documentos and not error_conexion:
        st.caption("Todavía no hay documentos indexados. Sube el primero abajo.")
    with st.container(key="lista_docs"):
        for nombre, fragmentos in sorted(documentos.items()):
            ruta = Path(nombre)
            with st.container(key=f"doc_{nombre}", horizontal=True, vertical_alignment="center", wrap=False):
                # <wbr> deja que los nombres_con_guiones_bajos partan línea en los "_"
                st.markdown(f'<div class="doc-fila" title="{html.escape(nombre)} · {plural(fragmentos, 'fragmento')}">'
                            f'<span class="ext">{html.escape(ruta.suffix.lstrip("."))}</span>'
                            f'<span class="doc-nombre">{html.escape(ruta.stem).replace("_", "_<wbr>")}</span>'
                            f'<span class="doc-frag">{fragmentos}</span></div>', unsafe_allow_html=True)
                if st.button(":material/delete:", key=f"eliminar_{nombre}", help=f"Eliminar {nombre}", type="tertiary"):
                    confirmar_eliminacion(nombre, fragmentos)

    archivo = st.file_uploader("Agregar documento", type=EXTENSIONES, key=f"subida_{st.session_state.subida_n}",
                               disabled=bool(error_conexion))
    tipos = [f".{e}" for e in EXTENSIONES]
    st.caption(f"{', '.join(tipos[:-1])} o {tipos[-1]}, hasta {config.MAX_FILE_SIZE_MB} MB.")
    if archivo and st.button(f"Indexar {archivo.name}", icon=":material/upload_file:", width="stretch"):
        if Path(archivo.name).name in documentos:
            confirmar_reemplazo(archivo)
        else:
            indexar(archivo)

    if salud:
        st.markdown(f'<div class="estado"><span class="punto ok"></span><b>Servicio en línea</b><br>'
                    f'{html.escape(salud["chat_model"])} · {plural(salud["chunks_indexados"], "fragmento")}<br>'
                    f'Similitud mínima {1 - umbral:.0%}</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="estado"><span class="punto caido"></span><b>Sin conexión con la API</b></div>',
                    unsafe_allow_html=True)

# ---------- área principal: chat + panel de fuentes ----------
# El panel muestra la respuesta elegida, o la última si no se ha elegido ninguna.
respondidos = [i for i, t in enumerate(st.session_state.turnos) if t.get("respuesta") is not None]
sel = st.session_state.sel
i_sel = sel[0] if sel and sel[0] in respondidos else (respondidos[-1] if respondidos else None)
activa = sel[1] if sel and sel[0] == i_sel else None
ancla = f"f{i_sel}"  # prefijo de los id de las tarjetas del panel: los marcadores enlazan a "#f<turno>-<n>"

col_chat, col_fuentes = st.columns([1.75, 1], gap="large")

with col_chat:
    if error_conexion:
        st.markdown('<div class="vacio-titulo">No hay conexión con el servicio</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="vacio-texto">{html.escape(error_conexion).replace("`", "")}</div>', unsafe_allow_html=True)
        st.button("Reintentar", icon=":material/refresh:")  # cualquier clic vuelve a ejecutar el script
    elif not st.session_state.turnos:
        st.markdown('<div class="vacio-titulo">¿Qué quieres saber?</div>'
                    '<div class="vacio-texto">Responde solo con lo que dicen tus documentos y te muestra '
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
        elif turno["respuesta"] is None:  # turno pendiente: se pregunta a la API y se vuelve a dibujar
            with st.spinner("Buscando en tus documentos…"):
                try:
                    r = llamar_api("POST", "/preguntar", timeout=180, json={"pregunta": turno["pregunta"]})
                    turno.update(respuesta=r["respuesta"], fuentes=r["fuentes"])
                    st.session_state.sel = (i, None)  # el panel pasa a la respuesta nueva
                except ErrorAPI as error:
                    turno["error"] = str(error)
            st.rerun()
        elif not turno["fuentes"]:
            st.markdown('<div class="sin-info"><span class="icono">search_off</span><div><b>No encontré esto en tus documentos</b>'
                        f'<span>Ningún fragmento alcanzó la similitud mínima del {1 - umbral:.0%}, así que no se le preguntó al modelo. '
                        'Prueba con otras palabras o sube el documento que lo contiene.</span></div></div>', unsafe_allow_html=True)
        else:
            fuentes = turno["fuentes"]
            st.markdown(f'<div class="respuesta">{respuesta_con_citas(turno["respuesta"], fuentes, ancla if i == i_sel else None)}</div>',
                        unsafe_allow_html=True)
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
                        'de qué documento salen, qué tan parecidos son a tu pregunta y su texto exacto.</div>',
                        unsafe_allow_html=True)
        else:
            turno = st.session_state.turnos[i_sel]
            st.markdown(f'<div class="panel-de">De: {html.escape(turno["pregunta"])}</div>', unsafe_allow_html=True)
            if not turno["fuentes"]:
                st.markdown('<div class="panel-vacio">Sin fuentes: ningún fragmento fue lo bastante parecido a la pregunta.</div>',
                            unsafe_allow_html=True)
            for n, fuente in enumerate(turno["fuentes"], start=1):
                st.markdown(tarjeta_fuente(n, fuente, umbral, activa == n, f"{ancla}-{n}"), unsafe_allow_html=True)

st.chat_input("Pregunta sobre tus documentos…", key="entrada", max_chars=1000, disabled=bool(error_conexion),
              on_submit=lambda: st.session_state.turnos.append({"pregunta": st.session_state.entrada, "respuesta": None}))

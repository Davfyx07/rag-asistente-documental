"""Pruebas de los componentes HTML de la interfaz: escape y marcadores de cita."""
from ui.componentes import acortar, limpiar_fragmento, plural, respuesta_con_citas, tarjeta_fuente

FUENTES = [
    {"fuente": "rrhh.md", "chunk_id": 2, "distancia": 0.2, "texto": "## Vacaciones\n**19 días**"},
    {"fuente": "rrhh.md", "chunk_id": 3, "distancia": 0.3, "texto": "Antigüedad"},
]


def test_el_html_del_modelo_se_escapa():
    html = respuesta_con_citas("<script>alert(1)</script>", FUENTES, None)
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_citas_se_vuelven_marcadores_ordenados_y_sin_repetir():
    html = respuesta_con_citas("Son 19 días [Doc: rrhh.md | Chunk: 3, 2, 3].", FUENTES, None)
    assert html == '<p>Son 19 días<span class="cita">1</span><span class="cita">2</span>.</p>'


def test_cita_con_chunk_repetido_tambien_se_reconoce():
    html = respuesta_con_citas("Son 19 días [Doc: rrhh.md | Chunk: 2, Chunk: 3].", FUENTES, None)
    assert html == '<p>Son 19 días<span class="cita">1</span><span class="cita">2</span>.</p>'


def test_cita_a_un_fragmento_no_recuperado_se_descarta():
    html = respuesta_con_citas("Dato [Doc: otro.pdf | Chunk: 9]", FUENTES, None)
    assert html == "<p>Dato</p>"


def test_en_el_panel_los_marcadores_son_enlaces_a_su_tarjeta():
    html = respuesta_con_citas("Son 19 días [Doc: rrhh.md | Chunk: 2]", FUENTES, ancla="f4v0")
    assert 'href="#f4v0-1"' in html


def test_negritas_y_parrafos():
    assert respuesta_con_citas("**Sí**\n\nSegundo", [], None) == "<p><strong>Sí</strong></p><p>Segundo</p>"


def test_tarjeta_escapa_el_nombre_y_muestra_la_similitud():
    tarjeta = tarjeta_fuente(1, {**FUENTES[0], "fuente": "<b>x</b>.md"}, umbral=0.32, activa=True, ancla="f0-1")
    assert "&lt;b&gt;x&lt;/b&gt;.md" in tarjeta
    assert "Similitud 80%" in tarjeta and "mínimo 68%" in tarjeta
    assert 'id="f0-1"' in tarjeta and "fuente activa" in tarjeta


def test_limpiar_fragmento_quita_markdown():
    assert limpiar_fragmento("## Vacaciones\n**19 días**") == "…Vacaciones\n19 días…"


def test_plural():
    assert plural(1, "fragmento") == "1 fragmento"
    assert plural(3, "fragmento") == "3 fragmentos"


def test_acortar():
    assert acortar("corto") == "corto"
    assert acortar("politica_seguridad_informacion", 10) == "politica_…"

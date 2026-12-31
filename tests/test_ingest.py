"""Pruebas de la ingesta: lectura, limpieza, chunking e indexación segura."""
import pytest

from rag import ingest


def test_limpiar_texto_colapsa_espacios_y_saltos():
    assert ingest.limpiar_texto("  Hola\n\n  mundo\t !  ") == "Hola mundo !"


def test_chunks_respetan_tamano_y_solapamiento():
    texto = "".join(chr(97 + i % 26) for i in range(1200))  # sin espacios, para que strip() no recorte
    chunks = ingest.dividir_en_chunks(texto, chunk_size=500, overlap=100)

    assert [len(c) for c in chunks] == [500, 500, 400]  # empiezan en 0, 400 y 800
    assert chunks[0][-100:] == chunks[1][:100]  # el final de uno se repite al inicio del siguiente


def test_texto_vacio_no_genera_chunks():
    assert ingest.dividir_en_chunks("   ") == []


@pytest.mark.parametrize("overlap", [-1, 500, 600])
def test_overlap_invalido_falla(overlap):
    with pytest.raises(ValueError):
        ingest.dividir_en_chunks("texto", chunk_size=500, overlap=overlap)


def test_extraer_texto_lee_txt_con_bom(tmp_path):
    ruta = tmp_path / "nota.txt"
    ruta.write_bytes("\ufeffVacaciones: 15 días".encode("utf-8"))
    assert ingest.extraer_texto(ruta) == "Vacaciones: 15 días"


def test_extraer_texto_rechaza_formato_no_soportado(tmp_path):
    ruta = tmp_path / "hoja.xlsx"
    ruta.write_bytes(b"")
    with pytest.raises(ValueError):
        ingest.extraer_texto(ruta)


def test_si_fallan_los_embeddings_no_se_borra_la_version_anterior(tmp_path, monkeypatch):
    """Si la API de embeddings falla a mitad de camino, el documento viejo sigue en el índice."""
    ruta = tmp_path / "politica.txt"
    ruta.write_text("a" * 1200, encoding="utf-8")
    llamadas = {"embeddings": 0, "borrados": []}

    def embedding_que_falla(_texto):
        llamadas["embeddings"] += 1
        if llamadas["embeddings"] == 2:
            raise RuntimeError("429 RESOURCE_EXHAUSTED")
        return [0.1, 0.2]

    monkeypatch.setattr(ingest.llm_provider, "generar_embedding", embedding_que_falla)
    monkeypatch.setattr(ingest.vector_store, "eliminar_fuente", llamadas["borrados"].append)

    with pytest.raises(RuntimeError):
        ingest.indexar_archivo(ruta)
    assert llamadas["borrados"] == []


def test_indexar_archivo_reemplaza_y_guarda_metadatos(tmp_path, monkeypatch):
    ruta = tmp_path / "guia.md"
    ruta.write_text("b" * 600, encoding="utf-8")
    guardado = {}

    monkeypatch.setattr(ingest.llm_provider, "generar_embedding", lambda _t: [0.5])
    monkeypatch.setattr(ingest.vector_store, "eliminar_fuente", lambda nombre: guardado.setdefault("borrado", nombre))
    monkeypatch.setattr(ingest.vector_store, "guardar_chunks", lambda **datos: guardado.update(datos))

    assert ingest.indexar_archivo(ruta) == 2
    assert guardado["borrado"] == "guia.md"
    assert guardado["ids"] == ["guia.md_chunk_0", "guia.md_chunk_1"]
    assert guardado["metadatas"] == [{"fuente": "guia.md", "chunk_id": 0}, {"fuente": "guia.md", "chunk_id": 1}]

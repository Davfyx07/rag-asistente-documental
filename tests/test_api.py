"""Pruebas de la API: validación de entrada, rutas seguras y consistencia ante fallos."""
import pytest
from fastapi.testclient import TestClient

import api


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    """API con una carpeta de documentos temporal y un índice vacío falso."""
    monkeypatch.setattr(api.config, "DOCS_DIR", tmp_path)
    monkeypatch.setattr(api.vector_store, "listar_fuentes", lambda: {})
    monkeypatch.setattr(api.vector_store, "eliminar_fuente", lambda _nombre: None)
    return TestClient(api.app)


def test_rechaza_extension_no_permitida(cliente, tmp_path):
    r = cliente.post("/documentos", files={"archivo": ("script.exe", b"MZ")})
    assert r.status_code == 400
    assert list(tmp_path.iterdir()) == []


def test_el_nombre_del_archivo_no_puede_salir_de_la_carpeta(cliente, tmp_path, monkeypatch):
    monkeypatch.setattr(api.ingest, "indexar_archivo", lambda _ruta: 2)

    r = cliente.post("/documentos", files={"archivo": ("../../fuera.txt", b"hola")})

    assert r.json() == {"archivo": "fuera.txt", "chunks": 2}
    assert (tmp_path / "fuera.txt").read_bytes() == b"hola"
    assert api._nombre_seguro("../../.env") == ".env"


def test_si_la_indexacion_falla_se_restaura_el_archivo_anterior(cliente, tmp_path, monkeypatch):
    (tmp_path / "politica.txt").write_bytes(b"version vieja")
    monkeypatch.setattr(api.ingest, "indexar_archivo", lambda _ruta: 1 / 0)

    r = cliente.post("/documentos", files={"archivo": ("politica.txt", b"version nueva")})

    assert r.status_code == 500
    assert (tmp_path / "politica.txt").read_bytes() == b"version vieja"


def test_si_la_indexacion_falla_no_queda_un_archivo_nuevo_suelto(cliente, tmp_path, monkeypatch):
    monkeypatch.setattr(api.ingest, "indexar_archivo", lambda _ruta: 1 / 0)

    r = cliente.post("/documentos", files={"archivo": ("nuevo.txt", b"contenido")})

    assert r.status_code == 500
    assert not (tmp_path / "nuevo.txt").exists()


def test_eliminar_documento_inexistente_da_404(cliente):
    assert cliente.delete("/documentos/no_existe.txt").status_code == 404


def test_eliminar_documento_borra_archivo(cliente, tmp_path):
    (tmp_path / "viejo.md").write_text("x", encoding="utf-8")

    r = cliente.delete("/documentos/viejo.md")

    assert r.json() == {"eliminado": "viejo.md"}
    assert not (tmp_path / "viejo.md").exists()


@pytest.mark.parametrize("cuerpo", [{"pregunta": ""}, {"pregunta": "x" * 1001}, {"pregunta": "hola", "top_k": 0}])
def test_preguntar_valida_la_entrada(cliente, cuerpo):
    assert cliente.post("/preguntar", json=cuerpo).status_code == 422

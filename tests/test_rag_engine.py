"""Pruebas del orquestador: filtro por umbral, armado del prompt y caso sin información."""
import pytest

from rag import rag_engine


def fragmento(fuente, chunk_id, distancia, texto="texto"):
    return {"id": f"{fuente}_chunk_{chunk_id}", "texto": texto, "fuente": fuente, "chunk_id": chunk_id, "distancia": distancia}


@pytest.fixture
def busqueda(monkeypatch):
    """Reemplaza embeddings, búsqueda y LLM; devuelve el dict donde quedan las llamadas al LLM."""
    estado = {"resultados": [], "prompts": []}
    monkeypatch.setattr(rag_engine.config, "MAX_DISTANCE", 0.32)
    monkeypatch.setattr(rag_engine.llm_provider, "generar_embedding", lambda _t: [0.1])
    monkeypatch.setattr(rag_engine.vector_store, "buscar_similares", lambda _v, _k: estado["resultados"])

    def llm_falso(system_prompt, user_prompt):
        estado["prompts"].append(user_prompt)
        return "Tienes 19 días [Doc: rrhh.md | Chunk: 2]"

    monkeypatch.setattr(rag_engine.llm_provider, "generar_respuesta", llm_falso)
    return estado


def test_sin_fragmentos_relevantes_no_llama_al_llm(busqueda):
    busqueda["resultados"] = [fragmento("cafe.md", 0, 0.41)]

    r = rag_engine.responder_pregunta("¿Se permiten mascotas?")

    assert r["respuesta"] == rag_engine.SIN_INFORMACION
    assert r["fuentes"] == []
    assert busqueda["prompts"] == []


def test_solo_los_fragmentos_bajo_el_umbral_llegan_al_prompt(busqueda):
    busqueda["resultados"] = [fragmento("rrhh.md", 2, 0.21, "19 días"), fragmento("cafe.md", 0, 0.35, "espresso")]

    r = rag_engine.responder_pregunta("  ¿Cuántos días de vacaciones tengo?  ")

    assert [f["fuente"] for f in r["fuentes"]] == ["rrhh.md"]
    assert r["pregunta"] == "¿Cuántos días de vacaciones tengo?"
    prompt = busqueda["prompts"][0]
    assert "[Doc: rrhh.md | Chunk: 2]\n19 días" in prompt
    assert "espresso" not in prompt
    assert prompt.endswith("<pregunta>\n¿Cuántos días de vacaciones tengo?\n</pregunta>")


def test_pregunta_vacia_falla():
    with pytest.raises(ValueError):
        rag_engine.responder_pregunta("   ")

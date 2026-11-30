from io import BytesIO
import json
from pathlib import Path
import sys
from unittest.mock import patch
from zipfile import ZipFile

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"
sys.path.insert(0, str(APP.parent / "agente_triz" / "src"))
import agente_triz


def iniciar():
    app = AppTest.from_file(str(APP), default_timeout=30)
    app.session_state["banco_triz"] = [
        {"titulo": "Segmentar", "url": "https://example.com/video",
         "herramientas_triz": ["contradicciones"],
         "principios_inventivos": ["01_segmentacion"], "notas_originales": "Separar etapas"},
        {"titulo": "Invertir", "url": "https://example.com/invertir",
         "herramientas_triz": ["problema_generico"],
         "principios_inventivos": ["13_inversion"]},
        {"titulo": "Sin principio", "url": "https://example.com/sin",
         "herramientas_triz": ["contradicciones"]},
    ]
    return app.run()


class AgenteSimulado:
    prompts = []
    cerrado = False
    error = False

    def consultar(self, prompt):
        self.prompts.append(prompt)
        if self.error:
            raise RuntimeError("error simulado")
        return "Alternativa TRIZ para validar."

    def conversar(self, mensajes):
        return "Respuesta general."

    def cerrar(self):
        type(self).cerrado = True


def analizar(app):
    with patch.object(agente_triz, "AgenteTRIZ", AgenteSimulado):
        app.button(key="explorar_soluciones").click().run()
    return app


def test_pantalla_nueva_sin_dialogo_antiguo():
    app = iniciar()
    assert not app.exception
    assert app.title[0].value == "Agente TRIZ"
    assert len(app.checkbox) == 4
    assert all(c.value for c in app.checkbox)
    assert len(app.multiselect[0].options) == 40
    assert not any(b.label == "Configurar asistencia con IA" for b in app.button)
    assert any("Selecciona al menos un principio" in i.value for i in app.info)
    assert len(app.selectbox[0].options) == 39


def test_enlaces_solo_por_principio_independientes_de_todas_las_vias():
    app = iniciar()
    app.multiselect(key="principios_triz").set_value(["01_segmentacion"]).run()
    selector = next(s for s in app.selectbox if s.label == "Enlace relacionado")
    assert selector.options == ["Segmentar — https://example.com/video"]
    for checkbox in app.checkbox:
        checkbox.uncheck()
    app.run()
    assert next(s for s in app.selectbox if s.label == "Enlace relacionado").options == selector.options
    app.multiselect(key="principios_triz").set_value(["13_inversion"]).run()
    assert next(s for s in app.selectbox if s.label == "Enlace relacionado").options == [
        "Invertir — https://example.com/invertir"
    ]


def test_prompt_incluye_solo_enlaces_de_principios_y_cierra_agente():
    AgenteSimulado.prompts = []
    AgenteSimulado.cerrado = False
    app = iniciar()
    app.text_area(key="problema_triz").set_value("Reducir esperas con Lean Production")
    app.multiselect(key="principios_triz").set_value(["01_segmentacion"]).run()
    analizar(app)
    assert not app.exception
    prompt = AgenteSimulado.prompts[-1]
    assert "https://example.com/video" in prompt
    assert "Separar etapas" in prompt
    assert "https://example.com/invertir" not in prompt
    assert "Lean Production" in prompt
    assert AgenteSimulado.cerrado
    assert app.session_state["analisis_triz"] == "Alternativa TRIZ para validar."


def test_validacion_y_error_conservan_resultado():
    app = iniciar()
    analizar(app)
    assert any("Describe el problema" in w.value for w in app.warning)
    app.text_area(key="problema_triz").set_value("Reducir esperas").run()
    analizar(app)
    AgenteSimulado.error = True
    try:
        analizar(app)
    finally:
        AgenteSimulado.error = False
    assert any("error simulado" in e.value for e in app.error)
    assert app.session_state["analisis_triz"] == "Alternativa TRIZ para validar."
    for checkbox in app.checkbox:
        checkbox.uncheck()
    app.run()
    analizar(app)
    assert any("Selecciona al menos una vía" in w.value for w in app.warning)


@pytest.mark.parametrize(
    ("extension", "interno"),
    [(".pdf", None), (".docx", "word/document.xml"), (".xlsx", "xl/worksheets/sheet1.xml")],
)
def test_exporta_analisis_sin_consultar_de_nuevo(extension, interno):
    import streamlit as st

    app = iniciar()
    app.session_state["analisis_triz"] = "Alternativa TRIZ para validar."
    app.run()
    with patch.object(st, "download_button", wraps=st.download_button) as descargar:
        app.selectbox(key="formato_exportacion_triz").select(extension).run()
    assert not app.exception
    llamada = next(c for c in descargar.call_args_list
                   if c.kwargs.get("file_name") == f"Analisis_TRIZ{extension}")
    contenido = llamada.kwargs["data"]
    if interno is None:
        assert contenido.startswith(b"%PDF-")
    else:
        with ZipFile(BytesIO(contenido)) as archivo:
            assert b"Alternativa TRIZ para validar." in archivo.read(interno)


def test_agregar_enlace_solo_principios_y_sin_compartir_sesiones():
    app = iniciar()
    app.text_input[0].set_value("Nuevo video")
    app.text_input[1].set_value("https://example.com/nuevo")
    app.multiselect[1].set_value(["01_segmentacion"])
    next(b for b in app.button if b.label == "Guardar enlace").click().run()
    assert not app.exception
    assert app.session_state["banco_triz"][-1]["principios_inventivos"] == ["01_segmentacion"]
    assert len(iniciar().session_state["banco_triz"]) == 3


def test_dialogo_libre_sigue_disponible():
    app = iniciar()
    next(t for t in app.text_input if t.label == "Mensaje al agente").set_value("Hola")
    with patch.object(agente_triz, "AgenteTRIZ", AgenteSimulado):
        next(b for b in app.button if b.label == "Enviar mensaje").click().run()
    assert not app.exception
    assert app.session_state["conversacion_ia"][-1]["content"] == "Respuesta general."


def test_revision_render_visible(monkeypatch):
    monkeypatch.setenv("RENDER_GIT_COMMIT", "abcdef123456")
    app = iniciar()
    assert any("abcdef1" in c.value for c in app.caption)


def test_importacion_invalida_conserva_banco():
    import streamlit as st

    app = iniciar()
    with patch.object(st, "file_uploader", return_value=BytesIO(b"json invalido")):
        next(b for b in app.button if b.label == "Importar banco").click().run()
    assert not app.exception
    assert any("No se pudo importar" in e.value for e in app.error)
    assert len(app.session_state["banco_triz"]) == 3


def test_importar_banco_valido():
    import streamlit as st

    app = iniciar()
    banco = {"entradas": [{
        "titulo": "Importado", "url": "https://example.com/importado",
        "herramientas_triz": ["principios_inventivos"],
        "principios_inventivos": ["01_segmentacion"],
    }]}
    with patch.object(st, "file_uploader", return_value=BytesIO(json.dumps(banco).encode())):
        next(b for b in app.button if b.label == "Importar banco").click().run()
    assert not app.exception
    assert app.session_state["banco_triz"][0]["titulo"] == "Importado"
    assert len(app.session_state["banco_triz"]) == 1


def test_banco_configurado_ausente_no_falla_silenciosamente(monkeypatch, tmp_path):
    monkeypatch.setenv("TRIZ_BANCO_PATH", str(tmp_path / "ausente.json"))
    app = AppTest.from_file(str(APP)).run()
    assert not app.exception
    assert any("No se pudo cargar el banco" in e.value for e in app.error)


def test_matriz_mismo_parametro_no_interrumpe_la_pagina():
    app = iniciar()
    app.selectbox[1].select(1).run()
    assert not app.exception
    assert not app.error
    assert any("no recomienda principios" in i.value for i in app.info)

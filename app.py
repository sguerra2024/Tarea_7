import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env", override=False)
PACKAGE_SOURCE = ROOT / "agente_triz" / "src"
if str(PACKAGE_SOURCE) not in sys.path:
    sys.path.insert(0, str(PACKAGE_SOURCE))

from agente_triz import AgenteTRIZ, construir_prompt_solucion
from agente_triz.exportacion import FORMATOS, exportar_analisis
from agente_triz.inspiracion import agregar_referencia_inspiracion, cargar_banco_inspiracion
from agente_triz.principios import DESCRIPCIONES_PRINCIPIOS, PRINCIPIOS_INVENTIVOS
from agente_triz.vias import VIAS_SOLUCION

MIME_EXPORTACION = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}
NOMBRES_PRINCIPIOS = dict(PRINCIPIOS_INVENTIVOS)


def leer_banco(texto: str) -> list:
    with TemporaryDirectory() as directorio:
        ruta = Path(directorio) / "banco.json"
        ruta.write_text(texto, encoding="utf-8")
        return cargar_banco_inspiracion(ruta)


def serializar_banco(entradas: list) -> str:
    return json.dumps({"version": 1, "entradas": entradas}, ensure_ascii=False, indent=2)


def mostrar_exportacion(analisis: str) -> None:
    extension = st.selectbox(
        "Formato de exportación", list(FORMATOS),
        format_func=FORMATOS.__getitem__, key="formato_exportacion_triz",
    )
    nombre = f"Analisis_TRIZ{extension}"
    try:
        with TemporaryDirectory() as directorio:
            ruta = Path(directorio) / nombre
            exportar_analisis(ruta, analisis)
            contenido = ruta.read_bytes()
    except (ImportError, OSError, ValueError) as exc:
        st.error(f"No se pudo preparar la descarga: {exc}")
        return
    st.download_button(
        f"Descargar análisis en {FORMATOS[extension]}", data=contenido,
        file_name=nombre, mime=MIME_EXPORTACION[extension], on_click="ignore",
    )


st.set_page_config(page_title="Agente TRIZ", layout="centered")
st.title("Agente TRIZ")
st.caption("Enfoque y vías de solución · TRIZ y Lean Production")
revision = os.getenv("RENDER_GIT_COMMIT", "").strip()
st.caption(f"Interfaz web de escritorio · Revisión: {revision[:7] if revision else 'local'}")

if "banco_triz" not in st.session_state:
    ruta_banco = Path(os.getenv(
        "TRIZ_BANCO_PATH", str(PACKAGE_SOURCE / "agente_triz" / "data" / "banco_inspiracion.json")
    ))
    try:
        st.session_state["banco_triz"] = leer_banco(ruta_banco.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        st.error(f"No se pudo cargar el banco de enlaces: {exc}")
        st.stop()

st.subheader("1. Enfoca el problema")
problema = st.text_area(
    "Describe el problema", key="problema_triz",
    placeholder="Efecto, función afectada, cambio esperado y restricciones conocidas.",
    height=100,
)
st.caption("Puedes pedir recomendaciones de Lean Production en la descripción.")

st.subheader("2. Selecciona las vías de solución")
vias = [
    clave for clave, texto in VIAS_SOLUCION.items()
    if st.checkbox(texto, value=True, key=f"via_{clave}")
]
st.caption("Las vías orientan el análisis; no filtran los enlaces almacenados.")
with st.expander("Consultar matriz de contradicciones (opcional)"):
    try:
        matriz = json.loads(
            (PACKAGE_SOURCE / "agente_triz" / "data" / "matriz_contradicciones_triz.json")
            .read_text(encoding="utf-8")
        )
        parametros = {p["id"]: p["nombre"] for p in matriz["parametros"]}
        mejorar = st.selectbox(
            "Parámetro que quiero mejorar", list(parametros),
            format_func=lambda i: f"{i}. {parametros[i]}",
        )
        perjudicado = st.selectbox(
            "Parámetro que empeora", list(parametros), index=1,
            format_func=lambda i: f"{i}. {parametros[i]}",
        )
        fila = next(f for f in matriz["matriz"] if f["parametro_a_mejorar"] == mejorar)
        conflicto = next(
            (c for c in fila["conflictos"] if c["parametro_perjudicado"] == perjudicado),
            None,
        )
        sugeridos = conflicto["principios_recomendados"] if conflicto is not None else []
        st.caption("Orientación para explorar, no una solución garantizada.")
        if sugeridos:
            st.write(", ".join(PRINCIPIOS_INVENTIVOS[n - 1][1] for n in sugeridos))
        else:
            st.info("La matriz no recomienda principios para este par.")
    except (OSError, ValueError, KeyError, TypeError, StopIteration) as exc:
        st.error(f"No se pudo consultar la matriz: {exc}")

st.subheader("3. Principios inventivos activos")
principios = st.multiselect(
    "Selecciona los principios para consultar sus enlaces",
    list(NOMBRES_PRINCIPIOS), format_func=NOMBRES_PRINCIPIOS.__getitem__,
    key="principios_triz",
)
for principio in principios:
    st.write(f"**{NOMBRES_PRINCIPIOS[principio]}:** {DESCRIPCIONES_PRINCIPIOS[principio]}")

st.subheader("4. Enlaces y videos por principio inventivo")
recursos = [
    recurso for recurso in st.session_state["banco_triz"]
    if set(principios).intersection(recurso.get("principios_inventivos", []))
]
if not principios:
    st.info("Selecciona al menos un principio para ver los enlaces relacionados.")
elif not recursos:
    st.info("No hay enlaces asociados a los principios seleccionados.")
else:
    indice = st.selectbox(
        "Enlace relacionado", list(range(len(recursos))),
        format_func=lambda i: f"{recursos[i]['titulo']} — {recursos[i]['url']}",
    )
    recurso = recursos[indice]
    if recurso.get("notas_originales"):
        st.write(recurso["notas_originales"])
    st.link_button("Abrir enlace o video", recurso["url"])
    st.caption("Se abre en otra pestaña por tu elección. La reproducción depende del sitio.")

with st.expander("Agregar enlace y principios inventivos"):
    st.caption("Los enlaces añadidos se conservan en esta sesión. Descarga el banco para guardarlos.")
    with st.form("agregar_enlace"):
        titulo = st.text_input("Título del recurso")
        url = st.text_input("Enlace (URL)")
        notas = st.text_area("Idea o resumen propio (opcional)")
        ids = st.multiselect(
            "Principios del enlace", list(NOMBRES_PRINCIPIOS),
            format_func=NOMBRES_PRINCIPIOS.__getitem__,
        )
        if st.form_submit_button("Guardar enlace"):
            try:
                with TemporaryDirectory() as directorio:
                    ruta = Path(directorio) / "banco.json"
                    ruta.write_text(serializar_banco(st.session_state["banco_triz"]), encoding="utf-8")
                    entrada = agregar_referencia_inspiracion(titulo, url, ids, notas, ruta)
            except (OSError, ValueError) as exc:
                st.error(f"No se pudo guardar el enlace: {exc}")
            else:
                st.session_state["banco_triz"].append(entrada)
                st.rerun()

with st.expander("Importar o descargar banco de enlaces"):
    st.caption(
        "El banco de este computador no se copia automáticamente a Render. "
        "Importa tu banco JSON; quedará disponible solo en esta sesión."
    )
    archivo = st.file_uploader("Banco JSON", type=["json"])
    if st.button("Importar banco"):
        if archivo is None:
            st.warning("Selecciona un archivo JSON.")
        else:
            try:
                entradas = leer_banco(archivo.getvalue().decode("utf-8-sig"))
            except (OSError, ValueError, UnicodeError) as exc:
                st.error(f"No se pudo importar el banco: {exc}")
            else:
                st.session_state["banco_triz"] = entradas
                st.rerun()
    st.download_button(
        "Descargar banco de enlaces",
        serializar_banco(st.session_state["banco_triz"]).encode("utf-8"),
        file_name="banco_inspiracion.json", mime="application/json", on_click="ignore",
    )

st.subheader("5. Análisis e ideas para explorar")
st.caption(
    "Al explorar, la descripción, las vías, los principios y las referencias "
    "filtradas se envían a OpenRouter. El agente no ve ni verifica los videos."
)
if st.button("Explorar soluciones", key="explorar_soluciones", type="primary"):
    agente = None
    try:
        enlaces = "\n".join(
            f"{r['titulo']}: {r['url']}\nIdea: {r.get('notas_originales', '')}"
            for r in recursos
        )
        prompt = construir_prompt_solucion(problema, enlaces, vias, principios)
        with st.spinner("Generando alternativas TRIZ y Lean Production..."):
            agente = AgenteTRIZ()
            respuesta = agente.consultar(prompt)
        if respuesta and respuesta.strip():
            st.session_state["analisis_triz"] = respuesta
        else:
            st.warning("El agente no devolvió un análisis. El último resultado se conserva.")
    except ValueError as exc:
        st.warning(str(exc))
    except RuntimeError as exc:
        st.error(f"No se pudo generar el análisis: {exc}")
    finally:
        if agente is not None:
            agente.cerrar()

if st.session_state.get("analisis_triz"):
    st.markdown(st.session_state["analisis_triz"])
    mostrar_exportacion(st.session_state["analisis_triz"])

with st.expander("Diálogo libre con agente IA (sin TRIZ)"):
    for mensaje in st.session_state.get("conversacion_ia", []):
        with st.chat_message(mensaje["role"]):
            st.markdown(mensaje["content"])
    with st.form("dialogo_libre"):
        mensaje = st.text_input("Mensaje al agente")
        enviar = st.form_submit_button("Enviar mensaje")
    if enviar:
        if not mensaje.strip():
            st.warning("Escribe un mensaje antes de enviar.")
        else:
            agente = None
            try:
                historial = st.session_state.get("conversacion_ia", []) + [
                    {"role": "user", "content": mensaje.strip()}
                ]
                agente = AgenteTRIZ()
                respuesta = agente.conversar(historial)
                if respuesta and respuesta.strip():
                    st.session_state["conversacion_ia"] = historial + [
                        {"role": "assistant", "content": respuesta}
                    ]
                    st.rerun()
                else:
                    st.warning("El agente no devolvió una respuesta.")
            except RuntimeError as exc:
                st.error(f"No se pudo consultar al agente IA: {exc}")
            finally:
                if agente is not None:
                    agente.cerrar()

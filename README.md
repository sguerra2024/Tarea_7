Aplicación web de Agente TRIZ y Lean Production, con una edición de escritorio.

## Agente TRIZ de escritorio (versión de AGROMEJORA_DATA)

La carpeta [`escritorio`](escritorio/) contiene la misma edición Tkinter que
ejecuta el acceso directo de AGROMEJORA_DATA, copiada de la revisión
`6f0e6139eea4d0be04f38b61e4c7735303a4bd3e`. Incluye recomendaciones Lean
Production y exportación del análisis en PDF, Word y Excel.

Desde la raíz de Tarea_7, con Python y Tkinter disponibles:

```powershell
python -m pip install .\escritorio python-dotenv
python .\iniciar_agente_triz_escritorio.py
```

El lanzador usa el código de `escritorio` de este repositorio y carga el `.env`
local de Tarea_7, si existe. Configura `OPENROUTER_API_KEY` (y opcionalmente
`OPENROUTER_MODEL`) en ese archivo o en el entorno. No compartas tu clave.
Este lanzador no inicia Streamlit ni necesita una copia de AGROMEJORA_DATA.

## Agente TRIZ integrado con Tarea_7

El directorio [agente_triz](agente_triz/README.md) contiene el paquete que usa
la aplicación web de Tarea_7, con sus extensiones de conversación y matriz.
Incluye su propio [requirements.txt](agente_triz/requirements.txt).
La matriz clasica de contradicciones TRIZ se encuentra en
`agente_triz/src/agente_triz/data/matriz_contradicciones_triz.json`.
Incluye los 39 parametros en espanol, los 1,482 pares mejorar/perjudicar y
los principios inventivos recomendados para cada par; su fuente y licencia
estan documentadas en el propio JSON.

## Dialogo web de problemas y soluciones

```powershell
python -m pip install -r requirements.txt
streamlit run app.py
```

La página inicial adapta el flujo del acceso directo de escritorio:

1. Describe el problema y sus restricciones; puedes pedir recomendaciones Lean.
2. Selecciona las vías de solución. La matriz de contradicciones se conserva
   como consulta opcional; sus sugerencias no activan principios automáticamente.
3. Selecciona uno o varios de los 40 principios inventivos.
4. Consulta los enlaces asociados exclusivamente a esos principios. Las vías
   no filtran los enlaces. Sin principios seleccionados no se muestran enlaces.
   **Abrir enlace o video** abre el sitio en otra pestaña por elección del usuario;
   no hay reproducción automática ni verificación del contenido del video.
5. Pulsa **Explorar soluciones** y descarga el análisis en PDF, Word o Excel.

La descripción, las vías, los principios y las referencias filtradas se envían
a OpenRouter solo al explorar. Un error conserva el último análisis válido.
El diálogo libre sigue disponible en una sección desplegable, sin contexto TRIZ.
La web no usa Tkinter. El diálogo modal antiguo de configuración se ha eliminado.

El banco de enlaces de Windows no se sincroniza automáticamente con Render.
En **Importar o descargar banco de enlaces** puedes importar el JSON del escritorio
(`%APPDATA%\AgenteTRIZ\banco_inspiracion.json`) y descargar tus cambios.
Los enlaces importados o añadidos se guardan **solo durante la sesión**:
descarga el banco antes de cerrar. Cada sesión tiene su propia copia.
Opcionalmente, configura `TRIZ_BANCO_PATH` con una ruta de servidor a un banco
JSON inicial. Si falta esa variable, se usa el banco incluido en el paquete.
Si el archivo configurado falla, la web muestra el error en lugar de ignorarlo.

## Render

Conecta `sguerra2024/Tarea_7`, rama `main`, y usa:

```text
Build Command: pip install -r requirements.txt
Start Command: streamlit run app.py --server.address 0.0.0.0 --server.port $PORT --server.headless true
```

Configura `OPENROUTER_API_KEY` en el entorno de Render; `OPENROUTER_MODEL`
es opcional. La cabecera muestra los primeros siete caracteres de
`RENDER_GIT_COMMIT` para identificar la revisión activa. El lanzador
`iniciar_agente_triz_escritorio.py` no sirve una interfaz web.

La aplicacion carga el archivo `.env` local de la raiz del repositorio, si
existe, sin reemplazar variables de entorno ya configuradas. Para consultas
al agente se usan `OPENROUTER_API_KEY` y, opcionalmente, `OPENROUTER_MODEL`.
El archivo `.env` esta excluido de Git; no publiques sus valores.

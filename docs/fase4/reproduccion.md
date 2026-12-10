# Reproducción y actualización

El lanzador existente es `iniciar_app.bat` o:

```powershell
.\.venv\Scripts\python.exe -B scripts/iniciar_app.py --sin-navegador
```

Requiere Python 3.13, dependencias fijadas del repositorio, Ollama con
`qwen3.5:4b` y E5/reranker locales según sus manifiestos. El lanzador no descarga
recursos ni construye bases. Para instalación inicial, seguir el README y los
manifiestos de modelos; no se necesitan claves API para el flujo activo.

Los originales, bases, índices, pesos y respuestas privadas no se publican en
GitHub. La ingesta se ejecuta por separado del asistente. Las siguientes son
instrucciones de reproducción, **no acciones ejecutadas durante el cierre rápido**:

```powershell
# Adquisición previa del lote; reutiliza archivos válidos ya existentes.
.\.venv\Scripts\python.exe scripts/curar_fuentes_fase4.py
.\.venv\Scripts\python.exe scripts/adquirir_fuentes.py --descargar --lote historia_explicativa_20261210
# Solo para reproducir la excepción de extracción EC 2009:
.\.venv\Scripts\python.exe -m pip install --target .cache/herramientas_pdf --no-deps PyMuPDF==1.26.7
.\.venv\Scripts\python.exe scripts/extraer_pdf_fase4.py
$ids = (Get-Content config/ampliacion_fase4.json -Raw | ConvertFrom-Json).fuentes
.\.venv\Scripts\python.exe scripts/procesar_corpus.py --fase documentos --ids $ids --validacion-documental
.\.venv\Scripts\python.exe scripts/registrar_permisos_fase4.py
.\.venv\Scripts\python.exe scripts/actualizar_metadatos_documentales.py
# Ejecutar únicamente después de terminar y cerrar el escritor SQLite:
.\.venv\Scripts\python.exe scripts/actualizar_indice.py --lote 16 --hilos 8
```

La reconstrucción inicial del resto del corpus usa las instrucciones ya existentes
del README. `--validacion-documental` comprueba tablas documentales y catálogo;
no sustituye la validación global al reconstruir toda SQLite. No usar
`--reconstruir` para añadir este lote. Reiniciar el backend después de una ingesta
para cargar el índice activo. El pipeline reutiliza cachés y vectores válidos.

Las URL mutables pueden ofrecer otra edición en el futuro. El registro de fase 4
está congelado por SHA: una edición nueva necesita revisión individual y no se
autoriza automáticamente. Por ello, sin originales locales o copia archivada de
la misma edición no se promete reproducción bit a bit del corpus completo.
PyMuPDF es herramienta opcional AGPL de ingesta, aislada del backend; respetar sus
condiciones si se redistribuye. Los textos tienen sus propias licencias,
independientes de la licencia del código.

Las evaluaciones anteriores permanecen en `docs/fase4/*.json`; las respuestas
completas y contextos están en `outputs/fase4/` privado. No reejecutarlas para
consultar resultados. Sus scripts congelan configuraciones y checkpoints: si
cambian, requieren otra revisión; no sobrescriben resultados históricos.
Nunca utilizar las sesenta preguntas finales para ajustar el sistema.

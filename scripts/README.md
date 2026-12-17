# Herramientas por etapa

Ejecutar desde la raíz del proyecto. El servidor no ejecuta adquisiciones ni reconstrucciones.

| Etapa | Herramientas |
|---|---|
| Aplicación | `iniciar_app.py`, `iniciar_sin_red_externa.py` |
| Adquisición institucional | `adquirir_fuentes.py`, `adquirir_fase9.py` |
| Adquisición Wikipedia | `buscar_wikipedia_fase21.py`, `descargar_wikipedia_fase21.py`, `buscar_adicionales_fase21.py`, `descargar_adicionales_fase21.py`, `ampliacion_final_fase21.py`, `descargar_ampliacion_final.py` |
| Procesamiento documental/SQL | `preparar_documentos.py`, `procesar_corpus.py`, `exportar_jsonl_documental.py`, `recuperar_ocr.py`, `ocr_windows.ps1` |
| Recursos e índices E5 | `preparar_modelo_e5.py`, `preparar_tokenizador.py`, `actualizar_indice.py`, `preparar_fase9.py` |
| Embeddings Qwen y Wikipedia | `comparar_embeddings_06b.py`, `preprocesar_wikipedia_fase21.py`, `vectorizar_wikipedia_fase21.py` |
| Validación y entorno | `comprobar_entorno.py`, `validar_base.py`, `validar_indice.py` |
| Evaluación reproducible del desarrollo | `evaluar_rag.py` (CLI histórica, ejecución explícita), `evaluar_recuperacion_local.py` (comparación E5 de desarrollo), `informe_evaluacion.py` (resultados guardados) |
| Recursos estáticos | `descargar_plotly.py` |
| Censo histórico | `verificar_entrega.py`: herramienta anterior a la integración completa de Wikipedia; no sustituye el censo final de `docs/entrega/cifras.json` |

Los nombres con fase conservan la procedencia y sus contratos de rutas. No se trasladan físicamente para evitar romper scripts reproducibles. Los ejecutores experimentales, evaluaciones anteriores e informes se conservan localmente pero se excluyen del repositorio final; no son pasos de instalación ni entradas documentales. Algunas herramientas requieren manifiestos/catálogos privados y pueden descargar o generar recursos: revisar [reproducibilidad](../docs/entrega/reproducibilidad.md) antes de ejecutarlas. No se invocaron durante el cierre.

Los evaluadores históricos necesitan el banco, qrels y resultados privados de `evaluacion/` y `outputs/`; no evalúan por defecto la configuración final ni deben usarse como instalador. No ejecutar `--ejecutar` como comprobación de arranque. Las 60 preguntas reservadas no se leen durante el cierre.

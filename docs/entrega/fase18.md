# Fase 18 — cierre de consolidación y auditoría

Base recuperable: `02ee0b2`. Sin nuevas generaciones con Qwen 3.5 4B y sin acceso a las sesenta preguntas reservadas.

Implementado: resolución de varios indicadores sin perder alias, extremo abierto obtenido de SQLite, ventanas estadísticas transparentes, consulta mixta independiente y conservación de cálculos, selección complementaria por aspectos con permisos intactos, agrupación por indicador de tablas/gráficas y arranque sin prompts vacíos de precarga. No se han modificado fórmulas ni reconstruido los índices activos.

Comprobado: 315 tests Python y 13 del frontend. La consulta SQL de evolución del PIB chino obtiene 48 observaciones entre 1978 y 2025; dos indicadores y dos países obtienen las cuatro series solicitadas. Estas son verificaciones técnicas, no una evaluación de exactitud generativa.

La auditoría encuentra 79.537 entradas E5 presentes, tokens registrados entre 122 y 443, sin exceder 448. En 64 pasajes, el recuento real coincide, las normas son unitarias y no falta el texto canónico. Tres páginas PDF reextraídas coinciden con el original guardado; tres documentos HTML/XML reextraídos coinciden por hash. No acredita exhaustividad de todas las páginas.

Deficiencias concretas: cinco bibliografías/navegaciones probables entre los 64 pasajes; ocho inicios dentro de palabra en 60 fragmentos inspeccionados; ruido de tablas, encabezados y extracción de columnas; los metadatos de países/años no se incorporan todos a la entrada E5. Título y sección sí se utilizan. Las búsquedas literales de Cuba y misiles no encuentran coincidencias en las dos colecciones; no se demuestra soporte económico de ese acontecimiento. Un modelo nuevo no puede crear esa cobertura.

El piloto E5/Qwen3 Embedding utiliza los mismos 64 pasajes de 38 documentos, vectores E5 reutilizados y un índice separado. Los soportes se anotan antes de consultar el ranking de Qwen; son parciales, no un gold exhaustivo. Se conservan las mediciones de carga y las recargas detectadas. El piloto está terminado: [comparación completa, fuentes y decisión](embeddings.md). Mejora el recall de soportes mínimos en la muestra, pero el coste de completar la indexación en CPU es de varios días. La cola autorizada completa queda preparada, sin iniciarla ni cambiar el modelo activo de embeddings.

Se mantienen el motor generativo Qwen 3.5 4B y los dos FAISS de E5. Las correcciones de contexto/prompt no se presentan como una mejora generativa demostrada; el usuario las comprobará personalmente. No se reactivan los esquemas ampliados/rerankers descartados ni se añaden validadores semánticos.


El [contraste de originales](contraste_originales.json) comprueba 21 celdas/fechas de CSV, XLSX y las cuatro hojas del XLS, y los recuentos de páginas de tres PDF. Las verificaciones de HTML/XML se reutilizan. Se distingue archivo conservado de contenido convertido en SQL/JSONL y contenido efectivamente recuperable. No se certifica ausencia de toda pérdida en tablas o columnas.

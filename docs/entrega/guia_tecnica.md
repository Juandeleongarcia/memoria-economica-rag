# Guía técnica de la entrega

## Construcción y procedencia

La adquisición es independiente del asistente. Los catálogos de `config/` y `data/manifests/fuentes.json` registran URLs, versiones, fechas, archivos y hashes. Los recursos se conservan en `data/raw/`. Los procesadores de `rag/ingesta` y `rag/almacenamiento` distinguen datos tabulares de texto narrativo, mantienen incidencias y excluyen cuarentena.

PDF/HTML se extraen, limpian y dividen en fragmentos con título, sección y páginas o localizadores. CSV/Excel alimentan observaciones con valor decimal, estado, serie, unidad, territorio, frecuencia, metodología y procedencia. No toda tabla documental se convierte en dato calculable. Las comprobaciones de extracción fueron muestrales: no certifican que se haya conservado toda celda o párrafo de cada original.

E5 representa 81.397 fragmentos principales/complementarios. Qwen 0.6B representa 4.355 de esos mismos IDs y 8.919 fragmentos adicionales de Wikipedia. Sus dimensiones son distintas, pero el RRF opera sobre rankings de IDs. Los hashes conectan documentos, representaciones e índices; no se concatenan sus vectores. La lista bibliográfica de Wikipedia conserva las revisiones y atribuciones en `fuentes_wikipedia.json`.

## Ejecución

`scripts/iniciar_app.py` inicia FastAPI. `ServicioRAG` mantiene un hilo propietario para SQLite y los recursos del motor. El frontend propio utiliza recursos estáticos locales y Plotly.js; ninguna consulta necesita un CDN.

El intérprete local clasifica la pregunta y resuelve indicadores, países y fechas. La ruta numérica selecciona observaciones SQLite, verifica compatibilidad y ejecuta `Decimal`, sin LLM. La prosa se construye por formato determinista; tablas y referencias conservan los valores originales. PIB sin calificador: nivel nominal en consultas puntuales y real en evolución, siempre declarado. Las definiciones, monedas o composiciones ambiguas pueden exigir aclaración.

La ruta documental combina FAISS E5, FAISS Qwen histórico/Wikipedia y FTS5. Cada consulta compatible comparte un vector Qwen entre sus dos índices. El RRF equilibra corpus; la selección conserva pertinencia, geografía, cobertura y ventanas literales. En comparaciones hay búsquedas por parte y reparto de extractos: mencionar un año ajeno no equivale a explicar su acontecimiento. Se mantienen cuatro extractos y cuotas por obra.

Qwen3.5 4B recibe solo pregunta y evidencias autorizadas. Puede sintetizar hasta seis ideas, con referencia individual y sin mínimo de longitud. Los validadores controlan citas, cifras, referencias, atribuciones, negaciones y cobertura. Una salida truncada no se publica como correcta. Estos controles no sustituyen una revisión semántica humana.

## Permisos, almacenamiento y navegador

Los permisos principales y complementarios se contrastan con cada versión. Wikipedia se adapta al mismo contrato tras verificar corpus, revisiones y licencias; su registro es local y no concede envío a Groq. Fuente, documento y SHA deben coincidir: no se autoriza por prefijo ni por lo que declare un payload.

La generación, publicación y reapertura de conversaciones utilizan la misma política vigente en el hilo del motor. Se verifica texto canónico e identidad; los IDs int64 se serializan sin pérdida para JavaScript. Si un permiso realmente se revoca, se retira la síntesis dependiente. La corrección no consiste en desactivar el bloqueo.

El historial privado es una SQLite independiente del corpus. No se usa la prosa anterior como evidencia. Conversaciones, cuotas, originales, índices y modelos permanecen fuera de Git. Los adaptadores Groq/otros experimentos conservados por compatibilidad no son el motor activo ni una sustitución automática.

## Archivos de producción y desarrollo

`src/`, `frontend/`, `config/` y el lanzador forman la aplicación. `scripts/README.md` clasifica las herramientas de preparación. El historial de fases, bancos, anotaciones y resultados se conserva localmente, excluido del árbol publicado; nunca se introduce como contenido documental. Los cuatro archivos eliminados antes del cierre se mantienen fuera del commit de entrega. El respaldo previo está en `outputs/entrega/respaldo_final.zip` y Git conserva las versiones anteriores.

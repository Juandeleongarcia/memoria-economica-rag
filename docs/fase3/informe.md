# Fase3: preprocesamiento, embeddings y recuperación

Cierre experimental10/12/2026. Base7dd33ee, conservada en Git. No se modifican las cuatro eliminaciones ajenas, los materiales docentes, el modelo generativo, las observaciones o los78.508vectores principales. No se ejecutan finales, Groq ni adquisiciones.

## Diagnóstico real y mejoras
El pipeline utiliza pypdf7.1.1, no PyMuPDF. Ya conserva caché por páginas, limpieza de bordes repetidos, revisión OCR y referencias. El chunker usa360tokens de cuerpo,48de solapamiento y64de contexto editorial, máximo448. Puede cortar comienzos de frase o atravesar secciones:48.354fragmentos empiezan en minúscula y12.724no terminan con puntuación. Son señales, no errores confirmados. Hay3.164fragmentos con guiones al fin de línea,18grupos de duplicados exactos y7documentos con OCR. No se eliminan por heurística: solapamientos, tablas y encabezados pueden ser legítimos. Cero fragmentos superan448tokens.

Se implementó una proyecciónJSONL v2 bajo demanda: texto canónico/normalizado para búsqueda, título/sección, autor e institución, páginas/offsets, idioma, tipo, URL/SHA, permisos, metadatos editoriales y calidad. Las fechas de publicación, año editorial de copyright y periodos tratados mantienen procedencia y no se equiparan. Los campos desconocidos sonnull. El normalizador nuevo conserva guiones duros ambiguos y une solo guiones blandos; no deshace automáticamente los cambios heredados. No duplica metadatos en todas las filasSQLite: usa el documentoJSON existente y las claves de cada fragmento.

Ejemplo real:outputs/fase3/jsonl/state_marshall_plan.jsonl, dos fragmentos de una obraCC0. Es una exportación privada, no un permiso general de redistribución. El código recibe sus datos deSQLite y los mismos identificadores referenciados porFAISS.

## Fragmentación y embeddings
Muestra fijada:Q0001,Q0016,Q0035,Q0049,Q0067,Q0061; páginas positivas más páginas adyacentes y distractores de las demás obras.

| Estrategia | Fragmentos | Recall documental@8 | Anclas@8 | Tokens medios del top3 |
|---|---:|---:|---:|---:|
| Actual |41|4/6|4/6|1080,2|
| Párrafos160con título |82|4/6|3/6|533,7|
| Párrafos160sin título |82|4/6|4/6|534,2|

El índice experimental es efímero. Los41vectores anteriores se leen deFAISS; solo164entradas candidatas nuevas, más6consultas, se codifican fuera del índice principal. Hay checkpointsNPZ conSHA y JSON privados. La reducción de tamaño no demuestra mejor evidencia; se mantiene la fragmentación principal y no se reconstruye el corpus. No se llama al LLM por fragmento.

E5Small mantiene prefijosquery:/passage:,384dimensiones,float32,L2y similitud coseno por producto interno. El tokenizador no trunca y verifica448/512. Se comparó enriquecer el texto con título frente a omitirlo: no hay ganador global demostrado. No se descargan alternativas mayores; introducir otra familia consumiría RAM adicional junto aQwen y exigiría ensayo independiente. No se afirma queE5 sea universalmente el mejor; en esta fase se conserva su contrato probado y sus vectores.

## Recuperación
Muestra sistemática13de38referencias de desarrollo, misma documentación y permisos.

| Reranker | Documentos positivos@8 | MRR@8 | Pasajes con ancla |
|---|---:|---:|---:|
|64candidatos |9/13|0,3411|3/13|
|32candidatos |9/13|0,3327|2/13|
|16candidatos |8/13|0,2892|1/13|
|Sin reranker |7/13|0,3590|1/13|

La versión anterior sobre los mismos13casos también recupera9documentos y3anclas: no se demuestra mejora deRecall ni se afirma alcanzar80%. Se conserva64: reducirlo pierde pasajes. En un ensayo separado sin caché del clasificador,64/32/16pares requirieron5,985/2,978/1,480segundos; es un solo caso y no mide calidad general. Las otras latencias tienen caché y no se confunden con preguntas desconocidas. La selección devecinos/metadatos reserva una fracción del presupuesto para que16candidatos no se conviertan solo envecinos.

Mejoras desplegadas sin cambiar ranking: mapa fragmento→documento reutilizado e invalidado al recargar el corpus; cachéLRU de64embeddings de consulta con copias inmutables; normalización lexicalLRU acotada. Se separan costes de filtros, embedding,FAISS,FTS5,fusión y reranking. No se omiten comprobaciones de vigencia ni exclusiones de permisos.

## Contexto y Qwen
Cuatro generaciones reales locales, dos preguntas de desarrollo y dos presupuestos de caracteres. Qwen3.5:4B,think=false,4096tokens,keep_alive=-1.

| Caso | Presupuesto | Tokens entrada/salida | Prompt(s) | Decodificación(s) | Generación total(s) | RAG total(s) |
|---|---:|---:|---:|---:|---:|---:|
|Primera Guerra Mundial|1200|456/96|6.220|12.881|19.169|31.429|
|Primera Guerra Mundial|2000|661/95|9.326|12.490|21.841|22.723|
|Bretton Woods|1200|486/100|7.074|12.647|19.769|23.070|
|Bretton Woods|2000|641/98|8.257|12.090|20.366|21.468|

El primer ensayo tiene12,2s de recuperación y preparación de consultas/metadatos; los siguientes0,826–3,254s, con caché. No atribuir las diferencias totales solo al presupuesto. El tiempo previo de fase2era26,7–27,7s de generación en otras preguntas: comparación orientativa, no pareada. La validación determinista actual tarda alrededor de1ms. MemoriaPython observada2,64–2,75GBRSS. No es memoria total del portátil ni un pico universal.

1200caracteres reduce entrada y prompt; enBrettonWoods ambas versiones producen dos afirmaciones equivalentes respaldadas por los extractos. EnPrimeraGuerra las dos respuestas siguen siendo parciales, con una formulación causal rechazada;1200recupera un aspecto de financiación monetaria y2000solo una consideración sobre reparto de cargas. Revisión asistida no ciega: no es evaluación humana independiente, exactitud90% ni prueba de generalización. La literalidad de las citas no demuestra completitud.

Se adopta1200para preguntas sencillas y2000para comparaciones/múltiples aspectos explícitos. Son caracteres, no tokensQwen exactos. La selección mantiene oraciones completas, diversidad y términos bilingües; no corta texto para entrar en el presupuesto. No se reconstruyen citas inventadas: se enlazan pasajes canónicos. El objetivo10–20s completos aún no está acreditado; ambos casos sobrepasan20s y la primera consulta es más lenta.

## Metodología y continuación
ProcesoA:PDF/HTML/TXT→extracción/cachéJSONL de páginas→limpieza y metadatosJSON→fragmentación con contexto→E5→FAISS/FTS5;CSV/Excel/JSON tabulares se normalizan enSQLite con unidades, métodos y procedencia, sin tratar tablasPDF como series verificadas.
ProcesoB:pregunta→embeddingquery→recuperación híbrida→selección/diversidad/presupuesto→Qwen local→validación/citas. La vía numérica usaSQLite/Decimal y puede evitar elLLM. La proyecciónJSONL permite auditar cada etapa sin duplicar todo el corpus.

Scripts:experimento_recuperacion_fase3.py,experimento_fragmentacion_fase3.py,experimento_contexto_fase3.py,exportar_jsonl_documental.py. Outputs privados conservan checkpoints y hashes; un cambio de configuración bloquea mezclar resultados. Para reproducir ensayos congelados se utiliza el commit69e87d3. No sobrescribir los directorios al diseñar nuevos experimentos.

Próxima ampliación:verfuentes_propuestas.md. Priorizar mecanismos, España posteriora1959, financiación bélica, países no occidentales y contraste de interpretaciones. No añadir masivamente documentos por número. Los permisos actuales permanecen activos; no redistribuir corpus, modelos, conversaciones ni claves. La interfaz mantiene su estética.

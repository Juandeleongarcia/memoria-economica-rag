# Auditoría de preprocesamiento y comparación E5/Qwen3 Embedding

16 de diciembre de 2026. **Cero generaciones de respuestas.** Modelo generativo conservado: Qwen 3.5 4B. El experimento utiliza exclusivamente `/api/embed` local para Qwen3 Embedding 4B y E5 local para verificación/consultas. No se utilizan las sesenta preguntas finales ni conocimiento externo para responder.

## Diagnóstico antes de cambiar embeddings

La cadena vigente es original → extracción/caché → páginas/bloques canónicos → fragmentos con metadatos/entrada E5 → embeddings cacheados → FAISS. JSONL es una proyección o un almacén complementario, no una transformación generativa de conocimiento.

- Los 79.537 fragmentos principales tienen entrada E5. Tokens registrados: 122–443, ninguno supera el contrato de 448. En los 64 pasajes de muestra, el recuento real coincide y el texto canónico está en la representación.
- Prefijos `query:`/`passage:`, mean pooling y normalización L2 son correctos; la revisión y configuración coinciden con el manifiesto activo. Los 64 vectores reutilizados tienen norma próxima a uno. Dos vectores recalculados desde sus entradas originales coinciden con los almacenados: máximo error absoluto 0 y 4,47e-8. No se detecta una desalineación de IDs en esa comprobación. Véase [correspondencia](correspondencia_e5.json).
- **Los metadatos sí se usan parcialmente:** título y sección, hasta 64 tokens de cabecera, entran en E5; países y años almacenados aparte no se concatenan automáticamente. La fecha editorial no se usa como fecha del acontecimiento. El complemento añade título y sección a párrafos originales.
- Existe solapamiento configurado de 48 tokens; no se encontraron pares sin solapamiento en los 60 fragmentos consecutivos revisados. Sin embargo, ocho empiezan dentro de una palabra por la frontera de subpalabras. Cinco de los 64 pasajes parecen bibliografía/navegación. Hay mezcla de prosa, tablas y encabezados. Son defectos concretos; no se borran chunks ni se reescriben fuentes por una heurística.
- Los 79.537 fragmentos corresponden a 79.515 textos distintos. Las repeticiones restantes no son automáticamente errores: pueden conservar secciones/procedencias diferentes. No se deduplican indiscriminadamente.

El censo de páginas distingue 31.006 útiles, 580 vacías, 341 con ruido, una excluida explícitamente y una con error. El error corresponde a la página 77 de World Development Report 2020 (`LimitReachedError` de pypdf): su texto no está disponible. La página 592 del estudio CEPAL 1990 está excluida por revisión. Hay siete documentos con indicador OCR; ese indicador no equivale por sí solo a siete obras completamente ilegibles. **No se descarta pérdida puntual de información anterior a los embeddings.** No se reextrae todo el corpus ni se ocultan estas incidencias.

No se repiten los experimentos de párrafos/contextualización de fases 5B y 12: no mostraron ventaja consistente y algunos encabezados heurísticos eran erróneos. Este piloto mantiene exactamente los mismos textos e IDs para aislar el **modelo de embeddings**, no atribuye su mejora a un nuevo preprocesamiento. No se ha aplicado una refragmentación masiva sin medir su beneficio.

## Contraste con originales

[Auditoría documental](auditoria_preprocesamiento.json) y [contraste de formatos](contraste_originales.json):

- Tres páginas PDF reextraídas con pypdf coinciden, normalizando espacios, con el texto original guardado. Sus documentos tienen 34/93/156 páginas tanto en original como en SQLite. El modo layout se conservó como diagnóstico privado, no se sustituyeron extracciones.
- Tres originales HTML/XML reextraídos producen los mismos hashes canónicos. El parser excluye deliberadamente navegación, imágenes, tablas, ejercicios y citas ajenas por estructura/permisos; la igualdad no acredita recuperar toda la información visual o tabular.
- 21 celdas y sus fechas coinciden: tres CSV, seis XLSX (Full data y Regional data de Maddison) y doce XLS, cubriendo sus cuatro hojas anuales. Los hashes de los tres archivos coinciden con el registro. El XLSX conserva el lexema decimal XML; el XLS conserva la representación reversible del binario.
- El libro Maddison conserva también Notes, Sources, GDPpc, Population y Maddison original sources. El adaptador selecciona las hojas canónicas de datos y referencia metodología; no convierte indiscriminadamente todas las hojas en series. **No se garantiza que toda prosa de notas de Excel sea buscable en FAISS.** No se ha perdido el archivo original.
- Las tablas PDF no se consideran observaciones cuantitativas validadas. No se puede afirmar que todas sus celdas se extraigan sin error. Los cálculos utilizan los adaptadores tabulares y SQLite, no cifras inventadas desde una tabla PDF.

Es una auditoría de código, invariantes globales y muestras, no lectura manual de 31.929 páginas ni contraste de 10,7 millones de valores celda a celda. La extracción puede seguir perdiendo orden de columnas, contexto gráfico o palabras partidas.

## Diseño del piloto

64 pasajes de 38 documentos/versiones autorizados. Semillas de E5 y FTS, más distractores seleccionados por hash. Selección no aleatoria, enriquecida con candidatos conocidos y favorable a E5. Se reutilizan sus vectores; no se recalculan los índices existentes.

Mismos pasajes para ambos modelos. Qwen recibe el contenido de la entrada E5 sin `passage:`; las consultas reciben una instrucción general en inglés y `Query:`. No se añaden respuestas, fechas inferidas ni resúmenes. Según la [ficha oficial](https://huggingface.co/Qwen/Qwen3-Embedding-4B), el modelo admite instrucciones de tarea y hasta 2560 dimensiones. La [API de Ollama](https://docs.ollama.com/api/embed) permite `truncate=false`; aquí se exige para rechazar entradas excesivas. El modelo instalado es Q4_K_M, digest fijado en `config/modelo_qwen_embedding.json`, CPU y contexto observado de 4096.

Se anotaron soportes mínimos verificables antes de consultar los rankings Qwen. Algunos son parciales: no equivalen a responder toda la pregunta. Cuba no tiene soporte demostrado y no se cuenta como fallo de recall. El archivo de etiquetas queda fuera del corpus y de los prompts.

| Diagnóstico | Mejor soporte E5, muestra | Mejor soporte Qwen, muestra | Alcance del soporte |
|---|---:|---:|---|
| Reformas de China | 14 | 2 | Mercantilización y reformas; no todos los instrumentos/fechas |
| Deuda japonesa | 1 | 3 | Explicación fiscal histórica parcial, no toda la situación actual |
| Crisis de los misiles | Sin soporte anotado | Sin soporte anotado | No confundir Cuba 1898 con el acontecimiento preguntado |
| Crisis 1929/2008 | 8 | 1 | Comparación de comercio/deflación; informe de 2009 con previsiones de su época |
| Gran Depresión y políticas | 21 | 1 | Mínimos sobre causas; no certifican cubrir todas las políticas |
| Bretton Woods | 1 | 1 | Reglas/instituciones y transición posterior; pregunta temporalmente ambigua |

| Métrica sobre los cinco casos con soportes | E5 Small | Qwen3 Embedding 4B |
|---|---:|---:|
| Recall macro de soportes mínimos @5 | 33,33 % | 100 % |
| Recall macro de soportes mínimos @10 | 46,67 % | 100 % |
| MRR | 0,449 | 0,767 |
| Mediana de embedding de consulta | 0,047 s | 0,650 s |

**El 100 % no es exactitud de respuestas, completitud, cobertura del corpus entero ni significación estadística.** Hay once pasajes mínimos anotados en cinco preguntas, de los que algunos cubren solo una parte. Es una mejora prometedora en esta muestra pequeña, no una garantía de generalización ni una comparación del RAG híbrido completo.

En el corpus autorizado completo, el primer soporte E5 para China ocupa el puesto 434 en español frente al 8 con la pregunta inglesa; para Gran Depresión, 2945 frente a 9; para la comparación de crisis, 90 frente a 1. Japón muestra el efecto inverso, con mejor evidencia española. Esto prueba que existe información procesada/vectorizada y una limitación de alineación lingüística/relevancia; no todo el bloqueo procede de la extracción. No hay un ranking global Qwen: su índice es de muestra, por lo que esas posiciones globales E5 no se comparan directamente con las posiciones Qwen de la tabla.

Los fragmentos completos y ejemplos reales antes/después están en `outputs/fase18/embeddings/fragmentos_antes_despues.md` y `muestra.json`, privados por condiciones de las fuentes. Son resultados de recuperación, no respuestas generadas ni texto corregido por Codex. Los extractos originales no se publican en GitHub. [Métricas y trazabilidad publicables](comparacion_embeddings.json).

## Coste y decisión

64 vectores Qwen de 2560 dimensiones en FAISS independiente: `indexes/qwen3_embedding4b/experimental_fase18/muestra.faiss`. E5, el índice principal y el complementario permanecen activos e intactos. Qwen3 Embedding es no generativo y no sustituye a Qwen 3.5 4B.

Se detectaron recargas reiteradas por opciones de runner distintas. Con parámetros nativos y `keep_alive=-1` se mantuvo el modelo residente. Se conservaron todos los checkpoints y se reutilizaron los vectores guardados al corregir la configuración. Las mediciones iniciales, con cargas de decenas de segundos, no se ocultan.

El modelo de embeddings ocupa aproximadamente 3,22 GiB según Ollama, sin VRAM. La RAM disponible del sistema bajó hasta unos 1,09 GiB durante el piloto, con otras aplicaciones abiertas. Para medir sin competencia se descargó de RAM el generador; sus archivos/configuración se conservaron. **No se ha medido la latencia de generar respuestas usando ambos modelos residentes.** E5 ocupó aproximadamente 1,21 GiB de RSS Python al verificar dos entradas; no es una comparación aislada de procesos idénticos.

El piloto acumuló 855,8 s en lotes guardados, incluidas recargas. Una extrapolación lineal de los lotes calientes es 124,7 h; de los ocho últimos lotes, 85,3 h para 57.925 fragmentos. La longitud de textos, concurrencia y paginación varían: no son tiempos de una carga completa medida. El FAISS completo requeriría aproximadamente 593 MB solo para los vectores, además de índices/caché.

**Se prepara, pero no se inicia, la vectorización completa:** cola privada `corpus_autorizado.jsonl`, 57.925 trabajos de 184 versiones, cero observaciones económicas. El ejecutor es incremental, valida caché por digest/protocolo/contenido, guarda cada lote y construye otro FAISS por bloques. `--max-lotes` permite trabajo acotado. No se activa un índice parcial de 64 pasajes como si representara todo el corpus.

Con la entrega inminente no resulta prudente iniciar una carga de varios días ni sustituir el índice vigente. El resultado sí justifica conservar la alternativa y su preparación. Una futura activación requiere completar la cola, verificar permisos/IDs y comparar recuperación global, además de comprobar manualmente respuestas y coexistencia de memoria. No se promete una mejora generativa hasta esa comprobación.

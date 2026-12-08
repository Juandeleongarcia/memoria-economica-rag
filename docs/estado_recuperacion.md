# Recuperación semántica e híbrida: continuidad

Inicio: 07/12/2026, desde `febc223`. SQLite y su corpus se conservan; no se repite
la extracción ni se descargan nuevas fuentes económicas.

## Alcance y contratos

- E5 local fijado a la misma revisión que el tokenizador existente; descarga
  explícita de safetensors y configuración oficial, sin código remoto ni API de
  embeddings. El único LLM generativo sigue siendo `openai/gpt-oss-120b`.
- Entradas documentales exactas de SQLite con `passage: `; preguntas con `query: `.
  Se cuentan tokens sin truncación. Vectores float32, dimensión 384, normalización L2.
- Caché persistente por hash de entrada/modelo; cada lote confirmado es reanudable.
- Índice exacto IDMap2/FlatIP, IDs int64 de fragmentos, snapshot y activación atómica.
  Archivos inmutables de cada generación; cursor de consumidor actualizado solo
  después de publicar correctamente. Nunca activar una generación incompleta.
- Recuperación local semántica, léxica y RRF, referencias completas y diversidad;
  filtros conservadores con tratamiento explícito de metadatos desconocidos.
- Resultados de recuperación son candidatos de evidencia, no certificación
  automática de suficiencia ni instrucciones para el LLM. Cálculos numéricos aparte.

## Plan inicial (histórico; véase el cierre al final)

1. Verificar/descargar modelo oficial y medir lotes/CPU con muestra real.
2. Implementar caché y generación reanudable; procesar los 78.411 fragmentos.
3. Construir, persistir y validar FAISS y sincronización con SQLite/cola.
4. Implementar búsquedas, filtros, alias y fusión con diversidad documental.
5. Pruebas incrementales/de interrupción, comprobación cualitativa y latencias reales.
6. Documentación, auditoría de publicación y sincronización final con GitHub.

Los pesos, textos íntegros, cachés, embeddings e índices permanecen fuera de Git.
Se registrarán mediciones reales y checkpoints debajo a medida que terminen.

## Primer checkpoint

`f56fb2b`, sincronizado con GitHub: modelo oficial completo y hash verificado,
inferencia CPU y benchmark ejecutados, caché y publicación FAISS implementadas.
La muestra de 96 fragmentos reales seleccionó 8 hilos y lote 8 (10,8404/s).
Las configuraciones probadas difieren como máximo 5,96e-8 en componentes float32.

Se interrumpió controladamente la carga real tras 16 embeddings y se reanudó:
el proceso completo detectó exactamente 78.395 pendientes. No se publicó un
índice incompleto. La generación sigue en curso; progreso durable en
`indexes/e5/<config_sha>/progreso.json` y lotes confirmados en `embeddings.sqlite3`.

Se corrigió la incompatibilidad de la IO nativa FAISS con la ñ de la ruta de
Windows mediante callbacks de archivos Python. Pasan 62 pruebas locales, incluidas
cinco de actualización/publicación y cuatro de recuperación. La prueba real E5
con sockets bloqueados no intentó conexiones; rechaza prefijos y longitudes
inválidos sin truncar. El benchmark y esas pruebas no certifican relevancia.

FTS5 ampliado se ha ejecutado con consultas reales y referencias. FAISS/RRF sobre
el corpus completo y la revisión cualitativa todavía esperan a la generación.
No hay nueva API HTTP ni interfaz ni llamadas a Groq. Las equivalencias de series
siguen siendo una tarea posterior: 9.275 identidades frente a 12 conceptos.

## Segundo checkpoint

`d8948fe` sincronizado: FAISS/FTS5/RRF, interfaz estructurada, referencias, filtros
conservadores y scripts de validación técnica/cualitativa implementados.

El ensayo `incremental_real.json` ha terminado correctamente: cinco fragmentos
originales con sus archivos, documentos, páginas y citas se copiaron a una base
temporal privada. E5 real generó únicamente cinco entradas en total entre
interrupción, reanudación, altas y sustituciones. La restauración, repetición y
reconstrucción generaron cero; la repetición conservó hash y mtime del índice.
No se modificó el corpus principal y no se utilizaron vectores simulados en este
ensayo. Los encoders técnicos de las pruebas unitarias siguen claramente separados.

Se amplía el control para reparar explícitamente un índice corrupto desde la caché
y regenerar solo una entrada de caché inválida. Una repetición sin cambios evita
incluso escribir el cursor si ya coincide. Los resultados globales de recuperación
permanecen pendientes hasta que termine el proceso completo activo.

## Reanudación del 08/12/2026

El proceso anterior terminó por su cuenta el 07/12: no había generadores activos
y no se reinició la inferencia. Caché: 78.411 entradas únicas, cada vector float32
de 384 dimensiones/1.536 bytes. FAISS activo completo: 78.411 IDs, índice
`5388652528538190073`, SHA256
`b75009a26b5fbbea50eecbffd9e15f600f9611244a8991327e5a6a5f5c8bb67e`.

Validación exhaustiva superada: todas las correspondencias/vectores contrastados,
sin huérfanos, duplicados ni inválidos; 16 comparaciones de búsqueda exacta con
NumPy correctas. Informe en `validacion_indice.json`. Las dos ejecuciones de
producción registran 14.635,510 segundos de pared y 5,358 entradas/s; no confundir
con el benchmark inicial ni interpretar el tiempo de pared como CPU-time.

La actualización real con encoder bloqueado no genera entradas y conserva hash,
mtime y tamaño de índice/puntero/caché (`idempotencia_indice.json`). La reconstrucción
completa de FAISS, también bloqueando el encoder, reutilizó todo y produjo los
mismos bytes en 20,981 segundos (`reconstruccion_indice.json`). SQLite no se reconstruyó.

La primera comparación real de 14 consultas por tres métodos se ejecutó. La
lectura de fragmentos detectó bibliografías altas y pasajes de otro país para China.
Se incorpora una prioridad contextual determinista solo en la modalidad híbrida:
relega bibliografía/navegación probables y favorece menciones de anclas de la consulta;
se conservan los rangos/puntuaciones originales. No certifica suficiencia ni fechas.
La comparación se está repitiendo y la revisión cualitativa final está pendiente.

Se corrigió también un falso descarte temporal real: alcance editorial 1940–1958
en un documento que contextualiza el Plan de 1959. Los ámbitos no exhaustivos
permanecen disponibles con avisos; fuente e idioma sí se filtran directamente.
Pasan las seis comprobaciones de filtros/referencias reales. No se alteró el corpus
ni se recalculó ningún embedding por estos cambios en recuperación.

## Cierre de la fase — 08/12/2026

La generación y el índice completo están terminados. Se conservó todo el trabajo
previo: al retomar no hubo que generar embeddings pendientes. No quedan descargas,
cargas ni extracciones pendientes en esta fase. No se descargaron nuevas fuentes,
no se reconstruyó SQLite y no se llamó a Groq.

| Medida real | Resultado |
|---|---:|
| Entradas únicas/embeddings válidos | 78.411 |
| Vectores FAISS / dimensión | 78.411 / 384 |
| Excluidos en esta fase / huérfanos / inválidos | 0 / 0 / 0 |
| Tiempo de pared de producción con entradas nuevas | 14.635,510 s (4 h 3 min 56 s) |
| Velocidad sostenida de producción | 5,358 entradas/s |
| Pico del generador | 1.390.723.072 bytes, 1,295 GiB |
| Índice activo | 121.066.674 bytes |
| Caché SQLite de embeddings | 167.510.016 bytes |
| Snapshot documental | 167.890.944 bytes |
| Pesos safetensors | 470.641.600 bytes |
| Carga/deserialización FAISS medida | 93,894 ms; hash de archivos aparte 135,976 ms |

Los tiempos son los medidos por los procesos, no estimaciones ni CPU-time. El
benchmark inicial de 10,84 fragmentos/s no predijo el rendimiento sostenido de
producción; no se registraron condiciones suficientes para atribuir la diferencia
a una causa concreta. El lote fue 8 y se usaron 8 hilos, sin GPU ni nuevas dependencias.

El índice es `IndexIDMap2(IndexFlatIP)`, con vectores float32 normalizados, revisión
de modelo `614241f622f53c4eeff9890bdc4f31cfecc418b3` y protocolo fijado por hash.
Todos los vectores coinciden exactamente con su caché; el snapshot de entradas
coincide con SQLite. Los límites de token se comprobaron durante cada inferencia.
Las 16 comparaciones de búsqueda exacta con NumPy pasan; no hay IDs duplicados,
fragmentos activos sin indexar ni referencias vectoriales sin fragmento.

La última comparación consta de 14 consultas por tres métodos. Medianas calientes:
93,101 ms semántica, 87,136 ms léxica y 296,348 ms híbrida, incluidos recuperación
de referencias y controles respectivos. El embedding de consulta mediano ronda
28 ms y la búsqueda FAISS unos 10–11 ms. Primera consulta medida en esa pasada:
34,633 s; cargar una sola vez y reutilizar `Recuperador.preparar()` en la aplicación
futura. Las pasadas de desarrollo variaron; no son intervalos estadísticos.

Se leyeron los casos y muestras comparativas, con hallazgos y límites detallados
en `revision_recuperacion.md`. Se contrastaron automáticamente 187 resultados,
138 fragmentos distintos y 67 archivos originales por texto/hash/página/offsets,
sin fallos. Las bibliografías y los pasajes de otro país detectados se relegan con
razones explícitas; no se cambiaron vectores ni se usó un reranker LLM.

La idempotencia completa con encoder bloqueado conserva archivos y no genera
embeddings. La reconstrucción real reutiliza toda la caché y produce el mismo
SHA de índice en 20,981 s. Altas, sustituciones, bajas, restauraciones e
interrupciones están verificadas en pruebas aisladas y con cinco fragmentos reales.
Los comandos reproducibles están en `recuperacion.md` y README.

Limitaciones: ranking no equivale a suficiencia; se observan contextos de otros
periodos, concentración institucional y candidatos irrelevantes ante Atlántida
2099, aunque el coseno sea alto. El futuro RAG debe aclarar, validar y abstenerse.
Los filtros editoriales no exhaustivos son conservadores, no certificados de
contenido por frase. Faltan ampliar alias/conceptos (12 normalizados frente a 9.275
identidades) y curar el catálogo bibliográfico completo. Tres portadas se revisaron
por hash; los autores PDF técnicos no se dan como créditos confirmados.

La orquestación conversacional, interfaz HTML y evaluación final de respuestas
permanecen fuera de esta fase. El único LLM sigue siendo `openai/gpt-oss-120b`.
Pesos, textos completos, SQLite, embeddings, índices y cachés continúan fuera de Git.

El cierre pasa 66 pruebas de regresión, sin errores, fallos ni omisiones, y
`pip check` no detecta incompatibilidades. La última validación exhaustiva dura
40,933 s; la repetición sin cambios con inferencia bloqueada dura 4,459 s de
actualización (5,065 s incluyendo hashes de control), sin alterar los archivos.
Los informes se publican sin textos íntegros, credenciales ni vectores. La
normalización bibliográfica es una vista de presentación revisada por hash;
no se sustituyeron silenciosamente los metadatos de origen en SQLite.

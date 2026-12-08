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

## Bloques pendientes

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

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

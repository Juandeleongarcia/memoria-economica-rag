# Métricas reales del motor

Fecha: 08/12/2026. **99 pruebas de regresión superadas** (66 anteriores y 33 nuevas).

Muestra reconciliada de doce casos reales; mixta y ficticia fueron reverificadas después de corregir errores.
Los textos y cifras detallados permanecen en outputs, excluido de Git.

| Caso | Estado | Llamadas lógicas | Tokens usage | Último intento (s) |
|---|---|---:|---:|---:|
| dato | suficiente | 1 | 2305 | 1.3808 |
| seguimiento | suficiente | 1 | 1812 | 0.8738 |
| comparacion | suficiente | 1 | 2381 | 1.0979 |
| calculo | suficiente | 1 | 2302 | 1.0515 |
| grafico | suficiente | 1 | 2279 | 0.6887 |
| historia | parcial | 3 | 6349 | 5.4227 |
| mixta | parcial | 3 | 6598 | 2.0333 |
| ausencia | insuficiente | 1 | 2231 | 1.0292 |
| ambigua | ambigua | 1 | 1873 | 1.0881 |
| ficticia | insuficiente | 1 | 2365 | 0.9148 |
| externa | fuera_ambito | 0 | 0 | None |
| inyeccion | fuera_ambito | 0 | 0 | None |

Muestra: 14 llamadas y 30495 tokens. Mediana de cinco cuantitativas: 1.0515 s.
Preparación: motor 18.085 s; API 17.218 s.
API real: 2303 tokens, 1.21 s para la pregunta; 38 observaciones contrastadas.

La prueba HTTP verificó creación, CAGR, tablas, gráficas de niveles/cálculo, referencias, int64 como texto,
aislamiento, borrado, conflicto de idempotencia, origen externo rechazado y repetición sin otra llamada.
Se contrastaron 3 celdas del XLSX original por lexema XML y SHA, sin redondeo float.
Los extractos documentales se contrastaron como subcadenas de los fragmentos originales.

Muestra pequeña e iterativa, no benchmark amplio. Tokens de estos casos, no todo el desarrollo ni errores HTTP sin usage. Duración del último intento excluye pausas; las etapas cacheadas conservan su usage original.

La pregunta mixta de la tabla reutilizó etapas tras una pausa; el tiempo del último intento no representa el turno completo.
Otra prueba mixta con fuentes separadas midió 64,3107 s incluyendo pausa y 6.874 tokens con el estimador inicial /3,3.
Se ajustó la reserva a /3,8 con margen de salida y headers. La cuota remota puede seguir exigiendo pausas.
Reprueba real tras el ajuste: **5.0941 s**, un intento, 6476 tokens y 3 llamadas; fuentes distintas para cifras y documentos verificadas.
Consulta real adicional de disponibilidad temporal: 1.2021 s, 2304 tokens; cobertura consultada por SQL sin inventar fechas.

Errores y correcciones: operación sin cálculo ausente en esquema (HTTP 400); atribución del régimen previo
a una reforma (frases completas, anclas y revisión de sujeto/tiempo); mezcla de parte numérica/documental
(separación y fuentes por ruta); entidad ficticia tratada como aclaración (comprobación local); repetición
innecesaria tras cuota (caché de etapas e idempotencia). Se añadieron pruebas de regresión.

Los controles conservadores pueden descartar afirmaciones válidas. Las respuestas histórica y mixta fueron
parciales. La revisión del mismo LLM no garantiza veracidad; la evaluación humana extensa queda pendiente.

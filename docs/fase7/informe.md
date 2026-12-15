# Fase 7 — cierre: mejora puntual, generalización no resuelta

Se mantiene el motor estable `MotorLocal` con **Qwen 3.5 4B** y **multilingual-e5-small**.
El candidato por facetas y mapeo independiente queda **inactivo**. Resuelve mejor
Bretton Woods, pero falla en una pregunta ajena al diseño y sigue siendo parcial
en otra. No hay evidencia suficiente para sustituir el motor principal.

La continuación recupera los checkpoints y completa el cierre **sin ninguna nueva
inferencia**. Las dos preguntas externas al diseño ya habían terminado durante la
ejecución anterior. Se conservan las diez respuestas experimentales, veinte llamadas
reales y sus prompts, contextos, métricas y resultados. No se repiten ni se alteran
las evaluaciones anteriores.

[Preguntas y respuestas completas, brutos, limitaciones y antes/después](respuestas_completas.md)
— [resultados estructurados](resultados.json) — [estado HTTP real](http.json).

## Qué está implementado

Se revisan los doce archivos de fase 7 ya versionados desde `e0ae7c2` y los dos
scripts pendientes, además de los resultados privados. Las cuatro eliminaciones
antiguas son ajenas a esta fase y se mantienen fuera de los commits.

- Recuperación automática por facetas, vocabulario económico bilingüe y combinación
  de candidatos FAISS/FTS5. Las facetas dependen de conceptos reconocidos; no equivalen
  a una descomposición semántica general de cualquier pregunta.
- Puntuación de documentos y pasajes completos, ventanas cortas y largas y selección
  complementaria dentro de límites por obra. Se evita descartar oraciones útiles
  únicamente por su puntuación léxica antes del reranking.
- Mapeo independiente: cada llamada recibe **un solo extracto** y su procedencia se
  fija antes de inferir. No se inventan ni reparan etiquetas del modelo. Los aportes
  se componen determinísticamente. Es un experimento, no una ruta activa del servidor.
- Equivalencias de representación numérica: porcentajes escritos en inglés/español,
  intervalos y decimales; no convierten porcentajes en puntos porcentuales ni eliminan
  signos. Se conservan validaciones de literalidad, cifras, fechas, entidades y permisos.
- Control conservador de negaciones compuestas sin marcador negativo en el soporte.
  Rechaza el párrafo real que invertía la relación entre caída económica y abandono
  del oro. No es una comprobación semántica universal y puede producir falsos negativos.
- Checkpoints por llamada y por parte, registro antes de inferir y conservación de
  resultados completos. Los extractos de evaluación no se usan como respuestas de producción.

El revisor semántico del propio LLM **se retira del código productivo**, no se deja
como opción activable. Detectó un error real, pero rechazó también dos aportes
correctos: falta de coordinación durante la depresión y transición a flotación en
1973. Sus dos diagnósticos quedan archivados; el script correspondiente solo los lee.

No se desarrolla más funcionalidad ni se añaden capas de validación en este cierre.

## Experimentos y resultados reales

Bloque inicial: **12 inferencias**. Seis comparan dos modelos sobre los mismos tres
contextos automáticos, prompt, semilla y parámetros. Las seis restantes generan
tres aportes independientes para cada una de dos preguntas con recuperación revisada.

Bloque posterior: **8 inferencias**. Dos revisiones semánticas diagnósticas descartadas
y seis aportes para dos preguntas fuera del diseño. Total: **20 llamadas**, no veinte
preguntas. Consumo registrado: **13.072 tokens de entrada y 3.180 de salida**.

| Configuración | Pregunta | Valoración asistida | Tiempo registrado |
|---|---|---|---:|
| Qwen 3.5, síntesis conjunta | Gran Depresión | Parcial | 59,20 s |
| Qwen 3.5, síntesis conjunta | Bretton Woods | Incorrecta | 70,97 s |
| Qwen 3.5, síntesis conjunta | Petróleo 1973/1979 | Parcial | 64,50 s |
| Qwen2.5, síntesis conjunta | Gran Depresión | Incorrecta, incluida inversión factual en las limitaciones | 105,79 s |
| Qwen2.5, síntesis conjunta | Bretton Woods | Incorrecta | 85,49 s |
| Qwen2.5, síntesis conjunta | Petróleo 1973/1979 | Abstención injustificada a escala de disponibilidad de evidencia | 86,77 s |
| Mapeo Qwen 3.5 | Gran Depresión | Parcial tras revalidación determinista | 44,42 s |
| Mapeo Qwen 3.5 | Bretton Woods | Correcta en el alcance revisado | 53,66 s |
| Mapeo Qwen 3.5, fuera del diseño | Reparaciones europeas de los años veinte | Incorrecta por falta de pertinencia | 49,67 s |
| Mapeo Qwen 3.5, fuera del diseño | Reformas y comercio en China | Parcial | 221,53 s |

En las **cuatro respuestas del candidato final**: **1 correcta, 2 parciales, 1 incorrecta,
0 abstenciones** (25 %, 50 %, 25 %, 0 %). Solo las dos últimas están fuera del ajuste:
**0 correctas, 1 parcial y 1 incorrecta**. No son resultados del banco final ni estiman
el rendimiento general del corpus. Los estados operativos `parcial` no se cuentan
automáticamente como aciertos.

Sobre las diez respuestas de todos los ensayos, no de una configuración única:
1 correcta, 4 parciales, 4 incorrectas y 1 abstención injustificada. No se mezclan estos
totales para anunciar una tasa de éxito del sistema seleccionado.

La respuesta original del mapeo sobre la depresión incluye una negación errónea.
Se conserva íntegra y se publica aparte su revalidación determinista, sin regenerarla:
queda una explicación parcial de políticas y coordinación, no una respuesta completa
sobre los factores de origen. El tiempo indicado corresponde a la generación original,
no a una nueva medición con el control posterior.

Los contextos se recuperaron automáticamente y se reutilizaron para aislar el generador.
Los tiempos de la tabla **excluyen esa preparación** y no son latencias HTTP completas.
No hubo aislamiento de carga ni repeticiones. El pico de 221,53 s en China está registrado;
no hay instrumentación suficiente para atribuirlo a memoria, suspensión u otra causa.
El objetivo de 10–20 segundos no se ha demostrado.

## Comparación válida con lo anterior

Bretton Woods dispone de una comparación con el motor estable A de fase 6: antes
entregaba fin de convertibilidad en 1971 y tipos fijos ajustables, omitiendo explicar
la flotación. El mapeo explica diseño, tensiones y la secuencia 1971/1973 con tres
referencias correspondientes. Es una mejora real de esa respuesta, no una prueba
de que toda la arquitectura generalice.

En Gran Depresión la comparación disponible es con **B experimental de fase 6**, que
invertía suspensión/restablecimiento del patrón oro. No existía un ensayo A estable
para esa pregunta. Ahora se conservan dos aportes parciales tras eliminar una negación
invertida. No se presenta como comparación con A ni como solución completa.

Las dos preguntas nuevas carecen de respuesta anterior bajo configuración comparable.
No se reejecuta el motor antiguo para fabricar una comparación adicional. Sus respuestas
completas y las anteriores están en el documento enlazado.

## Cuello de botella y evidencia

El fallo más claro de generalización es **recuperar y seleccionar evidencia pertinente**.
En reparaciones se hizo una única consulta en español. Los pasajes finales hablan de
intervencionismo bancario, financiación bélica y comercio español de otros periodos;
ninguno explica las reparaciones solicitadas. El LLM los parafrasea en lugar de reconocer
que no responden. Una cita real y una paráfrasis fiel no garantizan pertinencia.

Un sondeo FTS local de lectura, sin LLM, encuentra una fuente **ya existente y autorizada**:
*The Dawes Plan, the Young Plan, German Reparations, and Inter-allied War Debts*,
Office of the Historian. Sus cuatro fragmentos encontrados
(`8522821361017357605`, `575182316808480647`, `7991783162524519713`,
`3773163148939928541`) **no estaban ni en el conjunto de candidatos registrado ni en
las unidades puntuadas** de esa consulta. Describen reparaciones, deudas interaliadas,
tensiones, acuerdos y financiación de los años veinte. Véase [sondeo](sondeo_cobertura.json).
Las coincidencias generales del sondeo no son todas pertinentes y no constituyen una
anotación exhaustiva; esta fuente concreta sí permite localizar el fallo de recall.

No se justifica comprar otro modelo, descargar más documentos o reconstruir todo FAISS
para ese caso. La recuperación bilingüe actual depende demasiado de alias reconocidos;
la búsqueda léxica de términos residuales con AND es frágil para preguntas largas.
No se ha demostrado que cambiar los embeddings por sí solo sea la solución.

Hay además un problema generativo independiente: inversiones de negación y relaciones
incluso con contenido disponible. El mapeo reduce la mezcla de fuentes, pero no lo elimina.
El contenido recuperado también contiene antecedentes ambiguos, pies y notas mezclados:
por ejemplo, «la guerra» sin identificar o un párrafo actual combinado con una comparación
histórica. Esto limita tanto la selección como la interpretación.

China conserva «pudieron» y «contribuiría», pero recupera sobre todo reformas y expectativas
de acceso a la OMC. No explica suficientemente los mecanismos y efectos del comercio.
La respuesta no se califica como completa por tener tres referencias.

## Propuesta concreta para la siguiente fase

Probar primero **planificación bilingüe de la consulta**, con traducción de la pregunta
y extracción de conceptos, países y periodos, preservando los datos del usuario y sin
introducir hechos. Combinar recuperación en español/inglés y FTS por conceptos o frases,
en lugar de exigir todas las palabras residuales. Seguir usando un único LLM local.
Esto es una propuesta; no está implementado ni medido en esta fase.

Medir dónde se pierden fuentes conocidas: candidatos top-50 → documentos → pasajes →
prompt. Congelar el plan antes de una muestra pequeña de preguntas nuevas, incluyendo
preguntas sin soporte. Exigir pertinencia para el asunto central, no solo semejanza
general de vocabulario o una cita válida. No añadir como regla los términos de la
pregunta fallida ni devolver respuestas basadas en selecciones manuales.

Solo si falla el recall con consultas bilingües bien construidas, comparar embeddings
con una muestra y recursos medidos antes de reindexar. Si se recupera el documento pero
falla el pasaje, corregir por bloques/secciones los antecedentes y pies afectados y
actualizar incrementalmente sus vectores. Ampliar corpus únicamente tras demostrar
una carencia real. No seguir acumulando prompts o revisores del mismo modelo como
sustituto de una prueba de calidad.

## Configuración activa y comprobaciones

Producción conserva `MotorLocal`, `qwen3.5:4b` local, E5 Small, FAISS, FTS5, SQLite,
reranker y FastAPI existentes. Contexto del generador estable: 1.600 caracteres,
2.200 en consultas multiaspecto, 4.096 tokens de ventana y 256 tokens máximos de salida.
El candidato permanece con `activo: false`; no se conecta a `ServicioRAG`. Qwen2.5
queda instalado como modelo probado y descartado para producción; no hay fallback
automático. No se descarga ningún modelo ni fuente en la continuación.

**252 pruebas Python correctas** (26,180 s), **10 de frontend** correctas. API, portada
y OpenAPI devuelven 200; el motor está preparado en localhost:8000. Las pruebas no
certifican calidad histórica. No se ejecutan preguntas generativas adicionales para
cerrar la fase.

Se conserva el índice con 79.537 vectores y SHA-256
`01785768c3f6ad20488d8e018d6c67ca0c67933861d419a0be06dee9422b6281`.
Sin diferencias en frontend, almacenamiento/cálculos cuantitativos, permisos, modelo E5
ni servicio de selección del motor respecto a la base. No se usan las 60 reservadas.
Se mantienen las 145 autorizaciones operativas; no se modifican materiales docentes.

Los checkpoints de selección mantienen sus hashes originales. Retirar después el
revisor opcional cambia la huella del archivo, pero no estaba habilitado en las pruebas.
No se reescriben resultados ni hashes para aparentar una ejecución nueva. Los brutos y
extractos permanecen privados en `outputs/fase7`, excluido de Git; el repositorio guarda
las respuestas propias, metadatos de fuentes y diagnósticos.

Para consolidar sin inferir: `.venv\Scripts\python.exe -X utf8 -B scripts/cerrar_fase7.py`.
Para abrir la aplicación: `iniciar_app.bat`. No borrar registros de llamadas ni volver a
congelar la selección para continuar. Esta fase se cierra sin declarar resuelto el
problema histórico ni iniciar la siguiente propuesta.

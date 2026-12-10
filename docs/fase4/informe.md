# Cierre de la fase 4

Resultados obtenidos el 10/12/2026. Cierre rápido: reutiliza experimentos y
checkpoints; no ejecuta nuevas preguntas, descargas ni embeddings.

## Corpus y conservación

| Magnitud | Inicial | Final |
|---|---:|---:|
| Documentos | 258 | 283 |
| Páginas, incluidas virtuales HTML/TXT | 31.624 | 31.929 |
| Fragmentos y vectores | 78.508 | 79.537 |
| Observaciones económicas vigentes | 10.704.424 | 10.704.424 |

Se añadieron 25 documentos: once estudios ICE de historia económica española,
ocho textos OWID, cuatro artículos Milestones, un informe de la Comisión Europea
y un estudio ADB. Son 305 páginas adicionales: 293 PDF y doce virtuales.
Los 1.029 embeddings nuevos respetan E5 Small; los 78.508 anteriores son idénticos
bit a bit por ID. Los fragmentos nuevos tienen 134–424 tokens, media 360,17.
SQLite ocupa 5.899.608.064 bytes según el inventario guardado. No hubo ampliación
estadística: se mantienen 150.264 series y 527 territorios con datos. El catálogo
busca 9.374 identidades; 9.275 tienen datos y se superponen 55 conceptos de consulta.

Las 25 versiones nuevas tienen revisión individual por SHA para uso local;
no se concede permiso nuevo de envío a Groq. Hay 145 documentos operativos para
contexto local, con exclusiones y cuotas anteriores conservadas. Al reconstruir,
una versión distinta exige nueva revisión: el script falla de forma cerrada.
Los originales y resultados con texto quedan fuera de Git.

La cobertura ampliada comprende autarquía, desarrollismo, comercio, integración
europea, euro, crisis financiera, inversión china, industrialización, desigualdad
y metodología. Las matrices son alcances editoriales, no garantía de respuesta
para cada país o episodio; África, India y varios periodos siguen requiriendo
validación más específica. Los periodos OWID no delimitados se dejan desconocidos.

## Cambios implementados

- JSONL contextual persistido y releído antes de fragmentar nuevas preparaciones;
  exportación trazable de los 25 documentos con los mismos IDs SQLite/FAISS.
- pypdf conservado; comparación aislada de nueve páginas. Solo EC 2009 emplea
  extracción revisada PyMuPDF 1.26.7 por espacios intrapalabra, manteniendo el
  orden interno de columnas. Herramienta AGPL aislada, no dependencia del backend.
- Facetas bilingües y rama temporal adicional que conserva recuperación global;
  no se excluyen automáticamente explicaciones retrospectivas.
- Separación entre permisos locales y remotos; precarga del mapa fragmento/documento.
- Comparación Eurostat con códigos, moneda, escala y referencia de volumen
  explícitos, sin confundir composición variable EA con EA20 constante o Europa.
- Resolución de fuentes explícitas y de PIB nominal por habitante; nombres de
  instituciones no se interpretan como territorios.
- Controles conservadores contra décadas incompatibles, referencias temporales
  como «actual» sin anclaje, objetivos presentados como logros y comparaciones
  sin cobertura de los periodos. No certifican por sí solos respaldo semántico.
- La ruta mixta conserva datos válidos y declara cuándo no puede validar la explicación.

## Recuperación y aceptación

En los mismos trece casos de desarrollo: el documento positivo conocido pasa de
9/13 a 10/13, Recall@8 de 0,6923 a 0,7692 y MRR de 0,3411 a 0,4034. Las anclas
exactas bajan de 3/13 a 2/13: **no se acredita mejora del pasaje concreto**.
Se conservan los resultados anteriores y cuatro positivos alternativos nuevos,
inspeccionados antes del experimento, se miden por separado. Los qrels son
asistidos, no exhaustivos ni adjudicados por un revisor humano independiente.

Últimas ejecuciones registradas de las ocho preguntas públicas:

| Pregunta | Resultado | Tiempo (s) | Limitación |
|---|---|---:|---|
| 1. Gran Depresión: factores y políticas | Parcial | 26,0247 | Recomendaciones posteriores; faltan políticas realmente adoptadas. |
| 2. Bretton Woods | Parcial | 27,2525 | Faltan instituciones y explicación completa del sistema de 1944. |
| 3. Diferencias 1929/2008 | Abstención excesiva | 14,2607 | No se seleccionan ambos episodios; control bloquea comparación defectuosa. |
| 4. Desempleo España 2008–2015 | Correcta | 0,0837 | Ocho valores contrastados, unidad y fuente identificadas. |
| 5. Petróleo e inflación de los setenta | Parcial | 18,8303 | Evidencia BIS 1974; falta desarrollar el segundo shock de 1979. |
| 6. PIB español y pandemia | Abstención para aclarar | 0,0617 | Falta delimitar el final del intervalo solicitado. |
| 7. Crecimiento mundial, Europa y Asia | Abstención para aclarar | 0,0537 | Debe definirse la composición de Europa y Asia. |
| 8. PIB real por habitante España/zona euro | Correcta | 0,0873 | 48 valores Eurostat; composición EA variable explícita. |

Tiempos de distintas revisiones y estados de caché: no son una comparación
controlada de velocidad. Las clasificaciones son asistidas, no notas definitivas.
Las aclaraciones no cuentan como respuestas factuales correctas.

En 21 preguntas distintas se conservaron 27 ejecuciones, con doce llamadas reales
a Qwen y 7.657 tokens de entrada/salida en total. Clasificación asistida final:
siete correctas, seis parciales, dos abstenciones excesivas, una justificada y
cinco aclaraciones. Todos los casos siguen pendientes de revisión humana
independiente. Los errores iniciales se conservan; no se convierten en éxitos
por haberse bloqueado después.

Las dos abstenciones excesivas son exactamente:

1. **P3:** «¿Qué diferencias existen entre las crisis de 1929 y 2008?».
   EC 2009 contiene un capítulo comparativo, pero el contexto seleccionado y las
   afirmaciones validadas no cubren ambos episodios. El filtro final evita
   publicar una comparación sin fundamento; la carencia es de recuperación y
   selección, no ausencia de corpus. La coordinación elíptica de los episodios
   y el control temporal conservador requieren revisión futura.
2. **V6:** «¿Qué papel desempeñaron el comercio y la inversión en las reformas
   económicas de China?». Hay evidencia candidata en ADB 2019 y OWID, pero la
   recuperación/selección no suministra pasajes suficientes para una síntesis.
   No se ha demostrado una respuesta completa; la clasificación excesiva se
   refiere a no aprovechar siquiera la parte documentada. La traza guardada
   no permite aislar con certeza el fallo de ranking/selección del de generación;
   no se repite el ensayo para resolverlo en este cierre.

El contraste independiente coincide en 88/88 observaciones publicadas: treinta
CSV y 58 JSON. La prueba adicional de Excel verifica España 1986 en Maddison,
con hoja/fila y SHA. Los cálculos independientes confirman 1,075 puntos
porcentuales para desempleo francés y CAGR 0,85145607835455… % para PIB real
español 2019–2023. Las ocho referencias documentales finales comprobadas son
extractos literales; literalidad no implica relevancia o causalidad.

La simulación original de cinco preguntas consecutivas duró 107,8255 segundos
(26,0247; 27,2525; 31,8174; 0,0837; 22,6472). Se realizó antes de los controles
finales y no se repite artificialmente. Consultas sin LLM: 0,0468–0,0873 s.
Primeras históricas: 16,26–31,82 s; una mixta: 36,42 s. Repeticiones de 14–19 s
aprovechan cachés, incluida caché de prompt; **no prueban veinte segundos para
preguntas desconocidas**. Véanse métricas por etapa y RSS en los JSON guardados.

## Comprobaciones y cumplimiento

La regresión ya guardada pasó 203 pruebas Python y diez frontend. El cierre
rápido añade solo verificaciones dirigidas y HTTP; sus resultados quedan en
`comprobaciones_cierre.json`. Dos cargas completas pasaron quick_check y claves
foráneas; los cambios documentales posteriores se validaron por tablas afectadas.
FAISS y sus IDs se contrastaron completamente y se comprobó idempotencia con
encoder bloqueado. No se repiten estos experimentos durante el cierre rápido.

| Requisito docente | Estado | Evidencia |
|---|---|---|
| Un único LLM y recuperación local | Satisfecho en flujo activo | Qwen/Ollama, factory local, estado HTTP y pruebas de cliente. |
| PDF, TXT, CSV, Excel y descargas previas | Satisfecho | Inventario, localizadores reales y contraste de originales. |
| SQLite/vectorial y trazabilidad | Satisfecho técnicamente | SQLite, FAISS, referencias, SHA, páginas/líneas e IDs estables. |
| JSONL contextual real | Satisfecho para nuevas preparaciones | Caché previa releída y exportaciones privadas; cachés antiguas reutilizadas. |
| Cálculos reproducibles y unidades | Satisfecho en casos comprobados | Decimal, oráculos, comparación Eurostat y tests negativos. |
| Alcance 1900–actualidad y geografía | Parcial | Corpus amplio; cobertura editorial no equivale a evidencia suficiente. |
| Comparaciones y preguntas mixtas | Parcial | Casos funcionales; dos abstenciones excesivas y explicación mixta incompleta. |
| Fundamentación, relevancia y completitud | Parcial | Controles y fuentes; revisión semántica independiente pendiente. |
| Objetivo de 10–20 segundos | No demostrado globalmente | Varias históricas y una mixta superan veinte segundos. |
| Aplicación conversacional en directo | Funcional, defensa pendiente | Lanzador local y endpoints; preguntas futuras desconocidas. |
| Repositorio y documentación técnica | Entregados en este cierre | Código, inventario, arquitectura, resultados y reconstrucción. |
| Presentación y cinco respuestas en Excel | Pendiente de fase final | No preparar presentación ni completar demostración anticipadamente. |

El PDF original establece cinco minutos de arquitectura y fases posteriores de
preguntas; la indicación personal comunicada por el alumno es aproximadamente
cinco minutos totales. Se conserva esta diferencia sin inventar una resolución.

## Limitaciones y continuación

Prioridad futura: selección de pasajes complementarios, descomposición de
comparaciones, aprovechamiento del corpus autorizado y calibración de
abstenciones. Después, revisar semánticamente los resultados y medir preguntas
nuevas con recursos precargados. Los controles temporales pueden rechazar fechas
implícitas válidas. Hay datos con estado original no_clasificado, que no equivale
a observación directa. No construir agregados continentales promediando tasas.

No se inicia esa optimización en este cierre. No se ejecutan las sesenta preguntas
reservadas, Groq ni modelos nuevos. No se altera el frontend, el enunciado ni las
cuatro eliminaciones ajenas. Checkpoints anteriores: `c33b877` y `c663b0e`.
El commit final se comunica en el chat y queda en la historia Git.

# Fase 13 — cierre de la comparación

**Decisión: no activar una nueva configuración en producción.** La recuperación candidata mejora la disponibilidad de evidencias, pero las respuestas completas del generador estable siguen siendo insuficientes. El natural introduce más errores materiales. Se conserva la aplicación estable recuperable desde `0d561f5` y el checkpoint de diagnóstico `1607712`.

Cierre: 16/12/2026. La continuación reutilizó las doce respuestas ya finalizadas: **cero nuevas generaciones, recuperaciones o diagnósticos experimentales**. Se completaron su revisión, informes, regresión y sincronización. No se inicia otra fase.

## Resultados de recuperación ya calculados

La pasada corregida abarca **56.065 fragmentos principales autorizados para contexto local**, los **1.860 complementarios existentes** y **184 documentos/versiones autorizados registrados**. La primera pasada omitió permisos heredados de registros antiguos y queda archivada como incompleta, excluida de la decisión. Se aplica la regla vigente: `llm_local_extractos` si existe; en caso contrario `groq_extractos`. Una denegación explícita prevalece. No se concedieron permisos nuevos.

| Componente | Soportes conocidos en su ranking | En contexto, antes de compactar |
|---|---:|---:|
| A. Semántica directa, coseno conjunto | 2/12 | 2/12 |
| B. Léxica FTS5 | 10/12 | 1/12 |
| C. Híbrida A+B | 10/12 | 3/12 |
| D. Híbrida con reranker | 6/12 | 3/12 |
| E. D con selección actual | No comparable: ya es contexto acotado | 2/12; tras compactar, 1/12 |
| Híbrida federada sin reranker, sin ajuste de cupo | Véanse los rankings guardados | 5/12 |
| **Híbrida federada sin reranker, con ajuste de cupo** | Véanse los rankings guardados | **9/12** |

Son localizadores literales conocidos, no tasas de respuestas correctas ni una evaluación exhaustiva de toda evidencia equivalente. Los rankings tienen tamaños distintos: A/B hasta 100, C hasta 200, D hasta 64. E reproduce las funciones de selección sobre el mismo D, sin repetir todas las ramas del buscador avanzado. La tabla y posiciones por aspecto están en [tabla_recuperacion.json](tabla_recuperacion.json), [recuperacion.json](recuperacion.json) y [calibracion_indices.json](calibracion_indices.json).

La fusión por rangos entre índices evita mezclar sus distribuciones de coseno como si fueran idénticas. El reranker no demuestra una mejora general: desplaza o elimina soportes relevantes. La compactación elimina mecanismos y puede separar abreviaturas como U.S. La configuración elegida conserva RRF k=60, cuatro fragmentos, presupuesto de **900 tokens E5 como proxy**, sin reranker. Ajusta un extracto a las oraciones literales que caben en el cupo restante por obra, sin ampliar ese cupo. Subir a 1.200 tokens proxy no mejora el número de soportes. Parámetros fijados antes de generar en [seleccion.json](seleccion.json); grid de desarrollo en [contextos.json](contextos.json).

## Seis parejas nuevas, doce generaciones totales

Se usó Qwen 3.5 4B mediante Ollama, sin razonamiento extendido. Ambos generadores recibieron la misma recuperación automática elegida. El control conserva el JSON y la compactación del generador estable; el natural usa una instrucción sencilla, hasta cuatro oraciones/130 palabras y referencias predeclaradas. El orden se alternó por pregunta.

**El control no es el pipeline antiguo completo**: se mantuvo su generador sobre la recuperación nueva para separar efectos de generación. No hay un A/B de respuestas antiguo/nuevo que permita atribuir una mejora global a la recuperación. Las formulaciones se fijaron antes de las modificaciones; son temas de desarrollo, no las 60 preguntas finales.

| Pregunta | Estable | Natural | Latencia estable/natural |
|---|---|---|---:|
| T1. Represalias comerciales y Gran Depresión | Correcta | Incorrecta | 30,85 / 49,41 s |
| T2. Financiación del FMI frente al Banco Mundial | Abstención injustificada respecto a lo recuperado | Parcial | 16,43 / 42,85 s |
| T3. Instrumentos comerciales del New Deal y GATT | Parcial | Incorrecta | 22,61 / 53,76 s |
| T4. Ineficiencias de sustitución de importaciones | Parcial | Correcta | 21,82 / 43,62 s |
| T5. Deudas aliadas y reparaciones alemanas | Parcial | Incorrecta | 23,36 / 46,60 s |
| T6. PIB español 1973–1974 y perturbación energética | Parcial; abstención documental | Correcta | 17,11 / 43,99 s |

Juicio manual sobre respuestas finales:

- **Estable:** 1 correcta (16,7 %), 4 parciales (66,7 %), 1 abstención completa (16,7 %), ninguna clasificada globalmente incorrecta. T6 contiene además una abstención documental dentro de una respuesta numérica parcial.
- **Natural:** 2 correctas (33,3 %), 1 parcial (16,7 %), 3 incorrectas (50 %), sin abstenciones completas.
- Media de latencia: **22,03 s estable** y **46,70 s natural**. Recuperación media: 0,54/0,68 s. Tokens locales: **3.713 + 6.351 = 10.064**. No hubo cuota de API ni servicios de pago.

La latencia se mide desde la consulta al motor hasta su respuesta: incluye recuperación, cálculos, generación y validación. Excluye preparación en frío y cola/HTTP de la interfaz. Es una muestra exploratoria de seis parejas; sus porcentajes no estiman rendimiento poblacional ni acreditan la mayoría de preguntas desconocidas.

Las [respuestas completas, originales y finales, con fuentes](respuestas_completas.md) se publican sin volver a ejecutar consultas. [juicios.json](juicios.json) separa exactitud factual, pertinencia, cobertura, relaciones históricas, correspondencia con fuentes y abstenciones; [resultados.json](resultados.json) añade tiempos, tokens y cálculos por caso.

## Qué falla y qué ayuda

**Recuperación y selección.** La mezcla federada y el ajuste literal del cupo ayudan. La evidencia de desarrollo pasa de 5/12 a 9/12 sin modificar vectores. La búsqueda léxica encuentra pasajes útiles que la fusión y el reranker pueden relegar. Recuperar un documento relacionado no asegura conservar su mecanismo explicativo.

**Compactación.** En T2, el contexto recuperado contiene asistencia temporal del FMI y la función del IBRD. La solicitud real enviada por el cliente estable las pierde: conserva creación de instituciones y fechas, y corta una oración en U.S. El JSON original ya es `afirmaciones=[]`; no es un rechazo posterior del validador. La abstención es prudente ante los pasajes finales insuficientes, pero injustificada respecto a la evidencia recuperada. No debe atribuirse este caso exclusivamente al LLM.

**Generación.** T5 natural recibe una fuente que distingue falta de acuerdo en 1919 y fijación del monto en primavera de 1921; redacta que el monto se fijó en 1919. T3 vincula al New Deal una oposición a la ITO de posguerra y confunde ITO/OIT. Esos errores están en la salida original y sobreviven a los controles. No son fallos de embeddings ni errores introducidos por el validador.

**Preguntas mixtas y prompt.** En T6 ambos flujos conservan la comparación determinista: **7,79 % en 1973 frente a 5,62 % en 1974; descenso de 2,17 puntos porcentuales**. El estable reclama cifras que el código ya calculó y no contesta la parte documental. Hay un problema de encuadre de la pregunta mixta y pérdida de contexto. El natural sí publica una explicación respaldada del encarecimiento petrolero; dos afirmaciones rechazadas no se incluyen en el juicio positivo de su respuesta final.

**Fidelidad de citas y corpus.** Las referencias reales no impiden traslados temporales o causales. El material Saylor de T6 habla de un precio triplicado y la fuente oficial del embargo de duplicación/cuadruplicación; no se han armonizado bases e intervalos ni se fusionan ambas cifras como si fueran idénticas. La respuesta natural final se juzga frente a la fuente oficial que cita. Este matiz documental queda pendiente, sin nuevas descargas.

## Decisión de activación

Se valoró **recuperación candidata + generador estable**. No se activa: solo una respuesta plenamente correcta de seis, cuatro incompletas y dos fallos documentales de abstención, pese a disponer de mejores evidencias. La combinación con generación natural tampoco es suficientemente fiable, por sus tres errores materiales. Una mejora de recall no basta para justificar el despliegue.

La configuración candidata permanece fijada y reproducible; producción conserva su configuración previa. El obstáculo inmediato identificado es la compactación del estable y el encuadre de consultas mixtas; por separado, el natural altera relaciones con evidencia suficiente. **No se corrigen estos componentes en esta continuación ni se ejecutan más generaciones.** No se añaden validadores o arquitecturas para compensar los resultados.

## Comprobaciones de cierre

- **277 pruebas Python superadas**, 15,264 s; **10 pruebas frontend superadas**. Los dos tests nuevos comprueban permisos heredados/denegación explícita y ajuste literal sin superar el cupo.
- **12 reservas y 12 resultados**; ningún proceso evaluador seguía activo al recuperar el estado. Cero generaciones en esta continuación.
- Sin cambios de producción desde `0d561f5`: código `src`, configuración y frontend intactos. Cálculos y datos económicos conservados.
- FAISS principal conserva SHA-256 `01785768c3f6ad20488d8e018d6c67ca0c67933861d419a0be06dee9422b6281`. No se reconstruyeron embeddings ni se descargaron modelos/fuentes.
- Aplicación estable restaurada en `http://localhost:8000`; `/`, salud, OpenAPI y preparación devuelven 200 y motor disponible. Evidencia: [http.json](http.json), [cierre.json](cierre.json).
- `.env`, posibles copias, modelos, datos, índices y resultados crudos permanecen excluidos. El commit contiene informes y el generador offline del informe. Las cuatro eliminaciones antiguas no se incluyen; `enunciado` permanece intacto.

Para regenerar solo el informe, sin recuperación ni inferencia:

```powershell
.venv\Scripts\python.exe -X utf8 -B scripts/informar_fase13.py
```

No borrar reservas ni volver a ejecutar los evaluadores para completar este cierre. Los doce resultados y solicitudes originales están en `outputs/fase13/`; los informes y parámetros seguros quedan sincronizados con GitHub privado.

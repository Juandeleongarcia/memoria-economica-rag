# Fase 12 — resultado y decisión

**No se activa el candidato. El cambio de representación ensayado no resuelve el bloqueo histórico ni demuestra una mejora general de las respuestas.** Base estable recuperable: `6404a70`; checkpoint del piloto: `fb25350`. Fecha: 15/12/2026.

## Construcción real

Se reutilizaron 16 documentos ya disponibles y autorizados: manuales Saylor, recurso INTEF y artículos de Office of the Historian. La muestra cubre comercio, desarrollo, sistemas monetarios, Europa, Japón, China, India, África y Brasil. Selección fijada por documentos, antes de generar; no se crearon unidades a partir de preguntas ni respuestas.

- **435 párrafos originales completos** conservados con procedencia. **325 padres** tienen extractos narrativos aptos para el índice; **378 extractos** con posiciones canónicas.
- Tres índices complementarios sobre la misma muestra: **969 vectores actuales reutilizados**, **327 vectores de párrafos completos** y **327 enriquecidos**. Se calcularon **654 vectores nuevos**, sin sustituir el índice principal.
- E5 Small, 384 dimensiones, float32 normalizado. Máximos nuevos **350 y 388 tokens**, inferiores a 448. Los párrafos largos tienen múltiples vectores; no se trunca E5. Cada resultado conserva el padre íntegro aunque el contexto de generación se limite a extractos autorizados.
- Metadatos: título, sección, institución, URL, autor, fecha editorial si consta, países/conceptos/acontecimientos literalmente mencionados, licencia, bloque y offsets. Para HTML/XML no se inventan páginas físicas. No se asigna un periodo a partir de la fecha editorial: los años mencionados se guardan aparte; el periodo histórico no delimitado queda explícitamente sin inferir.
- **59 oraciones con conectores** extraídas literalmente y enlazadas mediante offsets. Son candidatos para analizar relaciones, no causas/consecuencias formalmente verificadas. No se construyó un grafo causal ni un resumen generativo que pudiera añadir hechos.
- Comprobación final: cero discrepancias de texto, offsets o relaciones extractivas; IDs de extractos únicos. Detalle en [procedencia.json](procedencia.json).

Los originales, padres, extractos y vectores quedan locales en `data/processed/historico_fase12/` e `indexes/historico_fase12/`. Los textos enviados al LLM mantienen las guardias narrativas, permisos, límites por obra, literalidad y cuotas existentes. No se envían documentos completos ni se habilita ningún destino remoto.

## Recuperación antes de generar

Se guardaron contextos para **seis preguntas y cuatro reformulaciones correlacionadas**, con cuatro variantes. La comparación de representaciones usa exactamente los mismos 16 documentos. El motor estable usa el índice principal completo: su comparación incluye diferencias de corpus/selección y no aísla el efecto del preprocesamiento.

La primera selección permitió que un párrafo largo agotara el límite de una obra. Se conservó en `outputs/fase12/recuperacion_inicial/`. Se añadió una selección por rondas entre párrafos, preservando el primer ajuste en `recuperacion_ajuste1/`. También se corrigió un corte en U.S. que se confundía con fin de oración. Al verificar de nuevo se reutilizaron todos los vectores: no se repitió inferencia de embeddings. Todas estas revisiones preceden a las generaciones.

Revisión manual retrospectiva de los contextos finales (no evaluación ciega):

| Variante | Contextos con soporte esencial | Alcance |
|---|---:|---|
| Estable | 0/10 | A menudo recupera historia económica española para otras regiones. |
| Fragmentos actuales, muestra de 16 | 6/10 | Recupera el mecanismo de represalias que pierden los padres en D1/R1. |
| Párrafos completos | 5/10 | Mejora la cobertura institucional de D2, pero no de forma consistente en el conjunto. |
| Párrafos enriquecidos | 5/10 | No aporta una ventaja consistente sobre los mismos párrafos. |

«Soporte esencial» no significa que todo el contexto sea pertinente ni que la respuesta resultante sea correcta. La rúbrica y cada caso están en [evaluacion_recuperacion.json](evaluacion_recuperacion.json). No son diez observaciones independientes ni una estimación del rendimiento poblacional.

Se eligió `completas` antes de generar por ser más sencilla que el enriquecimiento sin ventaja demostrada. Se mantuvieron registrados sus fallos previos. En D4/R3 sí existe evidencia explícita en **Keys to Economic Development**, dentro del corpus complementario de 39 documentos, pero fuera de esta muestra. No es ausencia de conocimiento en todo el corpus, ni se cambió la muestra para mejorar el resultado.

## Doce generaciones reales, sin repeticiones

**12 reservas, 12 resultados guardados**, Qwen 3.5 4B mediante Ollama, CPU, sin razonamiento extendido, una llamada por respuesta. El candidato usa prosa con etiquetas, hasta 220 palabras; el estable conserva su contrato de dos afirmaciones/40 palabras. No se modificó el prompt durante el lote. Por tanto, la comparación de respuestas mide el candidato completo, no exclusivamente embeddings o tamaño de unidades.

| Pregunta | Estable | Candidato | Tiempo estable/candidato |
|---|---|---|---:|
| D1. Aranceles y recuperación de los años treinta | Abstención | Incorrecta: causalidad no respaldada | 15,38 / 38,14 s |
| D2. Bretton Woods: pagos e instituciones | Parcial | Incorrecta: vincula FMI con preferencias arancelarias | 21,01 / 51,74 s |
| D3. Acuerdos comerciales de los treinta y posguerra | Incorrecta | Incorrecta: comparación incompleta, ITO y estructura rotas | 25,36 / 68,47 s |
| D4. Limitaciones de sustitución de importaciones | Abstención | Incorrecta: responde sobre Smoot-Hawley | 13,29 / 59,23 s |
| D5. Herencia colonial en África subsahariana | Abstención | Parcial: mejora pertinente, inferencias insuficientemente respaldadas | 13,41 / 51,53 s |
| D6. PIB español 1973–1974 y petróleo | Parcial | Incorrecta: explica patrón oro | 26,69 / 53,83 s |

Los tiempos corresponden al pipeline con contexto automático previamente guardado, incluida generación/validación y, en D6, consulta numérica. **No son latencias extremo a extremo**: excluyen recuperación ejecutada antes y preparación en frío. La media es **19,19 s estable y 53,82 s candidato**. La recuperación final del candidato reutiliza intensamente la caché del reranker, por lo que su media de 0,16 s no demuestra una aceleración real frente a la del estable. No se presenta la suma como un benchmark limpio.

Juicio manual exigente sobre la respuesta final, no el estado `parcial` que devuelve el programa: estable **0 correctas, 2 parciales, 1 incorrecta y 3 abstenciones**; candidato **0 correctas, 1 parcial y 5 incorrectas**. Las abstenciones estables son prudentes ante esos contextos pobres, pero el corpus previo sí contiene evidencias: se distinguen ambas perspectivas en [juicios.json](juicios.json). No se ha demostrado el objetivo de responder correctamente a la mayoría de preguntas desconocidas.

Consumo local: **4.248 tokens estable y 6.545 candidato; 10.793 en total**. No hubo cuota de API, Groq ni servicio de pago. Las 60 preguntas finales siguen intactas.

Para el candidato se conserva el texto natural recibido de Ollama; para el estable se guardó el borrador normalizado por su cliente antes de validar en MotorLocal, no el JSON de red literal. No se afirma que ambas capturas correspondan a la misma etapa interna.

Las [preguntas, respuestas originales y finales, fuentes y motivos completos](respuestas_completas.md) permiten revisar los juicios. [resultados.json](resultados.json) contiene tiempos, tokens y cálculos por caso.

## Dónde sigue fallando

1. **Muestreo/alcance efectivo:** un corpus globalmente disponible no implica que la muestra ni el motor activo lo recuperen. D4 tiene respuesta en una fuente ya existente que no entra en el piloto.
2. **Selección/reranking:** D1 conserva historia arancelaria y demanda agregada, pero excluye el pasaje que relaciona Smoot-Hawley, represalias y comercio. D6 prioriza patrón oro y medidas españolas de otro periodo. Embeddings de unidades mayores no garantizan recuperar la relación pedida.
3. **Generación:** D1 inventa una relación causal entre dos pasajes; D2 une negociación comercial y FMI; D3 pierde la condición de que la ITO no llegó a crearse. La prosa más larga no equivale a comprensión más fiable.
4. **Contrato/citas y validación existente:** el modelo coloca varias etiquetas dentro de un párrafo y el parser lo fragmenta. En D3 se pierden hechos por vincular fechas a un pasaje que no las contiene, aunque algunas aparezcan en otra evidencia o en un título. El original también contiene errores (ITO/OIT, comparación y causalidad), así que desactivar controles no convertiría el resultado en correcto. No se añadieron validadores nuevos ni se activó el modo experimental de validación por oraciones.
5. **Consulta mixta:** ambas versiones conservan el mismo resultado correcto, **7,79 % en 1973 frente a 5,62 % en 1974; −2,17 puntos porcentuales** con observaciones WDI. El candidato añade un mecanismo histórico ajeno. Las fórmulas y datos no se modificaron.

## Decisión y continuación justificada

Conservar el prototipo aislado y sus resultados; **no conectarlo a la aplicación ni reconstruir todo FAISS**. No hay evidencia favorable para extender estas representaciones al corpus completo. No se modifica la versión estable ni se añaden capas para ocultar el fracaso.

La siguiente comprobación útil sería localizar, con el corpus ya disponible y los fragmentos actuales, qué evidencia suficiente pierde cada etapa de ranking y selección. En particular, contrastar el ranking previo al cross-encoder con su salida sobre pasajes explicativos reales. Resolver esa selección antes de probar otra reconstrucción. Por separado, las respuestas originales muestran que también hay limitaciones de comprensión/atribución del 4B; no deben diagnosticarse como un problema exclusivo de embeddings. No se inicia esa fase aquí.

## Comprobaciones y reproducción

- **275 tests Python superados**, 15,533 s; **10 tests frontend superados**. Las pruebas nuevas verifican integridad de segmentación, abreviaturas, offsets extractivos y separación de fecha editorial/periodo, no calidad histórica.
- Sin cambios en cálculos, datos económicos, frontend ni configuración activa. Índice principal SHA-256 `01785768c3f6ad20488d8e018d6c67ca0c67933861d419a0be06dee9422b6281`, idéntico al inicial.
- Aplicación estable restaurada en `http://localhost:8000`; `/`, salud, OpenAPI y preparación devuelven 200, motor disponible. Evidencia en [http.json](http.json).
- El primer guardado FAISS falló por la ruta Windows con caracteres Unicode. Se corrigió usando serialización a bytes; se conservaron cachés y no hubo inferencias generativas previas que repetir.
- Fuentes, modelos, claves y resultados crudos excluidos de Git. La publicación segura contiene código del piloto e informes, sin alterar las cuatro eliminaciones antiguas ni `enunciado`.

```powershell
# Reconstrucción solo del piloto, con caché local; no ejecuta generaciones:
.venv\Scripts\python.exe -X utf8 -B scripts/experimentar_fase12.py construir
# Recuperación sin LLM; respeta los checkpoints existentes:
.venv\Scripts\python.exe -X utf8 -B scripts/experimentar_fase12.py recuperar
# Informe desde resultados guardados, sin nuevas inferencias:
.venv\Scripts\python.exe -X utf8 -B scripts/informar_fase12.py
# Reanudación controlada: el presupuesto ya está agotado, omite reservas existentes:
.venv\Scripts\python.exe -X utf8 -B scripts/experimentar_fase12.py generar --modo completas
.venv\Scripts\python.exe -X utf8 -B scripts/iniciar_app.py --sin-navegador
```

No borrar reservas ni resultados para repetir el lote. La configuración, huellas de código y contextos al generar están en `outputs/fase12/generacion_config.json`. Los informes no se ingieren como documentos y el preprocesador no los lee.

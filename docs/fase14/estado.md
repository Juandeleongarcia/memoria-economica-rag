# Fase 14 — mejoras activadas y límites

Base: `5a3e1b2`. Checkpoint: `13c68cd`. Cierre: 16/12/2026.

**Se activan la recuperación federada aprobada, conservación de contexto, segmentación corregida y síntesis conservadora. La ampliación a cuatro afirmaciones se descarta por errores materiales. No se afirma que la calidad histórica global esté resuelta.**

## Qué utiliza ahora la aplicación

- Mismo algoritmo I de fase13: E5 Small, FAISS principal y complementario, FTS5, RRF k=60 y ajuste literal al cupo, **sin reranker**. Cuatro fragmentos, presupuesto de recuperación de 900 tokens E5 como proxy. Se reutilizan ambos índices existentes.
- Los fragmentos ya recuperados no se someten otra vez a selección temática agresiva. El presupuesto de **3.600 caracteres** conserva completos los cuatro fragmentos de cada uno de los seis controles. Los presupuestos de 1.600 y 2.400 pierden parte de esa evidencia; 4.000 no mejora estos controles. Medición offline en [presupuestos.json](presupuestos.json).
- Segmentación literal que conserva U.S., EE.UU., iniciales, Dr./pp./Fig., decimales, referencias entre corchetes/paréntesis y notas en superíndice. No se borran unidades por contener varios años ni por comenzar en minúscula. En abreviaturas ambiguas se mantiene unido el contexto.
- **Qwen 3.5 4B, JSON sencillo y hasta dos afirmaciones** en la configuración activa. Se elimina la instrucción de cuarenta palabras; cada afirmación puede desarrollarse dentro de los límites operativos del contrato. No se fuerza a usar todos los pasajes. Este límite conservador sigue pudiendo producir respuestas incompletas.
- En preguntas mixtas, el generador recibe el alcance documental: los cálculos ya están resueltos por código. No se alteran SQL ni fórmulas económicas.
- El intérprete examina solo la cláusula numérica al decidir si falta especificar un tipo de variación. Así, «y explica los cambios laborales» no se confunde con «calcula el cambio». Se conserva la aclaración para una variación numérica realmente indefinida. Las pruebas usan otro país/indicador, sin reglas particulares para la evaluación.
- Se mantiene la identidad canónica, los permisos por versión, límites por obra y reserva atómica con la guardia documental ya existente. Las referencias complementarias se publican con el registro previamente verificado y atribución. No se conceden permisos nuevos.

La integración reutiliza las funciones de fase13 en `recuperacion/federada.py` y el `Contexto` existente; no crea un motor paralelo. La configuración activa está en `config/contexto_local.json` y `config/recuperacion_avanzada.json`.

## Diseño y presupuesto real

Se fijaron seis controles T1–T6 y seis nuevas formulaciones U1–U6 antes de observar resultados. Los controles se leen de fase13: **no se vuelven a generar**. Se hicieron **12 generaciones nuevas**, todas locales, más un intento U6 que terminó en aclaración antes de llamar al modelo.

El protocolo fue adaptativo y se informa como tal:

1. Diez generaciones con contexto preservado y síntesis ampliada: T1–T6, U1–U4. Mejora algunas respuestas, pero T3/T5/U1 introducen errores graves. No se activa esa combinación.
2. Se pausa después del checkpoint completo U4, antes de reservar U5. U5 y U6 mantienen las preguntas fijadas y pasan a la variante conservadora de dos afirmaciones. U5 genera una respuesta parcial; U6 no llama al modelo porque el intérprete pide una aclaración errónea.
3. Se corrige el alcance del intérprete y se emplea la **duodécima y última generación** en R6: exactamente la pregunta U6, sin cambiarla para favorecer el resultado. R6 devuelve la comparación numérica, pero no completa la explicación histórica.

No se agregan los resultados ampliados descartados como si describieran la configuración activa. Esta última tiene **solo dos generaciones nuevas evaluadas, ambas parciales**, por lo que su validación generativa es limitada. Se conservan componentes con mejoras verificables de información, alcance y permisos; no se proclama una mejora global del porcentaje de respuestas plenamente correctas.

## Comparación antes/después: controles guardados

La columna «después» corresponde a la **síntesis ampliada descartada**, no a una medición de la configuración conservadora activa.

| Control | Antes, fase13 estable | Después ampliado | Tiempo antes/después |
|---|---|---|---:|
| T1. Represalias comerciales | Correcta | Correcta | 30,85 / 36,30 s |
| T2. FMI frente a Banco Mundial | Abstención | Correcta | 16,43 / 35,52 s |
| T3. New Deal y GATT | Parcial | Incorrecta | 22,61 / 55,23 s |
| T4. Sustitución de importaciones | Parcial | Parcial | 21,82 / 30,11 s |
| T5. Deudas y reparaciones | Parcial | Incorrecta | 23,36 / 58,72 s |
| T6. PIB español y petróleo | Parcial | Correcta según fuente citada | 17,11 / 44,31 s |

T1–T6 reutilizan los contextos automáticamente recuperados en fase13. Sus tiempos nuevos incluyen preparación de pasajes, cálculos, inferencia y validación, **pero no una nueva recuperación**. Los controles anteriores sí la incluyen, aproximadamente medio segundo. No son un nuevo benchmark extremo a extremo perfectamente pareado.

En T2 se recuperan las funciones del FMI y del IBRD perdidas en la compactación anterior. En T3 se mezcla la postura doméstica inicial con los instrumentos posteriores. En T5 cambia el alcance financiero de la Nota Balfour. Esos errores graves impiden activar la ampliación pese a las mejoras puntuales. Las omisiones/matices menores se distinguen en [juicios.json](juicios.json); las respuestas parciales no se cuentan como correctas.

## Nuevas formulaciones

| Pregunta | Configuración ensayada | Resultado | Tiempo |
|---|---|---|---:|
| U1. Préstamos estadounidenses y pagos alemanes | Ampliada descartada | Incorrecta: Alemania aparece como receptora de reparaciones | 39,01 s |
| U2. Mecanismos del Plan Marshall | Ampliada descartada | Parcial: financiación/mecanismo poco desarrollados | 29,32 s |
| U3. Objetivos Dawes frente a Marshall | Ampliada descartada | Parcial: solo queda Marshall | 45,94 s |
| U4. Propietarios y conglomerados japoneses | Ampliada descartada | Correcta, distingue reforma e intento de desmantelamiento | 45,44 s |
| U5. Dependencia comercial africana | Conservadora activa | Parcial: teoría general y Guerra Fría, sin mecanismo comercial suficiente | 39,16 s |
| U6. Desempleo español 2008–2015 | Sin generación | Aclaración errónea del intérprete, conservada en la traza | 0,08 s |
| R6. La misma pregunta U6 tras corregir alcance | Conservadora activa | Parcial: comparación numérica correcta, explicación documental ausente | 18,51 s |

La configuración ampliada obtiene **4 correctas, 3 parciales y 3 incorrectas en diez casos**. La conservadora obtiene **2 parciales en dos casos**, sin errores materiales identificados en el texto publicado, pero con omisiones importantes. No son muestras equivalentes ni una evaluación ciega del rendimiento poblacional. Las 60 preguntas finales siguen intactas.

Media ampliada: **41,99 s**, mezclando seis contextos reutilizados y cuatro recuperaciones nuevas. Media conservadora de dos consultas completas: **28,83 s**. Tokens nuevos: **11.610 + 1.793 = 13.403**. Todas las inferencias terminaron sin truncamiento; máximo de entrada+salida observado **1.352 tokens**, frente a ventana de 4.096. No se demuestra una aceleración global ni se usa latencia como sustituto de exactitud.

## Respuestas y evidencias

- [Respuestas completas antes/después, salidas originales y finales, referencias](respuestas_completas.md).
- [Resultados, dimensiones y métricas por caso](resultados.json).
- Evidencias literales para revisión privada: `outputs/fase14/evidencias_revision.md`. Permanecen locales, fuera de GitHub y de la ingesta.
- Solicitudes exactas, respuestas originales y borradores: `outputs/fase14/solicitudes/`, `brutas/`, `borradores/`. No se sobrescriben las salidas iniciales con revalidaciones posteriores.

No hay respuestas precargadas en la aplicación. Los informes de evaluación no se leen desde el preprocesador ni se insertan en el corpus.

## Guardia existente y errores pendientes

Se corrige una equivalencia léxica de la guardia causal: `wrought` puede respaldar «daños causados». Antes se rechazaba una afirmación correcta de T5. El test usa una inundación sintética para comprobar la regla general. No se introduce un validador semántico ni una excepción por pregunta. [revision_guardia.json](revision_guardia.json) documenta el cambio; **no se sustituye la respuesta original ni se aprueban las otras relaciones financieras erróneas**.

Los errores de interpretación no desaparecen con más contexto: en U1 se invierte quién recibe los pagos; en T5 se generaliza la posición de Londres a todos los aliados. Por eso se conserva la síntesis acotada y se descarta la ampliada.

La recuperación sigue pudiendo confundir una institución citada como fuente estadística con el tema histórico: R6 recupera una definición del Banco Mundial y otros periodos en lugar del mecanismo laboral español. La abstención documental es prudente frente a ese contexto, pero el corpus sí contiene otros materiales relevantes. No se atribuye ese fallo exclusivamente al generador ni se amplía el corpus para ocultarlo.

El material sobre petróleo mantiene diferencias entre la cuantificación de Saylor y la fuente oficial del embargo. T6 coincide con la fuente que cita, sin que aquí se hayan conciliado bases e intervalos. Quedan pendientes explicaciones más completas y mejor generalización; no se afirma haber alcanzado el 80 %.

## Verificación e integración

- **286 pruebas Python superadas**, 14,037 s; **10 pruebas frontend superadas**. Tras la última adaptación de parámetros, los nueve tests específicos vuelven a pasar. Incluyen segmentación, conservación, aclaraciones numéricas, permisos heredados, revocación y cupo literal sin reescritura. Ninguno usa el LLM real.
- Verificación de publicación de los trece intentos guardados: todas las citas documentales autorizadas se conservan; no hay revocaciones inesperadas. [publicacion.json](publicacion.json).
- El servidor confirma `recuperacion_federada=true`, `contexto_preservado=true`, `sintesis_ampliada=false` y **184 documentos/versiones autorizados**. Inicio, salud, OpenAPI y preparación devuelven 200. [http.json](http.json).
- FAISS principal y complementario conservan sus huellas; no se reconstruye ningún índice. Los módulos de SQL/cálculos económicos y el frontend no se modifican. Solo se corrige el falso positivo de alcance en la interpretación de preguntas mixtas. [cierre.json](cierre.json).
- Sin nuevas fuentes, modelos, Groq ni APIs externas de conocimiento. Cuotas y permisos existentes siguen vigentes. Las cuatro eliminaciones antiguas quedan fuera de los commits y `enunciado` permanece intacto.

## Respaldo y comandos

La estrategia anterior se conserva en `config/contexto_local_respaldo_fase13.json` y `config/recuperacion_avanzada_respaldo_fase13.json`. Para restaurar esa configuración, después de detener el lanzador:

```powershell
Copy-Item -LiteralPath config/contexto_local_respaldo_fase13.json -Destination config/contexto_local.json
Copy-Item -LiteralPath config/recuperacion_avanzada_respaldo_fase13.json -Destination config/recuperacion_avanzada.json
.venv\Scripts\python.exe -X utf8 -B scripts/iniciar_app.py --sin-navegador
```

La versión completa previa, byte a byte, sigue recuperable en Git `5a3e1b2`; restaurar solo configuración mantiene las correcciones de código. No se restaura nada automáticamente ni se tocan las eliminaciones del usuario.

Para regenerar únicamente el informe, sin búsquedas ni inferencia:

```powershell
.venv\Scripts\python.exe -X utf8 -B scripts/informar_fase14.py
```

El presupuesto de doce generaciones está agotado. No borrar reservas para repetirlas. La aplicación queda preparada en `http://localhost:8000` con las mejoras conservadoras, y esta fase termina aquí.

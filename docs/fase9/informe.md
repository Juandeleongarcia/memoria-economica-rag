# Fase 9 — corpus explicativo y diagnóstico real

15 de diciembre de 2026. Base `8312a89`; checkpoint del corpus/protocolo `79a04e7`.

**No se ha alcanzado el objetivo de funcionamiento fiable ni el 80% de respuestas correctas.**
Se incorporan fuentes y una representación complementaria funcional; la evaluación demuestra
problemas simultáneos de selección, generación y validación. El nuevo motor no se activa.
Se integra únicamente una corrección general del encaminamiento cualitativo, con regresión numérica comprobada.

## Enunciado y corpus anterior

Releídos el PDF oficial de cuatro páginas y la metodología. Las ocho preguntas ilustrativas
son ejemplos, no el límite de evaluación: se defenderán cinco consultas desconocidas desde 1900,
con citas verificables, abstención, aritmética reproducible, formatos heterogéneos y un único LLM.
Se conservan aplicación, GitHub, documentación y futura plantilla Excel como entregables.
No se ejecutan las 60 reservadas ni se altera la evaluación de fases anteriores.

De **283 documentos**, **145 (51,24%)** podían aportar contexto local. Entre estos, **77**
son informes recurrentes según sus títulos (annual report, informe anual, outlook, etc.).
Es una clasificación descriptiva, no una revisión semántica exhaustiva de todas las páginas.
Había ya 19 artículos Milestones y textos históricos de BdE/ICE: la explicación no faltaba
por completo. Miles de páginas técnicas no compensan que un párrafo causal pertinente no llegue al contexto.
Véase [auditoría reproducida](auditoria_corpus.json).

## Fuentes incorporadas y límites

[Inventario individual con URL, institución, autor, edición y licencia](fuentes.md).

- **18 capítulos de dos manuales Saylor Academy**: Principles of Macroeconomics v2.0 y
  World Regional Geography: People, Places and Globalization. Licencia de cada edición
  CC BY-NC-SA 3.0, uso académico no comercial, atribución y adaptaciones bajo igual licencia.
  Royal Berglee figura como autor del manual geográfico. El licenciante del manual macroeconómico
  pidió omitir atribución individual: no se inventa una autoría.
- **Una lección española de INTEF**, Guillermo Balmori Abella, 2021: medidas económicas
  y desarrollismo, CC BY-SA 4.0. Solo texto educativo original; sin imágenes, vídeos,
  ejercicios ni sus respuestas.
- **20 artículos textuales Milestones**, Office of the Historian, dedicación CC0 mundial,
  revisión oficial fijada `bb53f7821767bcb61f0c1124cd8ca82cd20b0ec7`.
  Se excluyen figuras, citas, notas y tablas. Su perspectiva diplomática estadounidense
  no sustituye una historia económica mundial plural.

Son **39 representaciones** de capítulos/lecciones/artículos, no 39 manuales completos:
**14 URL ya estaban en el corpus y 25 son nuevas**. La unión nominal por URL suma 308 documentos;
el almacén principal sigue con 283 y no se modifica. Los 39 se mantienen en el almacén complementario.
Los datos originales, textos y vectores permanecen fuera de Git.

No se incorpora OpenStax actual: sus condiciones prohíben ingestión en ofertas generativas
sin autorización escrita. Las versiones UMN consultadas están retiradas o responden 403;
se comprueba la licencia propia de las ediciones Saylor. La explicación oficial de retirada
señala antigüedad, lenguaje desactualizado, mantenimiento y antecedentes editoriales, no una
garantía de calidad de las alternativas. Estas advertencias se conservan.

La revisión detectó un error en Macroeconomics for the 21st Century: sitúa en 1979 el comienzo
de la guerra Irán-Irak. Se contrasta con el [Anuario de Naciones Unidas de 1980](https://cdn.un.org/unyearbook/yun/pdf/1980/1980_322.pdf).
**Un párrafo queda en cuarentena**, conservando el original sin corregirlo silenciosamente.
Las figuras asociadas ya estaban excluidas. Una licencia abierta no garantiza exactitud histórica.

## Cobertura efectiva

| Área | Aporte nuevo o reprocesado | Limitación |
|---|---|---|
| Primera Guerra Mundial y finanzas de entreguerras | Milestones: guerra, paz de París, Dawes, proteccionismo | Perspectiva institucional estadounidense; no explica toda la movilización mundial |
| Gran Depresión y políticas | Manual macroeconómico y artículos institucionales | Interpretaciones distintas; no tratar el modelo de oferta/demanda como consenso histórico único |
| Segunda Guerra Mundial y reconstrucción | Japón, Marshall, historia europea | Recuperar Japón no garantiza comparar Alemania y Japón |
| Bretton Woods y comercio | Tipos de cambio, Bretton Woods-GATT y Nixon | La selección aún puede omitir ruptura y flotación |
| Petróleo e inflación | Keynesianismo de los sesenta/setenta, embargo y economía del petróleo | Error editorial aislado en cuarentena; comparación 1973/1979 no validada de nuevo |
| Globalización e integración europea | Manual geográfico, APEC y desarrollo | Ediciones de 2012, sin cobertura actual garantizada |
| España | INTEF y corpus previo BdE/ICE | Solo una lección nueva; nivel introductorio, no una nueva monografía académica |
| China, Japón, India y desarrollo | Transición económica, reformas y capítulos regionales | Riesgo de mezclar Gran Salto y reformas posteriores; lenguaje/estadísticas antiguos |
| África y Latinoamérica | Geografía humana subsahariana, Brasil, Cono Sur y descolonización | La consulta de deuda latinoamericana de los ochenta no obtiene explicación útil |
| 2008 y deuda europea | Manual macroeconómico y corpus técnico anterior | No se añade una historia explicativa completa de la crisis de deuda europea |
| Pandemia y recuperación | Se conserva el corpus institucional anterior | Los manuales de 2012 no cubren la pandemia; no se presenta esa carencia como resuelta |

La cobertura de temas no equivale a cobertura de todas las preguntas de cada tema.

## Preprocesamiento y almacenamiento

Nuevo módulo `recuperacion/explicativa.py`, SQLite/FTS5 e índice FAISS complementarios,
sin escritura en SQLite económico ni en FAISS principal. Extracción estructural de HTML y TEI:
se conservan originales y SHA; se eliminan navegación, imágenes, figuras, notas, ejercicios y citas identificables.
Se usa texto del autor, títulos y secciones reales, sin resúmenes generados.

Se construyen **1.860 unidades vigentes**, con E5 Small local, entre **33 y 264 tokens**
incluyendo título/sección y prefijo `passage:`; sin truncamiento. La preparación inicial
generó 1.574 vectores; la corrección de segmentación calculó 309 entradas nuevas y reutilizó
las restantes. La caché conserva también representaciones anteriores que ya no están activas:
no confundir entradas calculadas con vectores del índice activo.

La segmentación conserva párrafos completos cuando caben, agrupa vecinos de la misma sección
y crea ventanas de oraciones completas cuando es necesario. Se evita partir iniciales de nombres.
Si una referencia de figura con comillas bloquea un párrafo, se conservan sus oraciones
narrativas completas utilizables, sin eliminar los controles de citas ni editar el texto canónico.
Esto recupera, por ejemplo, el pasaje sobre New Deal y política fiscal antes descartado por una figura.
No garantiza resolver todas las dependencias entre causa, condición y consecuencia.

Cada JSONL contiene ID estable por URL/texto, texto canónico literal, representación de búsqueda,
título, sección/tema real, publicación, años mencionados, territorios mencionados literalmente,
licencia/permisos, SHA, offsets y vecinos. **Periodo histórico desconocido permanece null**:
una lista de años mencionados o una fecha editorial no acredita cobertura histórica exhaustiva.
En páginas web, página es null y los ordinales son bloques persistidos, no líneas del HTML original.
Los originales mantienen sus anclas HTML o rutas TEI. Véase [ejemplo real CC0](ejemplo_cc0.jsonl).

No se añade PyMuPDF al backend: las fuentes nuevas son HTML/XML sin columnas PDF.
Se conserva el contraste previo de extractores documentado en fase 4, sin repetirlo ni descargar PDFs innecesarios.

## Recuperación y experimento A/B/C

B combina consulta original y expansión bilingüe local de fase 8, búsqueda semántica y FTS,
RRF y reranker local existente. Se reservan candidatos de las ramas antes del recorte;
los pasajes diagnósticos de Dawes y políticas fiscales llegan a los candidatos, pero quedan
en puestos 9/27 y 41/29. **El contexto final sigue perdiendo evidencias complementarias.**
La organización explicativa facilita encontrar documentos, pero no corrige suficientemente esa selección.

Tres preguntas, tres condiciones, mismo Qwen3.5:4b, thinking:false, prompt, seed y validación:
A contexto estable; B contexto explicativo automático; C pasajes originales manuales exclusivamente diagnósticos.
No hay IDs o respuestas de C en el recuperador ni en la aplicación. Nueve inferencias, sin repeticiones.

| Pregunta | A | B | C |
|---|---|---|---|
| Reparaciones de los años veinte | Abstención por fallo de recuperación | Incorrecta | Parcial |
| Gran Depresión y políticas | Parcial | Incorrecta | Abstención injustificada |
| Plan Marshall | Incorrecta | Parcial | Incorrecta |

**Ninguna condición obtiene una respuesta completamente correcta.** C conserva pasajes claros,
pero no es un oráculo completo de todas las interpretaciones posibles. En reparaciones, el modelo
atribuye a Francia/Bélgica un préstamo para Alemania. En Marshall transforma rechazo soviético en
incapacidad. La limitación generativa aparece aun con evidencia correcta y no puede atribuirse solo a E5.

También hay falsos descartes o problemas de contexto: «años 20» frente a «1920s» falla en la
comparación numérica; «World War II» no aparece en la ventana que solo dice «world war»;
el signo monetario `$` no siempre actúa como ancla equivalente. Se conservan los rechazos,
sin desactivar controles ni presentar el texto bruto como respuesta validada.

En B, sobre los seis pasajes diagnósticos conocidos: **Recall@5 33,33%, @10 50%, @20 50%,
MRR@20 0,2037**. No son qrels exhaustivos. A usa otra fragmentación: no se inventa un Recall
por IDs comparable. Presencia literal de los inicios diagnósticos en contexto: A 33,33%, B 16,67%,
C 100%. Esa presencia tampoco prueba respaldo semántico. No comparar estos porcentajes
directamente con las 24 consultas de fase 8.

Una reselección IDF de candidatos guardados (B2) recuperó un pasaje adicional de Marshall,
pero no solucionó Dawes ni Gran Depresión y quedó al nivel de A en esa medida literal.
Se descartó sin más inferencias; su prototipo queda solo en outputs, no en el backend.
[Métricas y límites](recuperacion_diagnostica.json).

## Ocho consultas adicionales y tiempos reales

Preguntas fijadas antes de consultar sus resultados; no utilizadas para ajustar la recuperación.
Son desarrollo adicional, **no una prueba ciega independiente**. Se conserva acceso al corpus
principal cuando el intervalo pedido acaba después de la fecha editorial máxima conocida de la ampliación;
esa precaución temporal no convierte la fecha editorial en cobertura temática.

| Caso | Resultado | Recuperación s | Generación s | Total s |
|---|---|---:|---:|---:|
| V1 — Aranceles, devaluaciones y cooperación | Parcial | 5,80 | 41,50 | 47,43 |
| V2 — Reformas económicas japonesas | Parcial | 2,45 | 53,36 | 55,93 |
| V3 — Agricultura y apertura china | Incorrecta: aclaración innecesaria | — | — | 0,07 |
| V4 — Deuda y ajuste latinoamericanos | Incorrecta | 2,39 | 50,38 | 52,87 |
| V5 — Reconstrucción Alemania/Japón | Parcial | 2,64 | 39,10 | 41,87 |
| V6 — Desempleo español en puntos porcentuales | Correcta | SQL | Sin LLM | 0,24 |
| V7 — PIB español y pandemia | Parcial | 23,69 | 50,68 | 74,54 |
| V8 — Crecimiento de España/Francia/Alemania, 2020 | Correcta | SQL | Sin LLM | 0,11 |

**2/8 correctas (25%), 4/8 parciales (50%), 2/8 incorrectas (25%).** Las dos correctas
son cuantitativas, cuya lógica no se cambia: esto **no demuestra una mejora histórica**.
La muestra no alcanza el objetivo del 80%, ni permite extrapolar una tasa poblacional.

En Japón, el contexto contiene explícitamente reforma agraria y desmantelamiento de zaibatsu,
pero Qwen elige narrar desmilitarización. Es una omisión generativa comprobable, no falta del corpus.
La comparación Japón/Alemania pierde el segundo país. En Latinoamérica no llega evidencia útil
sobre la deuda de los ochenta: hay un problema de selección/cobertura explicativa, sin demostrar
ausencia absoluta de evidencia en todo el corpus.

La confusión de V3 se corrige de forma general: una explicación de reformas con un alias
sectorial no se convierte en cálculo sin solicitar magnitudes. Se mantienen variaciones,
CAGR, porcentajes y puntos porcentuales cuando se solicitan. La única comprobación posterior
de V3 tarda **45,78 s** (recuperación 8,00; generación 37,68): ya se encamina como histórica,
pero sigue **incorrecta** por atribución causal y mezcla de citas. Se conserva separada;
no sustituye el fallo inicial ni mejora artificialmente el porcentaje de las ocho consultas.

Total de fase: **15 llamadas locales, 11.406 tokens de entrada y 4.208 de salida**.
El piloto reutiliza contextos: sus totales registrados excluyen recuperación previa; no son
latencias completas de extremo a extremo. Los ocho tiempos anteriores sí incluyen el flujo de consulta.
No hay aislamiento de carga ni repetición estadística; no se atribuye la variabilidad a una causa no medida.

[Preguntas y respuestas completas, fuentes, texto bruto, limitaciones y rechazos](respuestas_completas.md).
[Resultados estructurados y configuración](resultados.json). Las calificaciones son revisión asistida,
sin segundo adjudicador, y no equivalen al estado interno «parcial» del motor.

## Pruebas, actualización y conservación

**265 pruebas Python y 10 del frontend superadas.** La nueva regresión distingue una explicación
histórica sectorial de un cálculo explícito. No se modifican cálculos, gráficos, frontend ni servicio web.
La seguridad factual permanece: permisos individuales, literalidad, cifras, referencias y límites.

[Verificación](verificacion.json): 1.860 unidades literales con offsets/vecinos/permisos,
dieciséis observaciones contrastadas en SQLite y un cálculo Decimal contrastado directamente.
Una construcción aislada reutiliza todos los vectores, genera **cero embeddings nuevos** y
reproduce la huella del índice complementario. La validación no certifica por sí sola veracidad semántica.

La actualización es explícita por manifiesto: fuentes nuevas añaden unidades; textos modificados
requieren SHA revisado y reutilizan vectores de entradas idénticas; quitar una fuente del manifiesto
retira sus unidades del índice complementario. No hay vigilancia automática de carpetas ni autorización
automática de archivos desconocidos. Un SHA cambiado sin revisión bloquea el procesamiento.
La persistencia de IDs depende de URL/texto, no de posición física; vecinos/offsets se actualizan.

Permanecen 283 documentos, 31.929 páginas, 79.537 vectores y 10.704.424 observaciones vigentes
en el sistema principal. Su FAISS conserva SHA `01785768c3f6ad20488d8e018d6c67ca0c67933861d419a0be06dee9422b6281`.
No se reconstruye esa base ni se descargan modelos. Enunciado intacto; cuatro eliminaciones antiguas
fuera de los commits. Ningún uso de Groq, servicios de pago o información externa durante consultas.

## Decisión y continuación concreta

`config/historico_fase9.json` permanece `activo:false`; es registro de decisión, no un interruptor
leído por la fábrica. El recuperador complementario es funcional y experimental, pero **no se promueve**.
La aplicación conserva el motor estable con la corrección de encaminamiento y sus regresiones comprobadas.

No justifica seguir ampliando indiscriminadamente el corpus ni cambiando embeddings. Antes de otro índice,
hay que probar con pocas evidencias claras una generación que preserve sujeto, modalidad y relación entre
afirmación/cita. Puede estudiarse el razonamiento del mismo Qwen o una presentación por pasajes más aislada,
midiendo coste y respuesta completa; esta fase no los prueba ni afirma que funcionarán.
En paralelo, revisar los falsos descartes numéricos/monetarios con contraejemplos, sin retirar las protecciones
que bloquearon errores reales. El acceso a pasajes complementarios sigue pendiente; Japón y C muestran
que resolverlo no basta por sí solo. La necesidad de otro modelo solo debería plantearse con este diagnóstico
y una prueba controlada, respetando el requisito de un único LLM activo.

## Reproducir sin nuevas inferencias

```powershell
.\.venv\Scripts\python.exe -X utf8 -B scripts/informar_fase9.py
.\.venv\Scripts\python.exe -X utf8 -B scripts/verificar_fase9.py
.\.venv\Scripts\python.exe -X utf8 -B -m unittest discover -s tests -v
node --test tests/frontend.test.mjs
.\iniciar_app.bat
```

Adquisición/reconstrucción complementaria explícita: `scripts/adquirir_fase9.py` y
`scripts/preparar_fase9.py`, con Python de .venv; usan cachés y licencias verificadas.
No son parte de una consulta. Los originales/datos/índices/checkpoints quedan locales y excluidos de Git.
Los archivos de resultados se conservan por pregunta. No volver a ejecutar generación para rehacer informes.
El piloto y las ocho consultas iniciales preceden a la corrección de interpretación; sus hashes se conservan,
y el código de ese punto está en `79a04e7`. La comprobación de V3 posterior está separada.

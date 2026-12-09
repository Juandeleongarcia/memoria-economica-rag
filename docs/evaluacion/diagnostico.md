# Diagnóstico de la línea base

## Continuación del 09/12/2026

El motor y los permisos permanecen congelados. Hallazgos nuevos contrastados:

- **Q0131/Q0132, Rusia 2020:** PIB por habitante y población tienen originales
  Maddison contrastados. Plan con territorio/indicador/fecha adecuados; selector
  rechaza «Rusia» como territorio sin equivalencia revisada. Es alias territorial,
  no ausencia de observaciones ni error aritmético. No equiparar Rusia y URSS.
  El mismo fallo aparece en **Q0147/Q0148, Egipto 2008**, con observaciones EGY
  contrastadas. Revisar sistemáticamente nombres españoles de los 527 territorios,
  distinguiendo nombres, códigos, agregados y entidades históricas.
- **Q0029, cadenas globales de valor:** error técnico HTTP 400
  `json_validate_failed` en generación, después del reintento de formato permitido.
  Se conserva el resultado y no se repite bajo la misma configuración. Consumo de
  esos errores sin usage no conocido. No es abstención ni carencia documental.
  Además, el intérprete transforma `pregunta_resuelta` en una afirmación explicativa
  no contrastada. Propuesta: conservar pregunta original inmutable para generación
  y validación y limitar la consulta expandida a conceptos, sin darla por evidencia.
- **Q0031, crisis asiática:** la frase sobre reflexión posterior y episodios
  posteriores no identifica las vulnerabilidades previas solicitadas. Una cita
  trazable y la etiqueta «parcial» no la convierten en respuesta pertinente. El
  documento ADB positivo aparece en lotes secundarios, sin recuperar el ancla.
- **Q0004, Japón de entreguerras:** el documento positivo sí aparece (rango 8 de
  búsqueda inicial y 4/5 de una autorizada), sin el fragmento con ancla. Esto
  permite separar documento relevante de pasaje apropiado. Q0005 no recupera
  ese positivo en ninguna de sus nueve búsquedas registradas.
- **Esperas:** distinguir HTTP 429 remoto de presupuesto local. `Presupuesto`
  estima entrada/esquema/salida y mantiene por 60 s un remaining leído, sin usar
  su reset ni recuperar progresivamente saldo. La ventana local suma usage total,
  incluso tokens de prompt que Groq podría excluir por caché. Los intentos sin
  429 remoto registrado pueden proceder de esa cautela local. Mejorar estimación,
  medición y lectura de cabeceras manteniendo márgenes y respetando todo 429;
  no desactivar el control durante la línea base para obtener tiempos mejores.
- **Q0038/Q0047:** el plan tiene `intencion=historica`, pero `aclaracion` contiene
  una explicación de la clasificación, sin pedir al usuario un dato faltante. El
  motor usa `plan.intencion=='ambigua' or plan.aclaracion` y responde `ambigua`
  sin recuperar. Es contradicción semántica entre campos, aunque el JSON cumpla
  tipos. Validar ese contrato cruzado y separar justificación interna de petición
  de precisión; no exigir cifras para una pregunta histórica. El prompt ya lo
  solicita, lo que demuestra que añadir instrucciones por sí solo no garantiza
  cumplimiento. No se ha aplicado el arreglo durante esta medición congelada.
- **Q0104, mixta España 1959:** cifra Maddison correcta, sin el contexto histórico
  solicitado. Estado parcial coherente con la salida incompleta; la referencia
  documental previa existe. Mejorar recuperación de la cláusula histórica sin
  deducir mecanismos causales del PIB ni puntuar como correcta una mixta por tener
  una sola cifra válida.
- **Q0157/Q0158, desempleo modelizado OIT/Japón:** los metadatos CSV originales
  del indicador WDI `SL.UEM.TOTL.ZS` identifican ILOEST/ILOSTAT como organización
  fuente. La pregunta nombra esa metodología, pero el plan restringe `fuentes=oit`
  y no contempla el distribuidor Banco Mundial; la serie local pertinente queda
  excluida. Separar productor, distribuidor, metodología, fecha de acceso y revisión.
  Si el usuario exige un portal/edición concreta, mantener esa restricción; en este
  caso no pidió descarga exclusiva desde el portal OIT. No resolver descargando
  otra copia de la misma serie ni mezclando revisiones sin advertirlo.

## Experimento bilingüe local, sin cambiar el motor

`scripts/diagnosticar_expansion_local.py` compara en 16 preguntas de desarrollo
la híbrida original con la misma recuperación tras añadir un glosario manual de
conceptos en inglés. No usa en la consulta títulos, IDs o anclas del gold y no
llama a Groq. Las hipótesis son posteriores al diagnóstico, no un test final ciego.
Misma cohorte: Recall de documento positivo conocido 0,125→0,500; MRR
0,015625→0,158482; ancla 0→0,0625. Seis casos mejoran en documento y ninguno
empeora en esa medida. La mayoría de anclas aún falta, y no se ha probado mejora
de las respuestas generadas. No comparar ese 0,500 del subconjunto con el Recall
de todo el benchmark como si fueran la misma población. Resultado persistido en
`expansion_local.json`; propuesta para una futura revisión, no activada en la app.

La tabla de calidad de `calidad_provisional.json` combina contratos numéricos
estrictos con revisiones asistidas expresas (`evaluacion/revisiones_asistidas.json`).
Se vinculan al SHA del resultado. No hay revisión humana independiente completada.
Los porcentajes incluyen una clase separada sin evaluar y otra de fallo técnico;
no se calculan contando automáticamente «suficiente» como correcto.

08/12/2026. **Evaluación parcial**; motor/configuración productivos sin cambios.
Este análisis es asistido por Codex leyendo respuestas, trazas, código y originales;
no se atribuye al usuario una revisión humana que no ha realizado. Las métricas
vigentes y sus denominadores están en `metricas_baseline.json`, y el estado exacto
de ejecución en `../../outputs/evaluacion_intensiva/baseline_v1/` (privado).

## Conclusión operativa

El almacenamiento, los vectores y la aritmética presentan comprobaciones sólidas,
pero **el sistema todavía no está acreditado para una defensa generalista**. Se
han encontrado abstenciones con evidencia disponible, confusión entre operaciones
y una respuesta histórica falsamente suficiente. La cita literal acredita origen,
no pertinencia ni verdad de la afirmación que la utiliza. No dar una nota global
de calidad a partir de estados del motor, tests de software o ausencia de errores
deterministas. No ampliar masivamente el corpus antes de corregir estos mecanismos.

## Casos contrastados

| Caso | Observación real | Causa y grado de certeza | Actuación propuesta |
|---|---|---|---|
| Q0213 / Q0214 | «mi padre tiene pelo?» y «5 mas 4 es ?» devuelven `fuera_ambito` en conversaciones nuevas. | Contraste real favorable de clasificación. El fallo previo del usuario no se reproduce en estas condiciones; su historial/contexto no es el del ensayo. | No afirmar que está corregido: no se cambió código. Añadir en una fase de corrección secuencias con contexto económico previo, manteniendo referencias de alcance. |
| Q0008 | La transmisión internacional de la Gran Depresión termina en `insuficiente`. Hay una fuente original contrastada: Bernanke, *Money, Gold, and the Great Depression*, HTML/página virtual 1. | Recuperación/contexto, confirmado: el documento positivo no aparece en los top8 de las búsquedas registradas. El generador intenta responder con otros materiales y su revisión indica que no responde la pregunta. No es ausencia del corpus. | Mejorar conceptos/consulta bilingüe, selección global y diversidad; conservar abstención si lo finalmente seleccionado no basta. |
| Q0007 | Respuesta `parcial` sobre mecanismos de la Depresión, limitada a un aspecto de España. Bernanke aparece en una búsqueda autorizada secundaria, pero no se utiliza en la respuesta. | Ranking/selección de contexto: se concatenan candidatos de búsquedas y lotes de permisos; se consume el cupo de cuatro extractos antes de una selección global. Un rechazo literal adicional reduce cobertura. | Unificar y deduplicar candidatos, puntuar globalmente, cubrir aspectos y geografía. No considerar el texto español una respuesta mundial completa. |
| **Q0013** | Pregunta mundial sobre financiación de la Segunda Guerra Mundial: respuesta `suficiente` centrada en pagos/deuda del franquismo. Usa dos fragmentos del BdE, páginas físicas 101–102 de *El sector exterior durante la autarquía*. | **Error confirmado de alcance y relación histórica en la generación; falso positivo de validación.** Las páginas describen deuda originada en la Guerra Civil y su amortización posterior. La respuesta la presenta como financiación del esfuerzo de la Segunda Guerra Mundial. El mismo GPT marca las tres afirmaciones respaldadas y que responde la pregunta. | Prioridad máxima: contrastar sujeto, evento, relación y fecha de cada afirmación con su evidencia, además de literalidad. No degradar el problema a «falta un libro». Debe abstenerse o responder solo un alcance explícitamente documentado. |
| Q0014 | Deuda de guerra y política monetaria de EEUU: abstención. Referencia preparada con Annual Report of the Federal Reserve Board 1945, página física 96. | Hay evidencia de al menos un aspecto. La abstención requiere revisar la búsqueda y el contexto seleccionado; no demuestra que la pregunta completa sea respondible con esa sola página. | Contrastar fragmentos efectivos, datos y límites antes de llamar a toda abstención injustificada. Mejorar selección sobre este positivo de desarrollo. |
| Q0016 / Q0017 | Bretton Woods produce respuestas parciales con referencias sobre paridades/convertibilidad. | Literalidad y procedencia verificables; no se ha certificado completitud histórica. La referencia de un aspecto no prueba todas las condiciones institucionales ni las etapas temporales. | Evaluar convertibilidad corriente frente a capitales y cronología con referencias adicionales existentes; no completar desde memoria del LLM. |
| **Q0271** | Tras PIB real por habitante de Alemania e Italia en 1954, «Para Italia, calcula ahora el cambio porcentual hasta 1960» devuelve `ambigua`. | **Interpretación incorrecta confirmada:** territorio/indicador/extremos bien resueltos, pero `operacion=puntos_porcentuales`. La capa matemática rechaza correctamente operar así sobre dólares PPA. Hay datos originales. No es fallo de la fórmula ni de cobertura. | Separar cambio porcentual y puntos porcentuales en contrato/alias y verificaciones previas; el contexto debe mantener la operación y unidades verificadas. |
| **Q0275 / Q0276** | Seguimiento Chile 1955→1960 se declara ambiguo alegando que falta un dato; el turno de tabla/gráfico vuelve a pedir intervalo. | Pérdida de contexto y afirmación no comprobada de disponibilidad. El intérprete no consulta SQLite para saber si 1960 existe; la referencia original contiene datos. Código guarda también planes ambiguos como contexto, con fechas vacías. | Resolver elipsis desde parámetros ejecutados válidos; no permitir que un plan ambiguo borre el último estado útil. Ausencia de datos solo después de consulta local. |
| Q0236 / Q0238 | Entidad inventada o indicador de definición inexistente producen `ambigua`, frente a etiqueta previa `insuficiente`. | Diferencia de taxonomía, sin inventar cifras. Necesita revisión de la etiqueta/contrato; no se debe contar automáticamente como alucinación. | Separar entidad inexistente, definición ambigua y ausencia de evidencia de una entidad válida. Conservar respuesta segura y hacer más preciso el estado. |
| Controles futuros | Algunas fechas futuras se clasifican `fuera_ambito` aunque la anotación propone `insuficiente`. | Hay desacuerdo legítimo entre alcance 1900–actualidad y falta de realización observada. No equivale por sí solo a error de seguridad ni a acierto. | Definir política para historia realizada frente a previsiones solicitadas expresamente. No cambiar etiquetas retrospectivamente para aumentar una puntuación. |

## Qué separan las métricas

1. **Recuperación local:** 32 preguntas de desarrollo con positivos preparados,
   tres métodos sin Groq, top8. Híbrida Recall conocido 0,5000/MRR 0,3219;
   semántica 0,46875/0,3188; léxica 0,15625/0,109375. Ancla específica en top8:
   0,125/0,125/0,0625 respectivamente (híbrida/semántica/léxica). Etiquetas asistidas,
   positivas y no exhaustivas: no equivalen a recall total del corpus ni precisión.
2. **Interpretación:** planes registrados permiten ver Q0271, Q0275 y alcance;
   clasificación contra anotaciones se publica como tabla de discrepancias,
   no «accuracy» sin resolver etiquetas debatibles.
3. **Datos/cálculos:** las celdas realmente retornadas se contrastan con sus
   originales; cálculos se comparan con un oráculo Decimal independiente. Si no
   existe cálculo por mala interpretación, no atribuirlo a la aritmética.
4. **Generación:** comprobaciones literales no miden causalidad, pertinencia o
   completitud. Q0013 es un contraejemplo concreto a esa equivalencia.
5. **Validación:** juicios internos y rechazos se conservan; el mismo modelo no
   es un juez independiente. Ninguna revisión humana se da por completada.

## Ausencias y restricciones: límites del diagnóstico

- 10,7 millones de observaciones no significan 10,7 millones de hechos homogéneos
  ni cobertura continua. Solo 12 conceptos comunes están normalizados, frente a
  miles de códigos nativos. Productividad, salarios, comercio, inversión, consumo,
  ahorro y cambio pueden necesitar alias de códigos ya almacenados.
- No se declara «indicador/país no existe en el corpus» porque falte en una fuente
  de referencia. Los tres casos sin dato canónico siguen pendientes de contraste
  global; las referencias históricas faltantes tampoco prueban ausencia global.
- 242 documentos procesados, 106 con permiso remoto registrado, 104 sin los dos
  saldos históricos inciertos. El permiso sigue sujeto a pasaje propio, límites,
  saldo y pertinencia; 104 no equivale a 104 obras disponibles para toda pregunta.
- Fechas de publicación y autores tienen lagunas en metadatos. Fechas de
  publicación, periodo tratado y fecha de la estadística son campos diferentes.
  Mejorar metadatos mediante evidencia oficial, no inferirlos del nombre del PDF.
- No se han probado todavía todos los indicadores, fuentes, países, tipos de
  preguntas ni premisas falsas del banco. Los errores concretos no autorizan
  porcentajes de fallo para categorías aún no ejecutadas.

## Taxonomía para continuar

El registro por consulta debe asignar, con evidencia: `ausencia_corpus_confirmada`,
`documento_insuficiente`, `indicador/territorio/periodo_sin_cobertura`,
`permiso_bloquea`, `recuperacion_semantica/lexica`, `ranking_contexto`,
`interpretacion`, `alias`, `normalizacion`, `incompatibilidad_metodologica`,
`calculo`, `generacion`, `validacion_demasiado_restrictiva`, `cita` y
`abstencion_con_evidencia`. Admitir varias causas y `pendiente`. No llamar a un
rechazo de evidencia irrelevante «validación excesiva» ni relajar permisos por un
resultado negativo.

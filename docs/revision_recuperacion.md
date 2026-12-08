# Revisión cualitativa de recuperación — 08/12/2026

Se ejecutaron 14 consultas por tres métodos: 42 recuperaciones reales, sin LLM ni
red. Se leyeron los primeros fragmentos híbridos de los casos, además de muestras
de FAISS/FTS5 y de posiciones adicionales. La revisión la realiza Codex leyendo
los textos: no es una evaluación humana independiente, un gold set ni Recall@K.
Estas preguntas se usaron durante el desarrollo y los ajustes; no son un conjunto
de validación independiente. No se evalúan respuestas conversacionales aún.

Los textos completos quedan privados en `data/processed/pruebas_recuperacion_completas.json`.
`comprobacion_recuperacion.json` publica referencias, IDs y tiempos, sin reproducir
los textos íntegros. La comprobación automática de trazabilidad contrasta los 187
resultados (138 fragmentos distintos) con 67 archivos originales, hashes, textos
y offsets de páginas, sin errores. Eso verifica procedencia, no suficiencia.

## Lectura de resultados

| Caso | Fragmento inspeccionado y referencia | Juicio y límite |
|---|---|---|
| Gran Depresión | `6537955807986855010`, `bde_crisis_cambiarias`, PDF física 95; también física 59 | Contexto pertinente de peseta/patrón oro y políticas. Parcial para una explicación mundial de causas; no generalizar España al mundo |
| Bretton Woods | `3712738598806341261`, mismo documento, física 61 | Directamente pertinente: acuerdos de 1944, dólar, cambios fijos ajustables e instituciones |
| Plan de 1959 | `5458269168740243543`, `bde_estabilizacion1959`, física 1 | Introducción pertinente sobre apertura y estabilización, no lista exhaustiva de medidas. El semántico `8060178138790620870`, física 2, detalla la orientación monetaria/cambiaria |
| Petróleo de 1973 | `760025697165154286`, `fed_oil_shock_of_1973_74`, texto limpio desde línea 10 | Inglés, pertinente para inflación y reacción de la Reserva Federal en 1973–74; no confundir con el choque de 1979 |
| Crisis de 2008 | Primer híbrido `7874179430167395760`, CEPAL física 34; segunda posición `5747401645908228954`, `ecb_tres_crisis`, física 11 | La primera posición es una comparación tangencial con 1982, no respuesta suficiente. La segunda sí describe liquidez, tensiones y propagación tras Lehman; hay evidencia útil dentro de top-5 |
| China | `6069339940844938248`, `wb_china_industria_urbana`, físicas 5–6 | Inglés, pertinente: organización industrial, reformas de 1978 y transformación institucional. No demuestra por sí solo todos los efectos posteriores |
| India | `660144616552750104`, `rbi_historia`, física 3 | Inglés, pertinente para crisis/reformas de 1991 y cambios de los ochenta/noventa; cubre una parte de la historia posterior a la independencia |
| Japón | `107152990499516220`, `cepal_5c77aa26`, física 91 | Discusión pertinente de técnica, salarios y exportaciones; el pasaje no basta para atribuir todos los mecanismos específicamente a la posguerra |
| Deuda latinoamericana | `6324882373109391748`, `cepal_deuda_perspectiva`, físicas 15–16; `5154877051189867839`, Federal Reserve, texto desde línea 1 | Pertinentes para vulnerabilidad externa, financiación y crisis de los ochenta; sus cifras documentales no se habilitan para cálculos |
| Política monetaria europea | `7197843072772314942`, `cepal_6c14ff6b`, física 43 | Trata 2024–25. Si se pretendía la crisis de 2008 o de deuda soberana, es contexto de otro periodo: hace falta aclaración. Una mención a Europa no valida el episodio |
| Español → inglés, oro y Depresión | `6556417583895208209`, `imf_latam_oro`, físicas 14–15 | Inglés, directamente pertinente a restricciones del patrón oro y abandono en América Latina durante la Depresión; no extrapolar automáticamente a cualquier país |
| Ambigua: «crisis» | `3591920463517544074`, `jst_cronologia`, física 31 | Cronología de crisis bancarias, no interpretación única de una pregunta sin país/episodio. El diagnóstico pide aclaración |
| Sin evidencia: Atlántida 2099 | `311603890477826810`, `cepal_6c14ff6b`, física 101 | No responde: trata cuentas fiscales del Caribe. FTS5 devuelve cero; FAISS encuentra vecinos con coseno máximo aproximado 0,843. Se señala falta de apoyo léxico/años; no se certifica una respuesta |
| Fuente inexistente explícita | Ningún resultado, los tres métodos | Abstención estructurada literal, sin recuperar fuera del corpus |

## Comparación y correcciones

- FAISS proporciona cercanía temática multilingüe, pero puede recuperar otro país,
  otro periodo o bibliografía. En deuda latinoamericana sus primeros 60 candidatos
  se concentran en una obra: la política de máximo dos por documento devuelve dos
  fragmentos. No se rellena top-k con cualquier texto para aparentar diversidad.
- FTS5 incorpora sinónimos y traducciones editoriales; aporta coincidencias literales.
  También puede sobrerrepresentar bibliografías con los nombres buscados. Para el
  caso español→inglés, se leyeron primeras posiciones nativas de ambos métodos
  que eran listas bibliográficas, no explicaciones del mecanismo solicitado.
- El híbrido usa RRF de rangos, después prioridades contextuales declaradas y
  diversidad. Se corrigieron los ejemplos de bibliografía del petróleo y patrón oro,
  así como industrialización sin China. Los resultados actuales pasan a texto
  explicativo de la Reserva Federal, FMI y Banco Mundial, respectivamente.
- El filtro temporal había eliminado contexto de 1959 por una etiqueta editorial
  1940–1958. Ahora se conserva con aviso de alcance no exhaustivo; fuente e idioma
  se filtran directamente. Geografía/temas editoriales tampoco se tratan como una
  anotación exhaustiva de cada frase.
- La normalización del control contextual se optimizó tras medir su coste. Las
  decisiones se compararon exactamente sobre 65 resultados reales antes/después.
  No se cambió ningún embedding, fuente, fragmento ni dato económico.

Los once casos económicos híbridos devuelven cinco fragmentos de tres a cinco
documentos. El límite es por documento, no por institución: las consultas de 1959
y Japón permanecen concentradas institucionalmente. Distintas denominaciones del
catálogo no se cuentan como instituciones independientes para afirmar pluralidad.

## Parámetros y límites

Se mantienen top-k=5, 60 candidatos por buscador, RRF k=60 y pesos iguales, máximo
dos fragmentos por documento y solapamiento máximo del 25 % del intervalo menor.
Son parámetros iniciales defendibles por simplicidad y coste; no óptimos demostrados.
La prioridad contextual es heurística: una palabra o un año pueden aparecer en una
comparación tangencial, y un párrafo relevante puede usar referencias implícitas.
Se conservan los rangos y razones para auditarlo. No se usa un umbral de coseno como
prueba de suficiencia ni un segundo modelo generativo como reranker.

El caso Atlántida demuestra una limitación obligatoria para el futuro RAG: vecinos
existentes no implican respaldo. Este módulo entrega candidatos no validados y avisos;
no certifica automáticamente la ausencia universal ni la suficiencia de evidencia.
El futuro motor deberá validar cada afirmación, aclarar ambigüedades y abstenerse
cuando el contexto no responda. La evaluación conversacional exhaustiva sigue pendiente.

## Metadatos de cita contrastados

También se detectaron textos de licencia en campos heredados de institución y
autores técnicos de PDF que no eran créditos editoriales. La presentación corrige
los avisos legales evidentes mediante el identificador de proveedor y conserva el
original. Se verificaron tres portadas locales: Luis I. Jácome H. en el documento
del FMI; Shahid Yusuf y Kaoru Nabeshima en WPS3806; José Luis Malo de Molina en la
conferencia del Plan de Estabilización. Las revisiones de título/autor/fecha
disponible se fijan al hash exacto en `config/referencias_revisadas.json`.

Los autores técnicos de otros PDF no se presentan como autoría confirmada: se
marca desconocida salvo créditos explícitos del catálogo/HTML/TXT o revisión de
portada. Los metadatos originales permanecen en SQLite. El catálogo bibliográfico
completo requiere curación posterior; no se ha reconstruido ni alterado SQLite ni
se ha cambiado la entrada E5 por estas correcciones de presentación.

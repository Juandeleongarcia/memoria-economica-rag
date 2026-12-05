> Registro del punto de control de 403 recursos. El cierre vigente está en [refuerzo histórico](refuerzo_historico.md) y [adquisición](adquisicion.md).

# Ampliación del corpus: criterios y seguimiento

## Punto de control de 403 recursos, 5 de diciembre de 2026

La fase inicial tenía 85 descargas y 33 obras históricas. La ampliación añade 318
recursos: el acumulado es 403 descargas de 450 candidatos, con 205 obras históricas
independientes, de las que 197 tienen texto suficiente según los controles actuales.
No se confunden con los cinco documentos metodológicos adicionales. Los ocho casos
excluidos y las páginas parciales se detallan en `calidad_corpus.json`.

Se retienen 28.946 páginas PDF totales, 28.339 de obras históricas y 25.565 páginas
con al menos 150 caracteres dentro de obras aptas. El corpus pesa 1.328.133.989
bytes, incluidos derivados; 745 archivos, 655 SHA-256 distintos. Superar el objetivo
orientativo de páginas obedece a informes completos de BIS, BCE, BdE, CEPAL y
archivos FRASER: no se han cortado libros para ajustar el total ni contado sus
capítulos como obras nuevas. No equivale a una lectura factual integral de 28.000 páginas.

## Mejoras contrastables

- WDI pasa de 17 a 91 indicadores; GMD añade 77 variables económicas nativas con
  datos desde 1900, sin contar flags ni dummies de crisis. GMD contiene 239 códigos
  territoriales históricos/actuales y previsiones; no son 239 países actuales.
- GMD tiene 175.135 celdas anteriores a 1960; HFS audita la hoja anual, con 162
  etiquetas territoriales y 2.932 variantes de series. No se cuentan todas como
  conceptos económicos distintos ni se presume equivalencia de monedas o escalas.
- ETD estándar realmente empieza en 1990; la versión enlazada aporta valores desde
  1950. Ambos paneles tienen 51 códigos, incluido territorio no reconocido por el
  catálogo BM actual. Las variantes sectoriales y ediciones se mantienen separadas.
- WID conserva originales y bibliografías de España, EEUU, China, India, Brasil,
  Sudáfrica y Japón; se auditan cuatro códigos de renta/riqueza, sin inflar el número
  por percentiles. ILO aporta desempleo, remuneración horaria e informalidad donde
  hay registros; las siete economías no tienen las tres series completas.
- OWID añade energía, materias primas, productividad y demografía. Se preserva
  metadato por gráfico; una serie de pobreza usa el umbral histórico de 1,90 dólares.
- BoE añade el libro del milenio: solo se cuantifica la hoja A1 (1900–2016), no se
  atribuye una auditoría de todas sus hojas. BCE aporta siete cambios con EUR y
  el tipo de depósito. Su unión no sustituye cambios históricos anteriores a 1999.
- Documentación: 62 obras Fed History, 10 informes históricos FRASER, 24 BIS,
  22 BdE, 22 BCE, 19 CEPAL, 12 AEHN, siete UNCTAD, cinco ADB y cinco Banco Mundial,
  además de LSE, RBI, OIT, BoE y otras. Son recuentos de obras conservadas, antes
  de descontar escaneos por institución. Ver `calidad_corpus.json`.
- Se incorporan crisis, guerras, patrón oro, Bretton Woods, descolonización, cambio
  estructural, desigualdad, reconstrucción, inflación y desarrollo. Los documentos
  académicos de trabajo y discursos institucionales conservan autor y contexto;
  no se tratan como consenso ni sustituyen fuentes estadísticas.

## Investigación y selección

Los scripts de descubrimiento leen índices públicos concretos, no hacen un rastreo
indiscriminado. Seleccionan años de cambios de régimen/crisis y fuentes regionales;
los JSON de descubrimiento guardan URL, fecha, HTTP e identificadores elegidos.
El catálogo es la selección final revisada, incluyendo correcciones manuales de
títulos LSE, diccionario GMD y temas CEPAL. Ejecutar otra vez un índice cambiante
no garantiza una selección idéntica; para reproducir los originales se usa el
catálogo versionado y se comprueban hashes y ediciones.

RBI ofrecía 22 enlaces de capítulos que devolvieron HTML: ninguno se cuenta como
descarga ni obra. ECB 2000 y el estudio monetario BoJ se rechazaron por cifrado.
RIETI ofrecía un PDF cifrado y una versión HTML pública completa: se conserva solo
esta última como una obra y no se le asignan páginas PDF. CEPAL >100 MiB se detuvo
antes de transferencia; no se relajó ese límite por volumen. ILO 429 no se reintentó
inmediatamente. NBER directo y Waseda devolvieron 403; no se eluden esos controles.

La comprobación de texto identifica escaneos, errores por página y una codificación
ilegible de HFS pese a muchos caracteres. Tres textos institucionales con pocas
raíces económicas se revisaron y documentaron como pertinentes. No hay duplicados
documentales por bytes ni texto normalizado, ni alertas del sketch al umbral actual;
esto no prueba ausencia de todo solapamiento narrativo. Los 90 archivos repetidos
por hash son metadatos incluidos en ZIP WDI y se conservarán con deduplicación en
el procesamiento posterior.

## Refuerzo posterior autorizado

El usuario solicita ahora reforzar España 1900–1990, India anterior a 1935, Japón
anterior a 1914, China industrial, África colonial/poscolonial, América Latina,
economía soviética y Europa del Este; ampliar solo series útiles y revisar fallos
y los ocho documentos problemáticos. Esa ampliación parte de este punto de control
y aún no debe confundirse con resultados terminados.

Las lagunas iniciales más visibles son la dependencia de una obra general para
España anterior a 1990, la escasez documental de India antes de 1935 y Japón antes
de 1914, historias soviética/europea oriental poco representadas, demografía y
energía histórica con tablas más abundantes que narración específica y diferencias
de definición/ruptura territorial. La matriz registra ausencia de etiquetas, no
ausencia absoluta de información dentro de cada libro.

## Verificación y límites de implementación

34 pruebas locales pasan; `pip check` y seis verificaciones de infraestructura son
correctos. La caché reutiliza los 403 recursos con cero solicitudes HTTP mediante
un transporte que falla ante cualquier petición. Se verifican todos los SHA-256 y
no hay archivos huérfanos en los directorios auditados. No se han añadido paquetes
durante este primer cierre de ampliación.

No se carga SQLite, no se crean índices, no se descargan embeddings, no se desarrolla
el RAG o la web y no se llama a Groq. El modelo único sigue siendo
`openai/gpt-oss-120b`. Se revisan secretos antes de versionar y se mantienen originales
y textos fuera de GitHub. El resultado actual se recalcula con los comandos de
`adquisicion.md`; este documento conserva el contexto del punto de control.

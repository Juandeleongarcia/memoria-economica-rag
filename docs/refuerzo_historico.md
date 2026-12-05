# Cierre de adquisición y refuerzo histórico

Revisión: 5 de diciembre de 2026. Evidencias numéricas en `cobertura_fuentes.json`,
`calidad_corpus.json`, `cobertura_espana.json` y `data/manifests/fuentes.json`.
Este documento describe el estado vigente; `ampliacion_corpus.md` conserva el punto
de control internacional anterior.

## Resultado y significado de los recuentos

| Medida | Fase inicial | Punto conservado | Cierre |
|---|---:|---:|---:|
| Recursos HTTP descargados | 85 | 403 | 443 |
| Obras históricas independientes conservadas | 33 | 205 | 236 |
| Obras con texto utilizable según controles actuales | No auditado con el control actual | 197 | 236 |
| Páginas de todos los PDF, incluidos métodos | 2.369 | 28.946 | 31.528 |

Se añaden **358 descargas** respecto de la fase inicial y **40** respecto del punto
de 403. El mensaje de reanudación mencionaba 401: ya existían dos descargas posteriores
verificadas, conservadas y comunicadas antes de iniciar este refuerzo. Se revisan
487 candidatos, con 44 fallidos vigentes. Ocho de los 47 fallidos del punto conservado
se recuperan; cinco fallos nuevos explican el total final. Las equivalencias parciales
no convierten un fallo en descarga.

El corpus activo contiene 809 archivos y 719 SHA-256 distintos, con
**1.399.498.777 bytes** (1,40 GB decimales). Los originales HTTP ocupan 1.356.249.343
bytes; el resto son miembros de archivos y derivados auditados. Hay 90 contenidos
repetidos en metadatos de paquetes WDI, sin duplicados documentales exactos ni por
texto normalizado. El sketch de similitud no genera alertas al umbral actual; no es
prueba exhaustiva de ausencia de solapamiento narrativo.

Los formatos físicos son: CSV 339, PDF 173, ZIP 95, TXT 77, HTML 68, JSON 44,
XLSX 6, XLS 5, DTA 1 y RAR 1. No son 809 fuentes independientes. Los derivados,
metadatos y archivos internos no aumentan el número de obras.

Los 237 recursos documentales incluyen **un capítulo** de 62 páginas: el depósito
UJA contiene España 1923–1939, no el libro entero España 1923–2023. No se cuenta
como obra independiente ni se le atribuyen cien años de cobertura. Además hay cinco
documentos metodológicos. Las obras históricas independientes contienen 30.859
páginas PDF; **29.596 páginas** superan el umbral de 150 caracteres en textos aptos,
descontando una página excluida manualmente. Es una medida de texto recuperado,
no una validación de cada afirmación, cifra, tabla u orden de lectura.

## Refuerzo específico de España

Se incorporan **19 recursos documentales españoles**: 18 obras independientes y
el capítulo UJA, más el ZIP monetario con cinco Excel originales. Los dos candidatos
españoles restantes (MPR y ULPGC) devolvieron HTML inesperado y permanecen fallidos.

| Episodio | Evidencia local incorporada |
|---|---|
| Principios de siglo, patrón oro y banca | Historia del BdE 1782–2017; ventajas y riesgos del patrón oro 1850–1913; dinero 1883–1998; integración de mercados de trabajo 1850–1930 |
| Primera Guerra Mundial y posguerra | 100 años de la Ley de Ordenación Bancaria de 1921; historia del banco y reconstrucciones monetarias |
| Primo de Rivera | Estudio UC3M de política presupuestaria 1923–1930; capítulo UJA 1923–1939, identificado como parte de obra |
| Segunda República y Guerra Civil | Revisión académica UC3M hasta 1936; historia del BdE y capítulo UJA; inflación histórica y crisis cambiarias |
| Autarquía | El sector exterior durante la autarquía, balanzas de pagos 1940–1958 (187 páginas); gran banca 1921–1974 |
| Estabilización de 1959 | La contribución del Banco de España al Plan de Estabilización (13 páginas); historia monetaria y crisis cambiarias |
| Desarrollismo | Cambio estructural desde perspectiva histórica, gran banca y reconstrucciones de dinero/precios |
| Petróleo y transición | Visión macroeconómica de 25 años de Constitución (66 páginas), con crisis energéticas y ajustes; estudio de los Pactos de la Moncloa de Mercedes Cabrera (30 páginas) |
| CEE | Artículo del BdE sobre la entrada de España y su balance macroeconómico (11 páginas), más el estudio constitucional |

`localizadores_espana.json` identifica páginas PDF por términos en tres documentos
centrales. Son localizadores léxicos: no prueban por sí solos ninguna afirmación.
El texto completo original de los acuerdos de Moncloa localizado en MPR no está
disponible; sí está el estudio académico. Cervantes devolvió 403 y no se eludió.

La matriz de documentos aptos para España pasa de una obra por periodo anterior
a 1990 a 10 (1900–1913), 9 (1914–1918), 11 (1919–1928), 13 (1929–1939),
11 (1940–1959), 10 (1960–1972) y 12 (1973–1989). Son etiquetas de alcance,
no porcentajes de cobertura ni documentos exclusivos sobre cada episodio.

### Series españolas comprobadas

La auditoría específica encuentra valores nacionales en **115 recursos tabulares**,
sin contar las comunidades de la EPA como otros países ni asignar los agregados
europeos a España. Conservar los códigos ESP, ES o Spain no implica armonizar fuentes.

En GMD, PIB nominal/real, IPC, inflación, población y exportaciones/importaciones
tienen valores desde 1900; el desempleo empieza en 1933 y tiene huecos. Deuda y saldo
público relativos al PIB también comienzan en 1900, con discontinuidades. Tipos
cortos/largos y cambio con el dólar aportan historia monetaria. Los rangos llegan
a 2027/2031 en varias variables porque **incluyen previsiones**, no porque existan
observaciones realizadas hasta esos años.

JST cubre España 1900–2020; HFS aporta series españolas 1900–2001 y el anexo
monetario del BdE tiene valores auditados 1900–1997, aunque el último libro se titula
1962–1998. Se conservan las cinco hojas de cálculo originales, sus unidades y la
posición real de la cabecera Years. Las hojas que comienzan antes de 1900 se retienen
íntegras, pero no inflan el alcance del proyecto. Los salarios del estudio UC3M
y otras tablas PDF todavía no son observaciones estructuradas cotejadas.

## Refuerzo internacional y cuantitativo

- India anterior a 1935: estudios LSE sobre tecnología colonial y capacidad fiscal
  hasta 1947; complementan los presupuestos y las historias monetarias ya adquiridas.
- Japón anterior a 1914: estudio RIETI sobre algodón y productividad, 1894–1924.
  Se recupera además el trabajo monetario BoJ de entreguerras. La historia anterior
  a 1914 sigue menos profunda que EEUU o Europa.
- China: estudios adicionales sobre mecanismos de la economía maoísta, industria,
  tecnología, empleo y desarrollo urbano. No se presupone consenso entre autores.
- África: estudio de comercio y moneda de África occidental británica 1912–1970,
  junto con 12 AEHN y materiales de UNCTAD; se recupera el texto de Tanzania 1961–2017.
- América Latina: libro CEPAL de la deuda desde perspectiva histórica y recuperación
  de cinco documentos escaneados de estudios económicos, industria y panorama social.
- URSS y Europa del Este: producción soviética 1928–1955 (Harrison), declive soviético
  1950–1989 (Easterly/Fischer) y Transition Report 1999 del EBRD para la transición.

Las estadísticas disponibles incluyen 91 indicadores WDI, 77 variables económicas
GMD (239 códigos territoriales, 215 economías del catálogo BM actual), dos medidas
MPD para 169 territorios y 53 variables JST para 18 economías. HFS tiene 162
etiquetas territoriales y 2.932 variantes, no 2.932 conceptos económicos diferentes.
ETD estándar empieza en 1990; el enlazado aporta datos desde 1950, con 51 códigos.
WID aporta cuatro variables seleccionadas de renta/riqueza para siete países.
ILOSTAT tiene 16 recursos y tres indicadores con disponibilidad desigual.

Se recuperan los tres ZIP BIS desde el dominio actual `data.bis.org`: sus series
de política monetaria, IPC histórico y servicio de deuda tienen 63 códigos geográficos
en conjunto y rango 1900–2026. El servicio de deuda privada no es deuda pública.
ECB conserva siete cambios con EUR y su tipo de depósito. OWID añade precios de
gas: su formato real no tiene columna ISO, por lo que las regiones se conservan
como etiquetas nativas. No se inventan países ni se suman frecuencias.

Hay más de cien códigos económicos nativos relevantes, pero no se afirma haber
armonizado cien conceptos independientes. GMD excluye flags e indicadores binarios
de crisis del recuento: esos campos originales siguen disponibles para estudiar
eventos. No se suman países/variables/celdas entre fuentes.

El libro anual de materias primas del Banco Mundial está descargado desde el enlace
anunciado por el editor. Su portada contiene referencias a una copia subida y
comparaciones de discrepancias: se han inspeccionado las hojas, pero queda **en
cuarentena** y fuera del resumen de indicadores disponibles hasta aclarar edición y
consistencia. La serie histórica de pobreza OWID a 1,90 dólares tampoco es el umbral
vigente ni se compara directamente con otro año base.

## Recuperación de texto y controles de calidad

Se procesan los ocho problemas conocidos sin modificar PDF originales: siete
alternativas mediante Windows.Media.Ocr y una mediante pdfplumber 0.11.9 /
pdfminer.six 20251230, del runtime documental de Codex. Windows ya tenía es-ES;
no se instala OCR ni se descargan idiomas o modelos. El español puede degradar
textos ingleses: se revisan muestras y se conservan advertencias.

Los lotes OCR escriben TXT por página y puntos de control. Poppler renderiza a lado
mayor 2.400 píxeles, con respaldo 1.600 ante timeout. Se limitan los tiempos y se
reanudan solo páginas ausentes. Algunos bloqueos exigieron render menor y cierre
del auxiliar WinRT; no se repitieron descargas. Tras revisión, los checkpoints e
imágenes pasan a `.cache/ocr_resultados`; el corpus conserva TXT completo y JSON
por página, con hash del PDF y paginación física exacta.

Se cotejan visualmente muestras de los ocho documentos y se leen textos de inicio,
centro y final. No es revisión íntegra. La página PDF 592 del estudio CEPAL 1990
queda excluida por OCR defectuoso; las cifras/tablas OCR requieren cotejo antes de
calcular o fundamentar una respuesta numérica. El WDR 2020 conserva el error previo
de pypdf en su página PDF 77, que no se contará como texto extraído. Las páginas
vacías, bibliografía y portadas tampoco se convierten automáticamente en evidencias.

Los PDF cifrados se distinguen de los que requieren acceso: solo se aceptan si
abren sin contraseña y sus permisos permiten extraer texto. Se comprueba el permiso
sin probar claves ni desactivar límites del parser. Esto recupera ECB 2000, BoJ,
RIETI y Warwick. Los originales conservan sus bytes y restricciones.

## Fallos, carencias y preparación posterior

`revision_fuentes_fallidas.json` revisa los 47 fallos conservados y documenta ocho
recuperaciones. Los 44 fallos finales incluyen 22 capítulos antiguos de RBI que
devuelven HTML, cinco selecciones ILO sin observaciones, 403/404 institucionales,
dos indicadores WDI inválidos, un PDF CEPAL >100 MiB, el anuario japonés con fallo
de conexión y las dos fuentes españolas rechazadas. Las listas completas y motivos
están en `adquisicion.md`; no se repiten bloqueos ni se presume equivalencia exacta
entre fuentes alternativas. Los dos 429 de India se recuperaron horas después.

Persisten cobertura escasa de Japón temprano, heterogeneidad de países africanos,
series discontinuas de salarios/paro españoles anteriores a mediados de siglo y
falta de algunas fuentes primarias completas. Las series históricas usan fronteras,
monedas, precios y reconstrucciones diferentes. Queda por resolver la cuarentena
de materias primas y validar numéricamente cualquier tabla recuperada por OCR.
La matriz no garantiza responder preguntas arbitrarias: será necesaria abstención.

No se construye SQLite ni FAISS, no se descargan embeddings, no se desarrolla el
RAG ni la interfaz. Los textos están preparados para **procesamiento posterior**;
todavía no hay fragmentación, normalización relacional ni evaluación de respuestas.
La recuperación externa solo ocurre en la preparación. El único LLM permanece
`openai/gpt-oss-120b`, sin nuevas llamadas a Groq en esta fase.

## Código, entorno y reproducibilidad

Se amplían lectores y validadores, selección dirigida, auditoría nacional española,
calidad documental y matriz región × tema × periodo. Nuevos scripts:
`seleccionar_refuerzo.py`, `auditar_espana.py`, `recuperar_ocr.py`, `ocr_windows.ps1`,
`extraer_pdf_alternativo.py` y `registrar_textos_recuperados.py`. Los scripts previos
de adquisición conservan lotes, hashes y checkpoints. Ejecutar una adquisición a la
vez y registrar alternativas solo tras comprobar sus muestras.

Para XLS históricos y PDF AES públicos se añaden a `.venv` y fijan
`xlrd==2.0.2` y `cryptography==51.0.1`; transitivas `cffi==2.1.1` y
`pycparser==3.12`. Hay 17 dependencias directas y 70 versiones en el lock, sin
modificar Python global. pdfplumber se ejecuta en el runtime documental separado;
se registra su versión y su script acepta un PDF local explícito, sin red. OCR
depende de Windows/Poppler/idioma ya instalado y no es una ruta Linux automática.

Pasan 40 regresiones, seis verificaciones de infraestructura y `pip check`.
La caché reutiliza los 443 recursos con cero solicitudes HTTP y comprueba sus hashes.
No hay archivos huérfanos en el corpus activo. Las pruebas usan datos sintéticos
solo como fixtures, nunca como corpus. Las claves, datos originales, textos,
imágenes de OCR y cachés permanecen fuera de GitHub. Solo se versionan código,
metadatos, estadísticas y documentación propios tras la revisión de seguridad.

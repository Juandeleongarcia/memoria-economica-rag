> Registro histórico de la fase inicial de 85 recursos; no representa el corpus vigente.

# Adquisición real del corpus económico e histórico

Fecha de ejecución y revisión: **5 de diciembre de 2026**. Esta fase implementa
adquisición previa y auditoría de originales. No implementa conversación, recuperación,
carga relacional, embeddings ni consultas económicas durante una pregunta.

## Alcance contrastado con el enunciado

Se han releído las cuatro páginas del enunciado y la metodología. El alcance es
1900–actualidad, con preguntas desconocidas y no limitado a las ocho ilustrativas.
Se necesitan PDF, TXT, descargas previas, CSV/Excel y persistencia posterior. La
adquisición mediante APIs públicas se ejecuta **solo en preparación**. La aplicación
futura usará evidencias locales y el único LLM Groq `openai/gpt-oss-120b` para
interpretación/redacción. Su configuración y el código del cliente no se han cambiado.

La amplitud se obtiene combinando WDI global, reconstrucciones de largo plazo,
estadística europea/nacional y documentos sobre episodios históricos. No se pretende
cubrir cualquier pregunta posible: se deberá usar la abstención obligatoria cuando
la evidencia local no alcance. Se conserva el original completo de cada fuente;
las estadísticas de cobertura cuantitativa cuentan solo valores desde 1900.

## Resultados ejecutados

Los valores comprobables se calculan en `docs/cobertura_fuentes.json` y se trazan
hasta `data/manifests/fuentes.json`. No se cuentan URLs localizadas como descargas.

| Resultado | Comprobado |
|---|---:|
| Recursos del catálogo | 90 |
| Recursos HTTP descargados y válidos | 85 |
| Recursos pendientes/fallidos | 5 |
| Archivos locales activos, incluidos miembros ZIP y TXT extraídos | 158 |
| Contenidos SHA-256 distintos | 142 |
| Tamaño físico del corpus activo | 79.071.070 bytes (79,07 MB; 75,41 MiB) |
| Documentos históricos/económicos distintos | 33 |
| Documentos metodológicos JST adicionales | 3 |
| Páginas de los 13 PDF | 2.369 |

| Formato | Archivos | Procedencia |
|---|---:|---|
| PDF | 13 | Originales institucionales/académicos |
| TXT | 23 | 1 original de Keynes y 22 extracciones HTML sin resumen |
| CSV | 59 | 8 descargas directas y 51 miembros originales de ZIP WDI |
| XLSX | 2 | Maddison 2023 y JST R6 |
| JSON | 22 | Datos y metadatos de Banco Mundial, FMI, Eurostat y Dataverse |
| HTML | 22 | Originales de artículos y discursos, conservados junto a sus TXT |
| ZIP | 17 | Paquetes originales de indicadores WDI, con CRC comprobado |

Los 16 contenidos repetidos son metadatos de países incluidos por el editor en
los paquetes WDI. Se conservan por fidelidad al original y a cada paquete; no son
observaciones económicas nuevas. La futura carga deduplicará por hash y clave de
serie/edición/periodo, preservando todas las procedencias. No se crearán embeddings
repetidos de esos metadatos. Ya se ha comprobado que **85 recursos en caché se
reutilizan con cero solicitudes HTTP** y que las claves originales de las tablas
auditadas no contienen observaciones duplicadas.

## Cobertura cuantitativa real

| Fuente | Territorios/variables disponibles en esta descarga | Periodos con valores desde 1900 |
|---|---|---|
| Banco Mundial, WDI | 17 indicadores; unión de 217 economías y 48 agregados, con cobertura desigual | 1960–2025; crecimiento empieza en 1961 y otras series más tarde |
| Maddison Project 2023 | 169 territorios, incluidos históricos; PIB real pc y población | 1900–2022, 123 años distintos en el panel |
| JST R6 | 18 economías avanzadas; 53 variables numéricas con datos desde 1900, no 53 conceptos macroeconómicos independientes | 1900–2020, 121 años del panel |
| FMI, Public Finances in Modern History | 151 países; deuda, crecimiento real, ingresos, gasto y saldo primario | 1900–2024 en el alcance auditado; original se remonta a 1800 |
| FMI, WEO DataMapper | 6 indicadores; hasta 229 códigos de territorios y agregados según indicador | 1980–2031; **incluye previsiones**, no datos realizados hasta 2031 |
| Eurostat | 5 conjuntos: PIB real, PIB real pc, HICP, paro y deuda; entre 31 y 45 códigos geográficos según conjunto | PIB desde 1975; HICP desde 1996; paro 2003; deuda 1995; hasta 2025 |
| INE, EPA 65334 | España, 17 comunidades y 2 ciudades autónomas; 21 estratos sexo/edad, un concepto de tasa de paro | 2002T1–2026T3; 41.409 celdas no nulas |
| FRED | 6 series de EEUU: PIB nominal/real, IPC, paro moderno/histórico y deuda federal | Paro NBER 1929–1942; PIB/IPC desde 1947; paro moderno 1948; deuda 1966; series modernas hasta 2026 |
| OCDE | Inflación anual general para España, EEUU, China, Japón e India, cuando disponible | Rango conjunto 1956–2025; 313 valores |

No se suman los países o indicadores de distintas fuentes: se solapan y usan
definiciones distintas. “Economía” no significa necesariamente Estado soberano.
El rango del panel no garantiza todos los años de cada serie. Eurostat emplea
códigos de dos letras y agregados propios; no se han confundido con ISO3.

Las nueve familias prioritarias están presentes: PIB nominal, PIB real, crecimiento,
PIB pc, inflación, desempleo, deuda, comercio y población. Se retienen variantes
relevantes: moneda local/USD, precios corrientes/constantes/PPA, desempleo nacional
frente a modelado OIT y deuda central frente a general/federal. El catálogo registra
unidades y la futura normalización deberá comprobarlas contra los metadatos.

España, EEUU, China, Japón, India, países de América Latina y África están incluidos
en las fuentes globales; UE/zona euro, agregados regionales y mundo también existen.
Maddison aporta 9.147 celdas no nulas anteriores a 1960 desde 1900; JST aporta
43.268. Son conteos de celdas originales, no observaciones armonizadas sumables.

## Cobertura documental

| Ámbito solicitado | Documentos realmente descargados, entre otros |
|---|---|
| Patrón oro y principios del siglo XX | Bernanke sobre oro y Gran Depresión; reforma monetaria; pánico de 1907; estudio del FMI sobre banca central latinoamericana |
| Primera Guerra Mundial y entreguerras | Keynes (1919), papel de la Fed durante la guerra y estudios sobre el oro/Depresión |
| Gran Depresión | Artículos Fed sobre Depresión, crack de 1929, pánicos bancarios y programa del oro de Roosevelt; Bernanke y FMI |
| Bretton Woods y reconstrucción | Creación y puesta en funcionamiento del sistema; posguerra; fin de la convertibilidad del dólar; reforma monetaria |
| Petróleo y estanflación | Crisis de 1973–74 y 1978–79, Gran Inflación y fin de convertibilidad |
| Deuda latinoamericana | Historia de la crisis de los ochenta y estudio FMI sobre banca central latinoamericana |
| Globalización e integración europea | WDR 2020 completo, crisis asiática de 1997, historia BCE e historia económica de España |
| Creación del euro | Historia institucional BCE, discurso Draghi y libro de Prados de la Escosura |
| Crisis de 2008 y deuda europea | Subprime, Gran Recesión, estudio BCE sobre tres crisis, discurso Draghi y análisis españoles |
| COVID-19 y transformaciones posteriores | Informes Banco de España 2020/2024, BCE 2025 y Global Economic Prospects junio 2026 |
| Japón e India | Discurso Kuroda 2019 sobre deflación; discurso RBI sobre reformas de 1991 e historia del RBI |
| España a largo plazo | El progreso económico de España, 1850–2000, de Prados de la Escosura (762 páginas PDF) |

Las etiquetas de eventos del catálogo son una selección temática razonada, no una
evaluación automática de fidelidad ni una promesa de responder cualquier detalle.
La documentación combina fuentes primarias y estudios retrospectivos; las opiniones
de Keynes o de un discurso de política económica se identificarán como tales.
Predomina el inglés en las fuentes internacionales; todavía no se han traducido ni
enviado sus textos a Groq. La respuesta en español corresponderá a la fase RAG.

## Archivos, ejecución y reproducibilidad

| Archivo/módulo | Función |
|---|---|
| `config/fuentes.json` | Catálogo de URLs públicas, cobertura declarada, unidades y condiciones |
| `scripts/adquirir_fuentes.py` | CLI de descarga explícita, selección por ID y actualización opcional |
| `rag/ingesta/adquisicion.py` | Transporte TLS, caché por hash, versiones inmutables, extracción ZIP/HTML y manifiesto |
| `rag/ingesta/validacion.py` | Validación estructural y semántica mínima de los siete formatos |
| `scripts/auditar_fuentes.py` / `rag/ingesta/cobertura.py` | Verificación de hashes y recuentos reales, sin red |
| `data/manifests/fuentes.json` | Evidencia por recurso y archivo, incluyendo errores e historial |
| `docs/cobertura_fuentes.json` | Métricas calculadas, países/códigos y años por indicador |
| `docs/incidencias_adquisicion.json` | Primeros errores encontrados y su resolución documentada |
| `docs/verificacion_adquisicion.json` | Pruebas y comprobación de caché sin solicitudes |
| `config/esquema_sqlite.sql` / `docs/modelo_datos.md` | DDL y semántica del modelo futuro |
| `tests/test_adquisicion.py` | Contratos de descargas, integridad, formatos, caché y esquema |

Comandos desde la raíz, en PowerShell:

```powershell
.\.venv\Scripts\python.exe -B scripts\adquirir_fuentes.py
.\.venv\Scripts\python.exe -B scripts\adquirir_fuentes.py --descargar
.\.venv\Scripts\python.exe -B scripts\adquirir_fuentes.py --descargar --ids mpd_2023 ine_paro
.\.venv\Scripts\python.exe -B scripts\auditar_fuentes.py --revalidar
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

`--actualizar` vuelve a consultar el origen, conserva versiones previas y guarda la
nueva en un subdirectorio por hash si cambia. El manifiesto activo describe la
última versión; la auditoría avisa de archivos de versiones anteriores u otros
archivos que queden fuera del manifiesto activo. No se borran originales antiguos.
La fecha y los resultados de esta descarga no se regeneran artificialmente si se
usa caché. Los metadatos del catálogo pueden corregirse sin descargar los bytes.

Los originales se guardan en
`data/raw/<institucion>/<tipo>/<recurso>/<prefijo_sha256>/<nombre_estable>`.
Los CSV de los ZIP se extraen debajo del paquete, conservando el ZIP original.
Los TXT derivados van a `data/processed/textos/<id>.txt` y conservan la relación de
hash con el HTML. Todavía no son fragmentos para RAG ni una base estructurada.

Las descargas se escriben primero como `.part`, se comprueba su validez y luego se
publican localmente con cambio de nombre. Se verifica tamaño declarado cuando
procede, cabeceras, CRC y rutas ZIP seguras. Se rechazan HTML disfrazado de datos,
libros vacíos, PDF sin texto útil y JSON de series sin valores reales. La auditoría
conserva ceros y descarta ausencias sin imputarlas. Los reintentos de fallos de red
o 5xx son limitados; no se insiste automáticamente ante 403/404/429. Cada fuente
fallida permite seguir con las demás. El límite de 100 MiB por descarga es una
salvaguarda técnica; no impone un máximo de documentos al corpus.

El manifiesto registra institución, título, URL solicitada y resuelta cuando se
obtiene respuesta, descarga UTC, formato, cobertura declarada, indicadores, unidades,
metodología, licencia/condiciones, ruta relativa, tamaño, SHA-256, validaciones y
relaciones entre originales/derivados. No contiene claves, cabeceras de autenticación
ni el contenido íntegro de los documentos. Las coberturas observadas, distintas de
las declaradas, se calculan en el informe de cobertura. `.gitattributes` y la escritura
JSON con LF conservan también la huella del manifiesto entre equipos y GitHub.

## Incidencias, límites y acceso manual

| Recurso pendiente | Resultado real | Continuación posible |
|---|---|---|
| Banco de España `be0101.csv` | La ruta del manual redirige/devuelve HTML; rechazada | Localizar el cuadro en la web vigente y actualizar el enlace público. Los dos informes anuales sí están descargados |
| Japón, estudio BIS 2004 | HTTP 404 | Nueva URL editorial o acceso manual. El discurso de Kuroda 2019 sí está descargado |
| China, Artículo IV FMI 2018 | HTTP 403 | Descarga manual autorizada desde el editor si disponible; no está en el corpus |
| WEO PDF abril 2026 | HTTP 403 | Acceso manual si permitido; WEO JSON y GEP junio 2026 sí están descargados |
| Parlamento, Euro@25 | HTTP 403/control de acceso | Acceso manual si permitido. Historia BCE y discurso de Draghi cubren parcialmente el tema |

También se localizó African Economic Outlook 2025 en AfDB, pero su página devolvió
403 durante la investigación. No se añadió como descarga completada ni se cuenta
entre los 90 recursos ejecutados. GEP 2026 y WDR 2020 aportan contexto africano;
la historia de países africanos concretos sigue necesitando más documentación.

Incidencias resueltas: el INE fallaba con el paquete de certificados de HTTPX;
se usa `truststore` (ya instalado) como dependencia directa, con el almacén nativo
y validación TLS activa. La ruta de Bernanke y el código del paro histórico FRED
se corrigieron contra sus páginas oficiales. La ruta antigua de WDR devolvía HTML;
se utilizó su ejemplar público en Naciones Unidas, conservando referencia editorial.
`fonttools==4.69.1` resuelve los avisos de fuentes CFF de PDF reales. No se actualizó
el resto de bibliotecas ni se alteró Python global.

El PDF WDR 2020 es válido y tiene texto útil, pero **la página PDF 77 excede el
límite de tokens por stream de pypdf**. Se mantiene la protección y se registra
esa página como error de extracción; no se presentará como evidencia extraída.
No hay otros avisos del extractor tras revalidar. Algunas páginas de portadas,
gráficos o escaneados pueden tener poco texto; el manifiesto registra ese conteo.
La siguiente fase deberá revisar orden de lectura, tablas y cobertura por página,
utilizando otro extractor local u OCR solo donde corresponda.

Las pruebas nuevas más las previas totalizan **24 casos correctos**. Se han repetido
las seis comprobaciones de infraestructura y `pip check`. Los temporales de la
sesión restringida de Windows requirieron `.cache/tmp`; FastAPI TestClient requirió
permiso para sockets locales. No se modificó el código Groq para resolverlo ni se
realizaron nuevas llamadas reales al LLM.

## Licencias, seguridad y continuación

No se publica ningún original, TXT derivado ni observación económica en GitHub.
`data/raw`, `data/processed`, `.env`, `.env.txt`, `.venv`, cachés y `.part` están
excluidos. Solo se versionan código propio, catálogo, manifiesto, estadísticas y
documentación. La redistribución de **todos los datos** permanece deshabilitada en
el manifiesto, incluso cuando una fuente ofrece licencia abierta, hasta revisar
atribución y condiciones específicas de los recursos que se quieran publicar.

MPD declara CC BY 4.0 con requisitos de cita de fuentes originales; JST declara
CC BY-NC-SA 4.0. WDI tiene excepciones de terceros; FRED depende del proveedor.
PDF, discursos y libros conservan sus propios derechos: acceso gratuito no implica
permiso general de redistribución. Las políticas y enlaces están en el catálogo;
no se aplicará una licencia del código a materiales de terceros.

Siguiente fase recomendada: revisar los diccionarios y las unidades de cada serie,
normalizar países y periodos, clasificar estimaciones/previsiones y cargar SQLite
con localizadores exactos. Después, preparar textos por página/línea, deduplicar,
fragmentar y crear FTS5/FAISS, descargando E5 solo cuando se autorice. Antes de esa
carga conviene reforzar historias de China y África, integración europea, fuentes
primarias de reconstrucción europea y datos regionales de España. Persisten lagunas
antes de 1960, rupturas territoriales y cambios metodológicos que el RAG no deberá
ocultar. La evaluación extensa se mantiene para la aplicación final.

Referencias editoriales verificadas: [WDI API](https://datahelpdesk.worldbank.org/knowledgebase/articles/1886674-new-features-and-enhancements-in-the-v2-api),
[MPD 2023](https://www.rug.nl/ggdc/historicaldevelopment/maddison/releases/maddison-project-database-2023),
[JST](https://www.macrohistory.net/database/), [FMI API v2](https://www.imf.org/external/datamapper/api/help),
[OCDE API](https://www.oecd.org/en/data/insights/data-explainers/2024/09/api.html),
[WDR 2020](https://www.worldbank.org/en/publication/wdr2020),
[Federal Reserve History](https://www.federalreservehistory.org/topics/international-events).

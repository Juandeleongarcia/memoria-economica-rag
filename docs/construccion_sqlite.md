# Construcción económica y documental local

La implementación está en `rag/almacenamiento`. La fuente de verdad es SQLite;
el proceso no importa el cliente LLM, no lee `.env` y no utiliza red. Los resultados
medidos se publican separadamente en `cobertura_sqlite.json`, `validacion_sqlite.json`
y `ejemplos_sqlite.json`; este documento explica los contratos del procesamiento.

## Ejecución

Desde la raíz del proyecto en PowerShell, con el corpus y el vocabulario locales:

```powershell
.\.venv\Scripts\python.exe scripts\procesar_corpus.py
.\.venv\Scripts\python.exe scripts\validar_base.py
.\.venv\Scripts\python.exe scripts\cobertura_sqlite.py
.\.venv\Scripts\python.exe scripts\ejemplos_consultas.py
```

El primer comando equivale a `--fase todo`. Actualiza únicamente entradas nuevas
o modificadas y reanuda los checkpoints incompletos. No vuelve a descargar fuentes.
Admite `--fase datos`, `--fase documentos` y `--ids id1 id2` para mantenimiento
acotado. Una segunda ejecución sin cambios verifica los originales y devuelve
`sin_cambios`; no crea nuevas observaciones, fragmentos ni eventos vectoriales.

La actualización ordinaria termina con `PRAGMA quick_check` y
`PRAGMA foreign_key_check`. La reconstrucción siempre utiliza `integrity_check`,
que verifica también todos los índices. Puede solicitarse esa comprobación en una
actualización con `--integridad-completa`; `validar_base.py` también la ejecuta.
En esta base de varios GiB la auditoría exhaustiva tarda considerablemente más
que las consultas de usuario. La ejecución permanece en estado `validando` hasta
terminar los controles; no se declara completa antes de conocer su resultado.

`verificar_idempotencia.py` repite realmente la actualización y compara todos los
IDs ordenados antes/después, además de contar las filas de evidencia afectadas.
Se ejecuta después de finalizar el escritor principal, sin cargas simultáneas.

Para reconstruir completamente con un archivo temporal y respaldo del vigente:

```powershell
.\.venv\Scripts\python.exe scripts\procesar_corpus.py --reconstruir
```

Se reanuda una reconstrucción interrumpida con el mismo comando. Solo sustituye
la base vigente al finalizar sin errores y superar integridad/FK. El respaldo se
conserva dentro de `data/processed`. En una aplicación futura deben detenerse sus
conexiones durante la sustitución; el cambio de archivo es una operación de
mantenimiento, no una actualización HTTP. No borrar manualmente WAL/SHM abiertos.
La auditoría completa y el cotejo de muestras se ejecutan después con `validar_base.py`.

`--base` permite una base privada alternativa en `data/processed` o `.cache`, útil
para ensayos aislados. No admite bases fuera de esos directorios. Los datos de las
pruebas unitarias no se incorporan al manifiesto ni a la base económica principal.

En una copia nueva falta deliberadamente el vocabulario, excluido de Git. Su
preparación explícita, independiente de cualquier consulta, es:

```powershell
.\.venv\Scripts\python.exe scripts\preparar_tokenizador.py --descargar-tokenizador
```

Descarga exclusivamente `tokenizer.json` de la revisión fijada y comprueba su SHA;
no descarga pesos, no ejecuta SentenceTransformer y no genera embeddings. Con el
vocabulario ya disponible, ese comando solo verifica el hash sin solicitudes de red.

## Contratos de los lectores

| Fuente | Formato y conservación |
|---|---|
| Banco Mundial | CSV extraídos de ZIP; código original, país/agregado, año, nombre y descripción nativos. Miles/millones, moneda, precios y PPA permanecen separados |
| GMD | CSV ancho y diccionario original; todas las variables numéricas pertinentes, incluidas dummies de crisis. `forecast_*` son flags, no indicadores nuevos |
| MPD | `Full data` sin duplicar hojas GDPpc/Population que repiten esos valores; también `Regional data`. PIB por habitante PPA 2011 y población se distinguen |
| JST | Todas las columnas numéricas; peg/base y flags de interpolación se conservan. Retornos como fracciones no se convierten automáticamente a porcentajes |
| HFS | Hojas anuales anteriores y posteriores a 1800 y hoja mensual. Conserva fila, variante, categoría, unidad, escala, momento, fuente y notas |
| ETD | XLSX estándar y DTA enlazado independientes. `VA`, `VA_Q15`, `EMP` y sector separados. El indicador de guerra es un flag de observación |
| Banco de Inglaterra | Hojas A/Q/M/W/D, periodos originales, bloques metodológicos, columna y cabeceras. Las fechas semanales se almacenan como fechas puntuales con frecuencia nativa W explícita; no se inventa una serie diaria completa |
| Banco de España | Los cinco XLS del anexo; posición variable de Years, libro/hoja/fila/columna y cabeceras originales. No se rellenan los años de guerra ausentes |
| FMI | JSON con parseo Decimal, clave completa y metadatos de edición. `projection-year` separa las proyecciones WEO; se ignora el stub nulo sin indicador |
| Eurostat | JSON-stat, offset y todas las dimensiones; unidades, sectores, valoración, frecuencia y estados originales |
| INE | CSV con separador punto y coma y coma decimal; territorio nacional/regional, sexo, edad y trimestre |
| FRED | CSV con fecha nativa; GDP/GDPC1/deuda trimestrales, IPC/paro mensuales. SAAR no equivale a flujo trimestral sumable |
| OCDE | SDMX CSV; método, ajuste, transformación, base y clasificación conservados |
| WID | Todas las variables descargadas, percentil, edad, población y calidad; no solo las cuatro variables del inventario anterior. Diccionario y bibliografías compartidos sin repetirse por percentil |
| ILOSTAT | Código, país, fuente primaria, sexo, clasificaciones, notas y estado de cada observación |
| BIS | CSV anchos; solo columnas de la frecuencia de cada fila, sin convertir la unión de calendarios en observaciones nuevas |
| BCE | Fecha/frecuencia, clave de serie, monedas, flags, unidad y multiplicador; la zona euro no se atribuye a España |
| OWID | Columnas y metadatos del gráfico originales; entidades sin ISO mantienen código/namespace nativo, no un país inventado |

La tabla de materias primas en cuarentena no se carga. Los datos simulados del ZIP
docente quedan fuera del manifiesto y del procesamiento.

Los XLSX se leen con XML en streaming para conservar el lexema decimal guardado,
incluidos dígitos que una conversión intermedia a float perdería. En XLS y DTA los
números son binarios en origen: se conserva su representación decimal reversible
`repr`, sin afirmar precisión decimal que esos formatos no contienen. CSV y JSON
se leen como texto/Decimal; SQLite guarda `valor_decimal` y `valor_original` como
TEXT, nunca como REAL.

Las matrices contienen muchas celdas vacías estructurales. Se contabilizan sus
marcadores y se conserva el original, pero no se materializan millones de filas
NULL. Las funciones de consulta identifican periodos ausentes sin rellenarlos.
Un cero sí es una observación; un valor inválido se registra con archivo/localizador
y motivo. Los duplicados naturales con distinto valor impiden activar la edición,
en lugar de seleccionar silenciosamente el primero.

No se aplican tipos de cambio, cambios de escala, rebases, interpolaciones ni
empalmes propios. Las series que el proveedor ya interpoló conservan sus flags;
eso no es una interpolación realizada por el proyecto.

## Normalización y estados

El catálogo BM aporta nombres y códigos actuales/agregados. Las entidades históricas
revisadas se separan de los países sucesores; otros nombres sin correspondencia
segura quedan en namespace de origen. Se conserva el código/nombre de cada fuente.
La identidad de país no garantiza fronteras constantes: las notas de la fuente
siguen siendo necesarias para las comparaciones históricas.

Las equivalencias conceptuales son un vocabulario explícito español/inglés,
independiente de las cifras. Los códigos sin equivalencia revisada permanecen
consultables como indicadores nativos y no cuentan como conceptos normalizados.
Actualizar ese vocabulario no cambia las observaciones ni sus IDs. El código de
un país o un percentil no aumenta artificialmente el número de conceptos.

Una unidad conserva etiqueta, magnitud, moneda, escala, precios, año base y PPA.
Lo no suministrado permanece desconocido. Las unidades ambiguas se delimitan por
fuente/territorio; una moneda local sin identificar no equivale a la de otro país.
Las bases reales no suministradas tampoco se consideran comparables entre países.
Los descriptores complejos de BoE/HFS requieren revisión antes de armonizarse.
En BoE y en el anexo monetario BdE, las unidades de las cabeceras complejas aún
no están certificadas por columna: la consulta entrega valor y procedencia, con
`calculo_habilitado=false`. Los cálculos y comparaciones se bloquean hasta una
desambiguación explícita. No se convierte una heurística de unidad en autorización
para calcular. El resto de unidades no interpretadas también bloquea aritmética.

Se conservan flags explícitos de previsión, estimación y provisionalidad. La
ausencia de flags da `no_clasificado`, nunca `observado` por defecto. MPD reúne
reconstrucciones y estadísticas modernas; el año por sí solo no permite clasificar
una celda. La fecha de adquisición original, conservada para el mismo hash, permite
identificar valores futuros; no se transforma una antigua previsión en observación
simplemente por reconstruir la base en otro año.

## Ediciones, checkpoints y cambios

El manifiesto es el registro autorizado de originales y licencias. Se verifican
los hashes en disco incluso cuando un recurso ya está procesado. Un archivo
modificado sin actualizar el manifiesto se rechaza; no se acepta como una nueva
edición legítima. Los archivos nuevos no registrados se enumeran en la validación.
La incorporación empieza por el catálogo/adquisición independiente, nunca por una
consulta del usuario al asistente.

Cada entrada se identifica por hashes, metadatos semánticos, controles de calidad,
versión del adaptador y configuración. Los cambios en diccionarios auxiliares
relevantes también invalidan el procesamiento correspondiente. Una revalidación
que solo cambia la hora de comprobación no obliga a reimportar cifras.

Los IDs se derivan de identidades canónicas. SQLite impide colisiones, claves
foráneas inválidas y duplicados naturales. Los datos se insertan por lotes de 10.000;
el cursor y el lote se confirman juntos. Una edición nueva está inactiva hasta
terminar, y la edición anterior sigue consultable durante la actualización. Si el
proceso se interrumpe, se regenera el flujo y se salta el prefijo ya confirmado.
Las revisiones completas se conservan, y las filas sustituidas dejan de aparecer
en `observaciones_vigentes`. No se suman distintas ediciones.

Un bloqueo del sistema operativo impide dos escritores del mismo archivo. SQLite
usa WAL, caché acotada y temporales en disco. La extracción PDF tiene además caché
por página, que permite reanudar sin volver a extraer páginas terminadas. Los
fragmentos preparados tienen caché con checksum. `preparar_documentos.py` permite
adelantar esa preparación durante una carga de datos, sin escribir SQLite; el
comando normal de actualización también los prepara si faltan. Los derivados
TXT/JSON con rutas reutilizadas se copian por hash para preservar las ediciones.
Los
tiempos registrados por recurso corresponden al tramo de ejecución medido; las
ejecuciones interrumpidas se distinguen. No se presenta su suma como un cronómetro
perfecto de toda la fase, que incluye desarrollo, ensayos y reanudaciones.

## Documentos y referencias

Se conserva texto original y limpio por página. Se reutilizan las ocho alternativas
revisadas (siete OCR y una pdfminer), junto con los TXT extraídos previamente de
HTML. Se eliminan encabezados/pies repetidos y números de folio de borde sin
sustituir el contenido por resúmenes ni traducirlo. Se registran vacíos, ruido,
errores de parser y exclusiones previas. Los límites de seguridad PDF siguen activos.

Las páginas PDF son posiciones físicas del archivo, no necesariamente el folio
impreso. HTML/TXT tienen una página interna virtual para almacenamiento; sus
fragmentos usan líneas/offsets del texto limpio persistido, sin inventar páginas
impresas. El original y el texto previo a limpieza se conservan para cotejar.

Título del catálogo, metadatos PDF/HTML/TXT, autores disponibles, institución, URL,
idioma y alcance histórico se guardan por separado. El idioma y algunas secciones
se detectan mediante heurísticas y se etiquetan como tales. Una fecha desconocida
no se deduce del periodo histórico; los años de copyright y las fechas técnicas
del PDF no se presentan como fecha de publicación confirmada. Las etiquetas de
acontecimientos son relaciones editoriales, no pruebas de causalidad o cronologías
generadas. No se atribuye un capítulo al volumen completo.

Todas las páginas tienen `cuantitativo_validado=0`: las cifras documentales,
especialmente OCR y tablas, no participan en cálculos económicos. El texto se
marca como información no confiable como instrucciones, preparación necesaria
para la futura orquestación del único LLM.

## Fragmentación E5

Se fija la revisión `614241f622f53c4eeff9890bdc4f31cfecc418b3` del vocabulario
`intfloat/multilingual-e5-small` y su hash en `config/tokenizador_e5.json`.
El límite de entrada es 512 tokens; el proyecto impone 448 incluyendo tokens
especiales, prefijo `passage: `, título y sección. El objetivo del cuerpo es 360,
con hasta 64 tokens de contexto y 48 de solapamiento. Se favorecen párrafos y
finales de frase; los párrafos muy largos se dividen por offsets del tokenizador.
Las colas cortas se unen cuando caben. Las excepciones cortas quedan marcadas.

Cada fragmento conserva el texto, entrada E5 exacta, tokens realmente contados,
documento, páginas/offsets, sección, método, idioma, fecha disponible y referencias.
El texto exactamente repetido dentro de una obra se almacena una vez y conserva
las páginas adicionales. No se fusionan pasajes de obras diferentes solo porque
se parezcan. El tamaño del fragmento no certifica el orden de lectura de una tabla.

Referencias técnicas: [ficha oficial de E5](https://huggingface.co/intfloat/multilingual-e5-small),
[FTS5 de SQLite](https://www.sqlite.org/fts5.html) y
[UPSERT de SQLite](https://www.sqlite.org/lang_upsert.html).

## Sincronización futura de FAISS

Esta fase no crea vectores ni archivos FAISS. `cambios_fragmentos` conserva altas,
bajas y modificaciones; cada consumidor futuro tiene su cursor independiente en
`consumidores_indices`. Una modificación de texto/contexto/configuración que cambia
la identidad produce baja del fragmento sustituido y alta del nuevo; restaurar una
fuente produce altas de los IDs reactivados. Un cambio de referencia sin cambiar la
entrada de embedding puede conservar el vector y leer la referencia actual de SQLite.

En la fase vectorial se deberá leer un snapshot consistente, codificar únicamente
altas/cambios pendientes, retirar IDs dados de baja, escribir un índice temporal y
un manifiesto con revisión de modelo, configuración y hashes, validar correspondencias
y publicar ambos atómicamente. Solo después se adelantará el cursor del consumidor.
Una interrupción antes de publicar repetirá el lote de forma idempotente. Cambiar
modelo/revisión/configuración requerirá un consumidor o reconstrucción separado.
Esta descripción es el contrato futuro; no es una implementación FAISS.

## Consultas y cálculos

`Consultas` abre SQLite en modo de solo lectura y `query_only`. Ofrece resolución de
territorios/indicadores, fuentes disponibles, selección explícita, punto, serie,
comparación, metadatos y búsqueda léxica limitada. Los parámetros van enlazados;
el LLM no recibe una función de SQL libre. Si hay varias fuentes o estratos se
devuelven opciones o una ambigüedad, sin elegirlos silenciosamente.

`calculos` usa Decimal y devuelve strings serializables, unidad, operación, precisión,
política de redondeo y referencias de las observaciones utilizadas. Incluye cambios
absolutos/porcentuales/pp, crecimiento acumulado de extremos, CAGR anualizado de
intervalos A/Q/M, composición de tasas anuales de PIB/IPC, extremos, media y huecos.
Una media no ponderada se etiqueta así; no representa un agregado territorial.

Se rechazan denominadores cero, unidades sin interpretar, bases incompatibles,
mezcla no explícita de previsiones y datos no marcados como previsión, frecuencias
distintas y series de diferentes instituciones/ediciones sin revisión. Los puntos
porcentuales requieren niveles en porcentaje; una fracción no se multiplica por
100 implícitamente. No se capitalizan niveles de deuda/PIB. No se inventa calendario
de huecos diarios ni se suman tasas mensuales interanuales.

Las previsiones se excluyen por defecto y solo se consultan con un parámetro
explícito. La abstención del contrato es exactamente:

> No dispongo de evidencia suficiente para responder

El detalle técnico se conserva aparte. Estas son funciones de datos, no un
asistente conversacional terminado; la validación final de citas/respuestas del
LLM se implementará y evaluará en las fases correspondientes.

## Repositorio y continuidad

Se publican código, esquema/migraciones, configuración, pruebas, documentación y
métricas agregadas. Los originales, textos íntegros, cachés, base de datos, modelos,
índices y credenciales siguen fuera de Git. La fase no contacta con Groq ni activa
servicios de pago. Se mantiene `openai/gpt-oss-120b` como único LLM futuro.

Los ejemplos completos se guardan privadamente en
`data/processed/ejemplos_consultas_completos.json`. La versión publicable
`docs/ejemplos_sqlite.json` omite los valores originales de las observaciones y
conserva los resultados calculados y sus localizadores. No sustituye a los
archivos fuente necesarios para reconstruir la base.

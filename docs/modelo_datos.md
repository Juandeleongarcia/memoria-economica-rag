# Modelo relacional: SQLite, versión 5

El DDL base está en `config/esquema_sqlite.sql` y las migraciones 002–005 en
`config/migraciones`. Existe una base persistente en `data/processed` con cifras,
páginas y fragmentos reales. Los resultados medidos se calculan separadamente del
inventario de descargas. Las fixtures se aíslan en `.cache`, fuera del corpus.

La implementación y los comandos están en `construccion_sqlite.md`. Se añaden al
modelo inicial `recursos`, `archivos_procedencias`, `denominaciones_territorios`,
`codigos_indicadores`, alias, `metadatos_series`/`contenidos_metadatos`, ediciones
activas, ejecuciones/checkpoints, incidencias, páginas, enlaces de páginas y la cola
de cambios para futuros consumidores vectoriales. No se crean vectores en esta fase.

## Grano y relaciones

| Tabla | Responsabilidad y grano |
|---|---|
| fuentes | Institución, título, URL, licencia y revisión de redistribución |
| archivos | Un contenido por SHA-256, ruta, formato, descarga y transformación padre |
| territorios | Países, territorios históricos, regiones, áreas y mundo |
| alias_territorios | Código específico de cada fuente, sin imponer que sea ISO actual |
| miembros_agregados | Miembro de un agregado durante una vigencia, fuente y método |
| indicadores | Concepto económico y definición; nivel/tasa/índice diferenciados |
| unidades | Magnitud, moneda, escala decimal, precios, año base y PPA |
| series | Indicador × territorio × fuente × unidad × frecuencia × ajuste × dimensiones |
| ediciones | Publicación y extracción; permite revisiones y fecha inicial de previsión |
| observaciones | Serie × edición × periodo original, valor y procedencia local exacta |
| documentos | Archivo, título, autor, idioma, fechas y versión del extractor |
| eventos / documentos_eventos | Relación temática muchos a muchos, no prueba de una afirmación |
| fragmentos | Texto, páginas/líneas/offsets y SHA del texto para referencias |
| fragmentos_fts | Índice FTS5 de texto con triggers de inserción, cambio y borrado |
| indices_vectoriales | Modelo/revisión, dimensión, métrica, configuración y hash FAISS |
| fragmentos_vectores | Correspondencia explícita FAISS ID ↔ fragmento ↔ versión de texto |

```mermaid
erDiagram
    fuentes ||--o{ archivos : origina
    fuentes ||--o{ series : define
    fuentes ||--o{ ediciones : publica
    territorios ||--o{ series : delimita
    indicadores ||--o{ series : describe
    unidades ||--o{ series : mide
    series ||--o{ observaciones : contiene
    ediciones ||--o{ observaciones : versiona
    archivos ||--o{ observaciones : acredita
    archivos ||--o| documentos : conserva
    documentos ||--o{ fragmentos : divide
    fragmentos ||--o{ fragmentos_vectores : vectoriza
    indices_vectoriales ||--o{ fragmentos_vectores : asigna
```

## Semántica económica obligatoria

Un indicador conceptual no basta para decidir que dos valores son comparables.
Una serie fija unidad, escala, frecuencia, ajuste, metodología y dimensiones como
sexo, edad, sector institucional o valoración. La clave de dimensiones será JSON
canónico ordenado generado por código, nunca por el LLM. No se concatenarán sin
revisión las series de distintas instituciones o las revisiones de una misma serie.

- PIB nominal y real pertenecen a conceptos/series distintos. Dólares corrientes,
  dólares constantes, moneda local y dólares PPA no son intercambiables.
- El año base de precios y el año de referencia PPA son campos distintos. MPD usa
  referencias que no coinciden con las de WDI; no se empalmarán automáticamente.
- `porcentaje`, `puntos_porcentuales` y `ratio` son magnitudes diferentes. En JST,
  `debtgdp` es una razón: no se etiquetará como porcentaje sin conversión documentada.
- La escala decimal representa unidades, miles o millones; no se pierde el valor
  original. Una tasa mensual interanual no es inflación media anual. Un PIB trimestral
  SAAR no es un PIB anual ni debe sumarse directamente con otros trimestres.
- Las áreas de composición cambiante (UE/zona euro) requieren código original y
  membresía vigente. No se suman países y sus agregados, ni se promedian tasas sin
  ponderaciones y denominador explícitos. Las fronteras históricas deben documentarse.
- `observado`, `estimado`, `reconstruccion_historica`, `prevision`, `provisional`,
  `ausente` y `no_clasificado` se conservan explícitamente. A falta de metadatos,
  se usará `no_clasificado`, nunca `observado` por defecto.
- Para WEO, `projection-year` delimita previsiones de la edición; los valores
  anteriores también pueden ser estimaciones. El año 2026 no se considera cerrado.

## Precisión, faltantes y procedencia

`valor_decimal` guarda decimal canónico como TEXT. La ingesta implementada permite
validarlo con `Decimal`, rechazar NaN/infinito y conservar `valor_original` y flags.
Así no se pierden dígitos por el almacenamiento REAL de SQLite. No se admite ejecutar `SUM(valor_decimal)` o
`CAST(... AS REAL)` como cálculo exacto: los cálculos usarán Decimal o una política
numérica documentada y probada. `NULL` es ausencia; `"0"` sigue siendo un valor.

Cada observación referencia un archivo y un localizador JSON: hoja/fila/columna,
fila CSV, o clave completa del JSON original. Cada documento conserva su original;
sus fragmentos referenciarán página y offsets o líneas del TXT derivado. Las
referencias HTML conservarán también la URL y el hash del HTML original y la versión
del extractor. Las fuentes múltiples no se resuelven eligiendo silenciosamente una.

La tabla de archivos deduplica contenidos por hash. `archivos_procedencias` conserva
las rutas y fuentes de un mismo metadato distribuido en varios ZIP. Los derivados
TXT/JSON con nombre reutilizable tienen copia inmutable por hash, sin reemplazar
la evidencia de una edición anterior. No se crean observaciones duplicadas.
La política de archivos/ediciones será inmutable una vez usados como evidencia;
se generarán nuevas ediciones en lugar de cambiar la fuente de una fila existente.

## Restricciones y comprobaciones

El DDL activa claves foráneas, usa tablas STRICT, restricciones CHECK e índices de
unicidad. Dos triggers verifican que serie, edición y archivo de una observación
proceden de la misma fuente. FTS5 conserva el índice al insertar, actualizar y borrar.
La configuración del índice vectorial evita identificar un vector con un fragmento
que haya cambiado de texto. La sincronización física SQLite/FAISS se implementará
posteriormente con manifiesto y publicación atómica de versiones.

Las pruebas verifican ejecución íntegra del DDL, referencias inválidas, unicidad,
incompatibilidad de fuentes, ceros frente a ausencias, preservación de precisión
decimal y actualización/borrado de FTS5, además de revisiones, interrupciones,
reactivación y cálculos. La validación real contrasta celdas originales, integridad,
referencias y tokens. No se realizan conversiones económicas automáticas.

La futura aplicación consultará exclusivamente la copia local, con consultas
parametrizadas y permisos de solo lectura para recuperación. El esquema no autoriza
SQL arbitrario del LLM ni acceso a las APIs de adquisición desde el backend.

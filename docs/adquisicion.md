# Adquisición real: estado verificado

Estado calculado el 2026-12-05T18:05:07.401605+00:00. Adquisición previa exclusivamente: sin carga SQLite, embeddings, FAISS, motor RAG ni interfaz.

## Magnitudes y disponibilidad

| Medida | Resultado |
|---|---:|
| Recursos iniciales | 85 |
| Nuevos respecto a esa fase | 318 |
| Descargas HTTP válidas acumuladas | 403 |
| Candidatos / fallidos | 450 / 47 |
| Obras históricas independientes conservadas | 205 |
| Obras con texto utilizable según controles actuales | 197 |
| Documentos metodológicos adicionales | 5 |
| Páginas PDF totales, incluidos métodos y escaneos | 28946 |
| Páginas PDF de obras históricas | 28339 |
| Páginas con ≥150 caracteres en obras aptas | 25565 |
| Archivos físicos / SHA-256 distintos | 745 / 655 |
| Bytes activos | 1,328,133,989 |

Una descarga es un recurso HTTP: puede ser una tabla, metadatos, un artículo HTML o un libro completo. Sus miembros ZIP, TXT derivados y capítulos no son recursos ni obras independientes adicionales. Una descarga conservada tampoco es automáticamente evidencia disponible para RAG.

Las páginas aprovechables se estiman por extracción de texto y controles manuales documentados; no certifican orden de lectura, transcripción de tablas o fidelidad factual de cada página. Los artículos HTML/TXT no reciben páginas PDF ficticias.

## Tipos y formatos

{'documental': 205, 'cuantitativa': 164, 'documental_metodologica': 5, 'metadatos': 29}

| Formato | Archivos físicos |
|---|---:|
| CSV | 333 |
| DTA | 1 |
| HTML | 68 |
| JSON | 36 |
| PDF | 141 |
| RAR | 1 |
| TXT | 69 |
| XLSX | 5 |
| ZIP | 91 |

## Cobertura cuantitativa realmente medida

| Proveedor | Conjuntos | Territorios/códigos | Variables nativas | Rango |
|---|---:|---:|---:|---|
| boe | 1 | 1 | 82 | 1900–2016 |
| ecb | 8 | 1 | 8 | 1999–2026 |
| etd | 2 | 51 | 75 | 1950–2018 |
| eurostat | 5 | 50 | 5 | 1975–2025 |
| fred | 6 | 1 | 6 | 1929–2026 |
| gmd | 1 | 239 | 77 | 1900–2031 |
| hfs | 1 | 162 | 2932 | 1900–2014 |
| ilo | 14 | 7 | 3 | 1947–2025 |
| imf | 11 | 229 | 11 | 1900–2031 |
| ine | 1 | 20 | 21 | 2002–2026 |
| jst | 1 | 18 | 53 | 1900–2020 |
| mpd | 1 | 169 | 2 | 1900–2022 |
| ocde | 1 | 5 | 1 | 1956–2025 |
| owid | 13 | 326 | 13 | 1900–2025 |
| wb | 91 | 265 | 91 | 1960–2025 |
| wid | 7 | 7 | 4 | 1900–2025 |

No sumar países, variables ni celdas entre fuentes. HFS cuenta variantes históricas de series, INE estratos, ETD variable × sector y BoE columnas de A1. GMD excluye identificadores, flags y tres dummies de crisis; conserva las banderas de previsión como metadatos. Los rangos no garantizan continuidad; GMD/WEO incluyen proyecciones hasta 2031. WID audita cuatro códigos y conserva percentil/edad/población.

Hay más de 100 códigos económicos nativos con datos (91 WDI y 77 GMD en el primer cierre de ampliación, entre otros), pero no se afirma que sean más de 100 conceptos económicos independientes tras armonizar. Esa correspondencia todavía está pendiente.

OWID incluye una serie de pobreza con umbral histórico de 1,90 dólares: no es el umbral vigente ni permite una comparación automática con otras bases de precios. En energía, nombres idénticos de columnas de gráficos diferentes se conservan con identificador de recurso para distinguir totales, valores por habitante, producción y precios.

## Calidad documental y deduplicación

Obras sin texto suficiente o excluidas manualmente: `adb_ado_1998`, `aehn_aehn_wp_67ii`, `cepal_014d8619`, `cepal_664d182d`, `cepal_68bfc732`, `cepal_a84e8d95`, `cepal_e553f566`, `hfs_hiperinflacion`.

Duplicados documentales exactos: 0; por texto normalizado: 0; alertas de similitud con umbral actual: 0.

Las huellas bottom-k de secuencias de ocho palabras solo proponen revisión de repetición; no son embeddings ni prueba de ausencia de duplicados sustanciales. Los informes de distintos años se consideran ediciones independientes. Los metadatos repetidos que cada ZIP WDI incluye se conservan por fidelidad al original y se excluyen del conteo de obras; no deben generar fragmentos duplicados en la fase posterior.

WDR 2020 conserva un error de extracción en su página PDF 77 (límite de pypdf). Esa página no será evidencia textual hasta resolverlo. Los avisos y páginas de bajo texto están en el manifiesto y en calidad_corpus.json.

## Fallos vigentes

| Recurso | HTTP | Motivo |
|---|---:|---|
| `bde_cuentas` | — | Respuesta HTML inesperada; no se guarda como datos |
| `bis_japon` | 404 | Fallo HTTP/TLS/conexión; revisar origen sin eludir restricciones |
| `bis_ws_cbpol` | 404 | Fallo HTTP/TLS/conexión; revisar origen sin eludir restricciones |
| `bis_ws_dsr` | 404 | Fallo HTTP/TLS/conexión; revisar origen sin eludir restricciones |
| `bis_ws_long_cpi` | 404 | Fallo HTTP/TLS/conexión; revisar origen sin eludir restricciones |
| `boj_politica_entreguerras` | — | PDF cifrado: requiere revisión manual |
| `cepal_b3e149b0` | — | Tamaño declarado supera límite: no se descarga el archivo |
| `ecb_anual_2000` | — | PDF cifrado: requiere revisión manual |
| `ilo_chn_sdg_0831_sex_eco_rt` | — | CSV sin tabla útil |
| `ilo_chn_sdg_0851_sex_ocu_nb` | — | CSV sin tabla útil |
| `ilo_ind_sdg_0831_sex_eco_rt` | 429 | Cuota de origen: detener y reintentar en otra ejecución |
| `ilo_ind_sdg_0851_sex_ocu_nb` | 429 | Cuota de origen: detener y reintentar en otra ejecución |
| `ilo_jpn_sdg_0831_sex_eco_rt` | — | CSV sin tabla útil |
| `ilo_jpn_sdg_0851_sex_ocu_nb` | — | CSV sin tabla útil |
| `ilo_usa_sdg_0831_sex_eco_rt` | — | CSV sin tabla útil |
| `imf_china_2018` | 403 | Fallo HTTP/TLS/conexión; revisar origen sin eludir restricciones |
| `imf_weo_2026` | 403 | Fallo HTTP/TLS/conexión; revisar origen sin eludir restricciones |
| `jhu_china_inflacion` | 403 | Fallo HTTP/TLS/conexión; revisar origen sin eludir restricciones |
| `owid_gini_coefficient` | 404 | Fallo HTTP/TLS/conexión; revisar origen sin eludir restricciones |
| `owid_gini_coefficient_meta` | 404 | Fallo HTTP/TLS/conexión; revisar origen sin eludir restricciones |
| `owid_natural_gas_prices` | — | Contrato de columnas inesperado para la fuente |
| `parlamento_euro25` | 403 | Fallo HTTP/TLS/conexión; revisar origen sin eludir restricciones |
| `rbi_historia_vol1_cap01` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap02` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap03` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap04` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap05` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap06` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap07` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap08` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap10` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap11` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap12` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap13` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap14` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap15` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap16` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap17` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap18` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap19` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap20` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap21` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap22` | — | Respuesta HTML inesperada; no se guarda como datos |
| `rbi_historia_vol1_cap23` | — | Respuesta HTML inesperada; no se guarda como datos |
| `waseda_historia_boj` | 403 | Fallo HTTP/TLS/conexión; revisar origen sin eludir restricciones |
| `wb_en_atm_co2e_pc` | — | Estructura corrupta o incompleta |
| `wb_gc_bal_cash_gd_zs` | — | Estructura corrupta o incompleta |

No se eluden 403, controles de acceso o cifrado, ni se reintentan inmediatamente los 429. Una ruta alternativa tiene que ser una versión pública legítima del editor. NBER directo devolvió 403; sigue disponible una serie histórica NBER distribuida por FRED, no la base completa. AfDB estuvo bloqueado en la primera investigación; los informes africanos incorporados pertenecen a AEHN, UNCTAD y otras instituciones, no se atribuyen a AfDB.

## Reproducir la adquisición y las auditorías

Desde la raíz del proyecto con el entorno existente:

```powershell
.\.venv\Scripts\python.exe -B scripts\adquirir_fuentes.py
.\.venv\Scripts\python.exe -B scripts\adquirir_fuentes.py --descargar --lote NOMBRE --procesos 2
.\.venv\Scripts\python.exe -B scripts\auditar_calidad.py
.\.venv\Scripts\python.exe -B scripts\auditar_fuentes.py
.\.venv\Scripts\python.exe -B scripts\matriz_cobertura.py
.\.venv\Scripts\python.exe -B scripts\resumir_adquisicion.py
```

Ejecutar una sola adquisición CLI a la vez: el padre guarda el manifiesto por recurso finalizado. Dentro de ella se permiten 1–3 procesos aislados, sin compartir lectores PDF. Las auditorías que escriben el manifiesto deben ejecutarse después. `--ids` limita la selección y `--actualizar` conserva versiones anteriores por hash. Sin `--descargar` no hay red.

Los originales quedan en `data/raw/<institucion>/<tipo>/<id>/<sha_prefijo>/`. ZIP se valida por CRC/rutas/límites; ETD RAR se conserva y solo se lee a stdout el miembro DTA aprobado mediante bsdtar local: nunca se ejecutan scripts .do. Las respuestas disfrazadas de HTML y descargas >100 MiB se rechazan. Los originales no se sobrescriben.

## Procedencia, permisos y seguridad

El catálogo contiene URLs editoriales/de descarga, condiciones de uso y metodología; el manifiesto añade fechas, estado, tamaño, SHA-256, validaciones y derivados. Los registros de descubrimiento documentan selecciones en índices institucionales. Se conservan formatos nativos y diccionarios; las unidades y clasificaciones deben comprobarse antes de la carga relacional.

Acceso gratuito no equivale a permiso de redistribución. GMD permite estudio académico sin asumir autorización de rehosting; WID no se etiqueta con una licencia CC general no comprobada; OWID exige atender al proveedor original. Toda publicación de originales está deshabilitada. GitHub solo recibe código propio, catálogo, manifiesto y estadísticas, nunca documentos, tablas originales ni texto completo. `.env`, copias, entornos, modelos, cachés y datos están excluidos.

## Contexto, ampliación y carencias

Consultar [ampliación y criterios](ampliacion_corpus.md), [matriz histórica/geográfica/temática](matriz_cobertura.md), el cruce región × tema × periodo del JSON, [calidad documental](calidad_corpus.json) y [cobertura numérica](cobertura_fuentes.json). La fase inicial de 85 recursos se conserva en `historico/`.

El corpus todavía no garantiza responder cualquier pregunta entre 1900 y 2026. La posterior aplicación deberá abstenerse sin evidencia local suficiente y no buscar en la web. El único LLM continúa siendo `openai/gpt-oss-120b`. La evaluación extensa se mantiene para la aplicación final; aquí se prueban formatos, integridad y contratos de adquisición.

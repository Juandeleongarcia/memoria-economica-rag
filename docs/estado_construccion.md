# Construcción económica y documental: registro de continuidad

Inicio: 05/12/2026, desde `a515b26`. Corpus conservado: 443 recursos descargados.

## Alcance autorizado

SQLite persistente, lectores tabulares, normalización conservadora, documentos y
fragmentos con trazabilidad, consultas deterministas y actualización incremental.
Sin nuevas fuentes económicas, embeddings, FAISS, orquestación RAG ni frontend.
Los datos simulados del ZIP docente quedan fuera de la ingesta.

## Bloques de trabajo y aceptación

1. **Fundamentos y esquema:** conservar el esquema previo, ampliarlo mediante una
   migración y validar identidades, claves, revisiones y estados de procesamiento.
2. **Datos económicos:** cargar todos los perfiles locales útiles por lotes, con
   Decimal, unidades y códigos originales; poner en cuarentena lo no verificable.
3. **Documentos:** reutilizar OCR revisado, conservar páginas y limpiar ruido;
   generar fragmentos medidos con el tokenizador E5, sin inferencia del modelo.
4. **Consulta y cálculo:** API Python parametrizada, selección explícita de fuentes,
   compatibilidad y referencias de cada operación; sin SQL libre generado por LLM.
5. **Validación y cierre:** integridad, contraste contra originales, segunda ejecución
   idempotente, cambios/eliminaciones/reanudación, métricas calculadas y GitHub.

## Decisiones iniciales

- Valor decimal como texto y aritmética Decimal; no CAST REAL para cálculos exactos.
- Códigos, unidades o estados ambiguos quedan marcados, sin equivalencias inventadas.
- Ediciones separadas y activación solo al completar el recurso. Checkpoint durable
  por lote; una interrupción conserva el estado anterior válido.
- Fuente de verdad SQLite; cambios documentales alimentan una cola para FAISS futuro.
- Tokenizador local fijado por revisión/hash; solo vocabulario, sin pesos ni embeddings.
- Los archivos originales y la base derivada permanecen privados y fuera de Git.

## Estado

Releídos el PDF oficial de cuatro páginas, la metodología y el código/README/datos
del ejemplo, directamente de los materiales intactos. Se mantienen los requisitos
de referencias, cálculos reproducibles, único LLM y abstención; los 75/15 términos
del ejemplo son una recomendación, no una obligación de chunking.

Primer checkpoint: `90c239b`, sincronizado con GitHub. Esquema versión 2 y lectores
económicos implementados; carga completa en curso, aún sin afirmar cobertura final.
Las primeras cargas reales de MPD/BM y las pruebas de edición/reanudación pasan
integridad y claves foráneas. Regresión ampliada a 47 pruebas locales superadas.

Segundo bloque: extracción documental con caché por página, OCR reutilizado,
fragmentador E5 por tokens reales y consultas/cálculos parametrizados implementados.
Pendiente ejecutar el corpus completo, contrastar muestras, medir y cerrar informes.

Incidencia del entorno de pruebas: Windows denegaba escrituras bajo el temporal
del sandbox. Ejecutar unittest con TMP/TEMP dentro de `.cache` resuelve el problema;
no requirió instalar paquetes ni alterar la integración de Groq.

Tercer bloque: 48 pruebas locales superadas; prueba documental real aislada con
594 páginas y 1.698 fragmentos (cuatro recursos, no corpus completo). Se añadieron
controles de reactivación/revocación de fuentes, líneas para HTML/TXT, datos
editoriales explícitos, metadatos compartidos e índices ajustados. El vocabulario
del tokenizador continúa siendo el único artefacto de E5 descargado.

Carga principal en curso: BoE 1.259.942 observaciones y GMD 1.163.694. Son cifras
medidas por recurso, todavía no el cierre global. La caché de páginas llegó al
último PDF; la preparación de fragmentos se ejecuta en paralelo con datos, sin
segundo escritor SQLite. El motor reanuda los lotes confirmados después de los
ajustes del lector. La activación de ediciones es atómica.

## Reanudación del 07/12/2026

No quedaban procesos Python activos. Se recuperaron 6.549.123 observaciones
almacenadas; WID España estaba en el cursor 380.000, con su edición inactiva.
No había ediciones incompletas activas. La carga completa reanuda esa entrada y
reutiliza las cachés, sin repetir fuentes ya terminadas.

Ya incorporados a la base principal: los 242 documentos, 78.411 fragmentos y la
edición corregida de MPD (39.650 observaciones). Sigue la carga restante de WID.
Pasan 51 pruebas locales. Se añade auditoría exhaustiva de tokens/hashes y una
repetición real instrumentada para comprobar IDs y ausencia de escrituras de
evidencia. Los resultados globales definitivos todavía están pendientes.

## Cierre de la carga: 07/12/2026

Los párrafos anteriores son checkpoints históricos, no el estado vigente. La
carga reanudada terminó correctamente: 171 recursos económicos útiles y 242
documentos incorporados. No quedan recursos descargados aptos pendientes de
integración. Se mantienen 29 recursos de metadatos y una fuente cuantitativa en
cuarentena (`wb_materias_primas_anual`), sin incorporar sus cifras.

### Resultados medidos

- 10.704.424 observaciones vigentes; 10.789.102 almacenadas incluyendo ediciones
  anteriores o interrumpidas inactivas. Las 84.678 adicionales no participan en
  las consultas vigentes. Ninguna edición incompleta está activa.
- 150.264 series con observaciones vigentes; 156.743 identidades de serie
  conservadas en total. 20.230 códigos originales contados por fuente, 9.399
  textos de código distintos y 9.275 identidades de indicador con datos. De estas,
  12 son conceptos armonizados explícitamente; el resto conserva su namespace.
- 527 entidades con datos: 200 países, 164 territorios, 139 áreas económicas,
  19 regiones, 4 entidades históricas y el agregado mundial. Las categorías y
  las correspondencias históricas no autorizan sumar entidades entre fuentes.
- 1.947.666 observaciones entre 1900 y 1959. Las fechas totales de las fuentes
  abarcan del año 1 a 2039, incluyendo proyecciones; no equivalen a cobertura
  completa ni a datos realizados para todos esos años.
- 236 obras históricas independientes, un capítulo identificado como parte de
  obra y cinco documentos metodológicos: 242 documentos en total.
- 31.597 páginas internas: 31.528 físicas de PDF y 69 virtuales de HTML/TXT.
  Se reutilizaron siete OCR aprobados y una extracción alternativa pdfminer.
- 78.411 fragmentos; entrada E5 completa de 127 a 443 tokens, media
  361,722 y mediana 367. Ninguno supera el límite configurado de 448 ni los
  512 del modelo. La cola contiene 78.411 altas para la futura fase vectorial;
  no se han generado vectores ni archivos FAISS.
- SQLite: 5.853.884.416 bytes (aproximadamente 5,45 GiB), esquema versión 5.

### Comprobaciones y continuidad

La construcción completa superó `integrity_check` y claves foráneas. La repetición
real de la actualización tardó 186,225 segundos, conservó todos los IDs ordenados
y no afectó ninguna fila de evidencia: observaciones, documentos, páginas,
fragmentos ni cola de cambios. Las 53 pruebas de regresión pasan, sin omisiones,
y `pip check` no encuentra incompatibilidades. Los cambios, bajas, restauraciones,
revisiones y checkpoints se prueban en bases temporales separadas del corpus real.

El informe exhaustivo adicional de originales, tokens y offsets terminó sin
fallos en 1.605,991 segundos (26,77 minutos). `integrity_check` devuelve `ok`;
no hay errores de claves foráneas, duplicados naturales, referencias inválidas,
procedencias incompatibles, ediciones incompletas activas ni cifras de cuarentena.
Los 809 archivos del manifiesto coinciden con sus hashes. Las 42 celdas muestreadas
en los distintos perfiles coinciden mediante comparación Decimal exacta con
sus originales. No equivale a revisar manualmente los millones de celdas.

Se retokenizaron los 78.411 fragmentos y se comprobaron sus hashes, la entrada E5
completa y la deduplicación dentro de cada documento, sin errores. La unión de
referencias por offsets cubre el texto de las 30.689 páginas útiles, sin huecos
de letras o cifras; tampoco aparecen archivos raw sin registrar. Las páginas
ruidosas, vacías y excluidas conservan su estado, sin fingir extracción correcta.

Estos controles quedan en `validacion_sqlite.json`. La cobertura real y sus límites se encuentran
en `cobertura_sqlite.json` y `cobertura_sqlite.md`; la antigua matriz corresponde
al inventario de adquisición, no a hechos garantizados para cualquier pregunta.

### Límites conservados

- No se inventan flags: 10.566.811 valores permanecen `no_clasificado`, 82.650
  `estimado`, 568 `observado`, 83 `provisional` y 54.312 `prevision`. La metodología
  puede describir reconstrucciones aunque falte una clasificación por celda.
- Las cifras documentales y de OCR no se usan en cálculos. Se registran una
  página con error de parser (WDR 2020, física 77) y una exclusión revisada
  (CEPAL 014d8619, física 592), además de páginas vacías o ruidosas.
- Solo dos fechas de publicación se han podido identificar con el contrato
  conservador actual; 240 permanecen sin confirmar. Títulos, alcance histórico,
  copyright y metadatos técnicos no se confunden con fechas verificadas.
- Las unidades/cabeceras complejas de BoE y Banco de España requieren revisión
  explícita antes de habilitar sus cálculos. Se conservan sus datos y localizadores.
- La cobertura es desigual; la evaluación conversacional, embeddings, FAISS,
  orquestación RAG e interfaz siguen pendientes y fuera de esta fase.

Checkpoint `5dd7073` sincronizado con el repositorio privado: carga completada,
pruebas, ejemplos e idempotencia. Los originales, SQLite, cachés, textos íntegros,
vocabulario y credenciales siguen excluidos de Git. No se descargaron nuevas
fuentes ni pesos, no se consultó Groq y continúa fijado `openai/gpt-oss-120b`.

### Operación posterior

Desde la raíz, `scripts/procesar_corpus.py` actualiza y reanuda sin red;
`--reconstruir` prepara una base temporal y respalda la anterior. La actualización
ordinaria verifica quick_check/FK; `--integridad-completa` o `scripts/validar_base.py`
comprueban además todos los índices. `scripts/verificar_idempotencia.py` repite
la carga real; `scripts/cobertura_sqlite.py` actualiza la matriz medida, y
`scripts/ejemplos_consultas.py` reproduce los doce ejemplos locales. Todos se
ejecutan con `.venv/Scripts/python.exe`; los comandos completos y las condiciones
de reconstrucción están en `construccion_sqlite.md`.

Una fuente futura debe incorporarse primero al catálogo/manifiesto independiente,
con formato, licencia, hash y edición revisados. El procesamiento detecta altas,
cambios de contenido/configuración y bajas, conserva identidades estables de lo
invariable y registra las sustituciones documentales para la futura sincronización
vectorial. Una edición interrumpida permanece inactiva hasta terminar. No se
adquieren ni admiten archivos sueltos desconocidos durante una consulta.

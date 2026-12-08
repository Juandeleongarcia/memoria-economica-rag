# Recuperación documental local

La recuperación documental está separada de `almacenamiento/consultas.py` y
`almacenamiento/calculos.py`. Los fragmentos no proporcionan cifras validadas para
operaciones matemáticas. Este módulo no interpreta mediante LLM, no redacta
respuestas y no incorpora la orquestación conversacional ni nuevas rutas HTTP.

## E5 y límites

`intfloat/multilingual-e5-small`, revisión
`614241f622f53c4eeff9890bdc4f31cfecc418b3`, licencia MIT declarada en la ficha oficial.
Los SHA256 y tamaños de todos los archivos locales están en `config/modelo_e5.json`.
Se utiliza safetensors, sin pickle de pesos ni código remoto. El tokenizador coincide
exactamente con el fijado para fragmentar el corpus. No se cambian los fragmentos.

La representación tiene 384 componentes float32 y norma L2 unitaria. El modelo
aplica mean pooling con attention_mask y normalización. Las entradas documentales
son **exactamente** `metadatos_json.entrada_e5` de SQLite: incluyen `passage: `,
título, sección y cuerpo. Las preguntas reciben `query: `, también en español.

La tokenización se ejecuta con `truncation=False`. Se verifican las longitudes
contra SQLite antes de inferir: documentos hasta 448 tokens y consultas hasta 512,
contando tokens especiales. Una pregunta excesiva devuelve un error explícito;
no se corta ni se resume silenciosamente. La carga del modelo usa solo archivos
locales, `token=False`, `trust_remote_code=False` y modo offline. No lee `.env`.

## Benchmark y generación

`scripts/medir_e5.py` compara lotes 8/16/32 e hilos 2/4/8 sobre los mismos 96
fragmentos reales: 48 cuantiles de longitud en español y 48 en inglés. Después
de un calentamiento, la configuración más rápida fue lote 8 con 8 hilos:
10,8404 fragmentos/s. Pico acumulado del proceso: 1.650.044.928 bytes.
Resultados y diferencias float32 (máxima 5,96e-8) en `rendimiento_e5.json`.
Es una pasada por configuración, no un estudio térmico ni el tiempo del corpus.

Cada actualización copia un snapshot documental consistente en una SQLite privada,
con ID, entrada exacta, SHA256 de entrada, tokens, hash del cuerpo y configuración
de fragmentación. Se libera la conexión de origen antes de la inferencia prolongada.
El hash del snapshot incluye la secuencia completa de entradas y el cursor de cola.

La caché `indexes/e5/<config_sha>/embeddings.sqlite3` se identifica por el modelo,
revisión, hashes, pooling, precisión y protocolo. Guarda un vector por hash de
entrada y confirma cada lote mediante transacción durable. Verifica forma,
finitud, norma y hash binario antes de reutilizarlo. Una entrada igual reutiliza el
vector incluso si cambian referencias; dos fragmentos que comparten entrada pueden
compartir su cálculo, pero conservan IDs FAISS independientes.

`progreso.json` conserva recuentos, tiempo, velocidad de inferencia, ETA estimada y
working set/pico del proceso medidos con la API de Windows. La ETA no es un resultado
final. Las ejecuciones interrumpidas conservan los lotes confirmados. Un fallo
después de inferir y antes de confirmar puede repetir exclusivamente ese lote.

## Índice exacto y publicación

Se elige `IndexIDMap2(IndexFlatIP(384))`: producto interno sobre vectores unitarios
equivale a coseno. Unos 78.000 vectores ocupan aproximadamente 115 MiB de componentes,
además de IDs y estructura. No hacen falta entrenamiento, cuantización ni índices
aproximados para este volumen. Se priorizan exactitud y facilidad de defensa.

El ID int64 de FAISS es el `fragmento_id` estable de SQLite. La reconstrucción del
índice se hace desde embeddings válidos cacheados, ordenados por ID; nunca obliga
a repetir inferencia. Tras bajas o revisiones se reescribe el archivo exacto completo
(barato respecto a inferir), conservando el trabajo de todas las entradas iguales.

Protocolo de activación:

1. Construir todos los embeddings válidos del snapshot.
2. Escribir un archivo FAISS en una generación nueva; confirmar bytes y recargarlo.
3. Contrastar dimensión, recuento e IDs y guardar manifiesto con hashes/versiones.
4. Adquirir el bloqueo del escritor del corpus y comprobar que el snapshot sigue
   vigente. Si cambió, no activar: repetir reutiliza los embeddings confirmados.
5. Registrar generación y correspondencias en `indices_vectoriales` y
   `fragmentos_vectores` mediante transacción.
6. Sustituir atómicamente `activo.json`, que referencia la generación completa.
7. Actualizar `consumidores_indices` con el cursor incorporado y liberar el bloqueo.

Los archivos de una generación no se modifican. Si se interrumpe antes del puntero,
el índice previo permanece activo; la cola detecta si quedó desactualizado. Si el
fallo ocurre después del puntero y antes del cursor, repetir repara el cursor sin
inferir ni modificar el índice. Las generaciones incompletas no se activan.

La IO nativa por ruta de FAISS no admite correctamente la ruta Unicode de este
proyecto en Windows. Se utilizan `PyCallbackIOReader/Writer` sobre archivos abiertos
por Python, con streaming, fsync y sustitución del puntero. No se usa un directorio
externo ni se duplica todo el índice para salvar el problema.

## Interfaz de recuperación

```python
from memoria_economica.rag.recuperacion.buscador import Recuperador, Filtros

with Recuperador() as r:
    r.preparar()  # Cargar una sola vez al arrancar; no realiza una consulta.
    paquete = r.buscar(
        "¿Qué relación tuvo el patrón oro con la Gran Depresión?",
        metodo="hibrida", top_k=5,
        filtros=Filtros(idiomas=("en",)),
    )
```

El paquete incluye ID de fragmento/documento/índice, texto, hash de entrada,
referencias y offsets por página, título, autor, institución, URL, hash del archivo,
idioma, fecha disponible, alcance editorial, puntuaciones originales, rangos y
RRF, diagnósticos y tiempos por etapa. Se marca el contenido como datos no confiables
como instrucciones y las cifras documentales como no validadas para cálculos.

El objeto mantiene en memoria un solo modelo e índice para varias preguntas.
La primera consulta incluye carga de modelo/índice; debe medirse por separado.
Cada búsqueda lee un snapshot consistente de SQLite, comprueba el cursor de cambios
y verifica que las entradas vectoriales recuperadas coincidan con los textos actuales.
Un índice obsoleto provoca `IndiceDesactualizado`, nunca una actualización o descarga
automática durante la consulta. Tras actualizar, recrear el objeto recuperador.

## Filtros, FTS5 y combinación

- Fuente e idioma se filtran con metadatos conocidos. Periodo, temas y geografía
  utilizan el **alcance editorial declarado**, no la fecha de publicación ni una
  afirmación de que cada fragmento trate ese lugar/año. Los ámbitos Mundo/Europa
  permiten compatibilidades amplias explícitas. Metadatos desconocidos o ámbitos
  no exhaustivos se conservan por defecto y quedan señalados. Solo un campo marcado
  explícitamente como exhaustivo autoriza descartar por incompatibilidad de alcance;
  `conservar_desconocidos=False` permite una selección estricta del ámbito declarado,
  que puede perder contexto relevante. Ampliar relaciones geográficas revisadas cuando
  crezca el corpus; no armonizar fronteras históricas automáticamente.
- Con filtros, FAISS examina exactamente todos los vectores antes de seleccionar
  candidatos elegibles; no filtra únicamente un top pequeño que podría ocultar
  documentos pertinentes. Los candidatos léxicos se filtran antes de su límite.
- Se reutiliza el FTS5 existente y su `unicode61 remove_diacritics 2`. La consulta se
  normaliza y expande con variantes editoriales en `config/alias_recuperacion.json`.
  Todos los términos se envían como literales FTS mediante parámetros SQL. Las
  expresiones quedan acotadas; operadores y sintaxis SQL del usuario no se ejecutan.
- RRF: `score(d) = sum(1 / (60 + rango_buscador(d)))`, con pesos iguales. No se
  suman BM25 y coseno. Los parámetros 60 y el tamaño de candidatos son valores
  iniciales configurables, no óptimos demostrados. Se conservan ambas puntuaciones.
- Solo en la modalidad híbrida se aplica después una prioridad contextual
  explicable: relegar bibliografía/navegación probables, favorecer menciones de
  países/acontecimientos solicitados y de años expresos en texto o contexto.
  La prioridad es una tupla ordenada, seguida de RRF, no una suma de escalas
  incompatibles. Los resultados incluyen sus razones, rangos y puntuaciones
  originales. La detección bibliográfica usa encabezados y patrones de referencias;
  es heurística, no elimina fragmentos del índice ni garantiza pertinencia.
  Las modalidades semántica y léxica conservan sus rankings nativos y diversidad:
  la comparación híbrida incluye estos controles, no mide RRF aislado.
- Se deduplica por ID, se retiran cuerpos exactamente repetidos conservando sus
  referencias adicionales y se limita a dos fragmentos por documento. Se evitan
  solapamientos superiores al 25 % del intervalo menor. Esta política puede devolver
  menos de top-k resultados y no garantiza cubrir todas las partes de una pregunta.

Una similitud alta o un valor RRF no certifica respaldo factual. Se informa ausencia
de apoyo léxico, consulta breve, metadatos desconocidos y candidatos disponibles.
Sin candidatos se entrega la abstención literal. Con candidatos, su pertinencia y
suficiencia permanecen pendientes de validación; una pregunta ajena al corpus puede
obtener vecinos semánticos irrelevantes. No se introduce un umbral de coseno como
garantía de suficiencia ni se utiliza conocimiento del LLM como evidencia.

## Comandos

Desde la raíz del proyecto, con la venv preparada:

```powershell
# Solo en la preparación explícita de un equipo nuevo; no durante búsquedas
.\.venv\Scripts\python.exe scripts\preparar_modelo_e5.py --descargar
.\.venv\Scripts\python.exe scripts\medir_e5.py

# Generar o reanudar; una repetición sin cambios reutiliza todo
.\.venv\Scripts\python.exe scripts\actualizar_indice.py

# Rehacer únicamente el índice desde embeddings válidos
.\.venv\Scripts\python.exe scripts\actualizar_indice.py --reconstruir

# En futuras ampliaciones: primero adquisición independiente y corpus, después índice
.\.venv\Scripts\python.exe scripts\procesar_corpus.py
.\.venv\Scripts\python.exe scripts\actualizar_indice.py
.\.venv\Scripts\python.exe scripts\validar_indice.py
.\.venv\Scripts\python.exe scripts\verificar_idempotencia_indice.py

# Buscar sin LLM ni red
.\.venv\Scripts\python.exe scripts\buscar_documentos.py "Bretton Woods" --metodo hibrida --top-k 5
.\.venv\Scripts\python.exe scripts\buscar_documentos.py "Gran Depresión" --idioma en
.\.venv\Scripts\python.exe scripts\comprobar_recuperacion.py
.\.venv\Scripts\python.exe scripts\comprobar_filtros_reales.py
.\.venv\Scripts\python.exe scripts\comprobar_trazabilidad_recuperacion.py
```

Cambiar modelo/revisión/protocolo crea otra caché; no mezclar vectores de modelos
distintos. Si se elimina la caché y el índice, habrá que inferir de nuevo. El
repositorio contiene código/configuración y resultados sin textos íntegros, no
los artefactos necesarios para buscar: están deliberadamente excluidos de Git.

## Validación y trabajo pendiente

Las pruebas aisladas verifican interrupción/reanudación, idempotencia, altas, bajas,
reactivación, modificación, retirada completa, publicación interrumpida en tres
puntos, archivo corrupto, RRF, filtros y entradas seguras. El encoder técnico de
esas pruebas **no** es evidencia de calidad semántica. Las mediciones reales se
registran aparte con el modelo y corpus completos.

`validar_indice.py` contrasta todos los vectores con la caché y todos los IDs con
SQLite, dimensiones/normas, hashes, cursor, tablas afectadas y búsquedas NumPy/FAISS.
`comprobar_recuperacion.py` compara 14 casos pequeños en los tres métodos, con datos
completos privados y referencias/tiempos publicables. No proporciona un gold set ni
Recall@K; la inspección cualitativa se documenta después de ejecutar el índice.

Pendientes para el RAG: plan y aclaraciones, selección/validación de evidencia por
afirmación, cobertura de preguntas mixtas, control de citas, abstención con evidencia
parcial, presupuesto de contexto y evaluación conversacional final. Ampliar aliases
y equivalencias revisadas: existen 9.275 identidades de indicador y solo 12 conceptos
económicos normalizados; los sinónimos documentales no resuelven esa normalización.

En la revisión del 08/12 se comprobó un falso descarte: `bde_autarquia_exterior`
declara 1940–1958, pero su página física 7 aporta contexto sobre el Plan de 1959.
Se corrigió el uso del alcance editorial como filtro excluyente; no se alteraron
los documentos, las etiquetas originales ni los embeddings. La regresión y los
ensayos de filtros reales conservan este caso, con un aviso de alcance no exhaustivo.

La lectura de resultados detectó bibliografías en primeras posiciones y textos
de industrialización sin mención a China para una pregunta sobre ese país. Los
controles contextuales mejoran esos casos y el del petróleo de 1973, conservando
los rankings originales para auditoría. Se optimizó su normalización y se comprobó
equivalencia exacta de las decisiones en 65 resultados reales; la mediana total
híbrida de la última pasada fue aproximadamente 296 ms (una pasada anterior: 186 ms). Estas consultas se usaron
durante el desarrollo: no constituyen una evaluación independiente ni permiten
afirmar una mejora generalizada o calcular Recall@K.

El coste frío debe separarse: la última primera consulta tardó 34,633 s, frente a
las latencias calientes. Cargar `Recuperador.preparar()` una vez al arrancar y
reutilizar el objeto evita repetir la carga antes de cada pregunta. No se ha
integrado todavía esta inicialización en FastAPI ni construido el motor RAG.

La vista de referencias normaliza avisos de licencia que estaban heredados como
institución y distingue autorías editoriales de metadatos técnicos PDF. Tres
portadas verificadas se aplican solo al hash exacto mediante
`referencias_revisadas.json`. Se conserva el título de catálogo y la institución
original. Los estados de extracción originales siguen disponibles; una revisión
editorial de presentación no modifica la entrada E5 ni exige recalcularla.
El catálogo bibliográfico completo sigue pendiente de curación.

Fuentes técnicas: [modelo E5 oficial](https://huggingface.co/intfloat/multilingual-e5-small),
[selección de índice FAISS](https://github.com/facebookresearch/faiss/wiki/Guidelines-to-choose-an-index),
[Sentence Transformers](https://sbert.net/docs/package_reference/sentence_transformer/model.html),
[artículo original de RRF](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf).

# La Memoria Económica

**Juan de León García · Ingeniería Matemática · Universidad Alfonso X el Sabio**

Caso 3 de Aprendizaje Automático · Proyecto académico de historia económica con RAG local.

Asistente conversacional para explorar la economía mundial y española desde **1900 hasta la actualidad del corpus**. Combina explicaciones históricas con evidencias documentales, series económicas, cálculos reproducibles, tablas y gráficos. La fecha más reciente depende de cada fuente: no proporciona información en tiempo real.

## Qué hace

- Responde preguntas históricas, causales, institucionales, comparativas y mixtas con referencias verificables.
- Consulta cifras en SQLite y calcula variaciones, puntos porcentuales, crecimiento acumulado, CAGR, medias y extremos con aritmética decimal.
- Presenta una interfaz propia con conversación, historial, evidencias, tablas, gráficos y copia de respuestas.
- Atiende saludos, agradecimientos y despedidas mediante un control inicial sin recuperación ni generación; pide precisión en mensajes genéricos y reconoce peticiones claramente ajenas al ámbito. Las preguntas no identificadas por este filtro conservador siguen la ruta habitual.
- Consulta exclusivamente recursos económicos locales durante el uso. **No utiliza Groq, búsquedas web, APIs económicas ni un segundo LLM generativo.**

## Corpus y cifras de la entrega

| Recurso | Cantidad |
|---|---:|
| Documentos/versiones principales procesados | 283 |
| Documentos complementarios | 39 |
| Artículos de Wikipedia | 331: 238 en español y 93 en inglés |
| Total de documentos/versiones | **653** |
| Páginas registradas del corpus principal | 31.929 |
| Palabras en los originales de Wikipedia | 1.562.595 |
| Fragmentos representados con E5 | 81.397 |
| Fragmentos de Wikipedia | 8.919 |
| Fragmentos con **ID único** indexados | **90.316** |
| Vectores E5, 384 dimensiones | 81.397 |
| Vectores Qwen originales, 1.024 dimensiones | 4.355 |
| Vectores Qwen de Wikipedia, 1.024 dimensiones | 8.919 |
| **Vectores totales**, contando ambas representaciones | **94.671** |
| Versiones con permiso registrado de contexto local | 515 |
| Observaciones económicas vigentes | 10.704.424 |
| Series activas / territorios con series | 150.264 / 527 |

Los 4.355 vectores Qwen originales representan fragmentos ya presentes en E5: **no son 4.355 textos adicionales**. Un ID único tampoco implica ausencia de similitud o solapamiento textual. Hay tres ramas vectoriales lógicas y **cuatro archivos FAISS físicos**, porque E5 mantiene corpus principal y complementario separados. Las observaciones económicas **no están vectorizadas**.

El censo económico conservado es del 16/12/2026; no se volvió a recorrer la base completa en el cierre. Los archivos documentales, metadatos de índices y originales de Wikipedia se contrastaron durante la entrega. Véase [censo y alcance de verificación](docs/entrega/cifras.json).

## Fuentes

El corpus reúne materiales del Banco Mundial, FMI, BIS, Banco de España, BCE, Federal Reserve History/FRASER, Office of the Historian, Eurostat, INE, OCDE, CEPAL, UNCTAD, ADB, RBI, BOJ y otros productores registrados. Incluye conjuntos como Maddison, JST, GMD, WID y Our World in Data; manuales y textos académicos como Saylor/INTEF, además de Wikipedia.

**Descargado, procesado, indexado y autorizado son estados distintos.** No todos los documentos están habilitados para aportar contexto. El registro individual y los filtros vigentes prevalecen sobre la disponibilidad pública de una obra. [Catálogo de revisiones de Wikipedia](docs/entrega/fuentes_wikipedia.json).

## Arquitectura

```mermaid
flowchart TD
  O[Fuentes descargadas previamente] --> P[Extracción, limpieza y procedencia]
  P --> J[Fragmentos y JSONL contextualizado]
  J --> E[E5 Small · 384 dimensiones]
  J --> Q[Qwen3 Embedding 0.6B · 1024 dimensiones]
  E --> F[FAISS E5 principal y complementario]
  Q --> H[FAISS Qwen histórico y Wikipedia]
  U[HTML · CSS · JavaScript · Plotly.js] --> A[FastAPI]
  A --> C[Clasificación determinista]
  C --> N[SQLite · series y cálculos Decimal]
  C --> R[Recuperación federada: FAISS y FTS5]
  F --> R
  H --> R
  R --> B[RRF, cobertura y permisos]
  B --> L[Qwen3.5 4B · Ollama local]
  L --> V[Validación factual y referencias]
  N --> S[Respuesta, tablas y evidencias]
  V --> S
  S --> U
```

**Tecnologías:** Python 3.13, FastAPI/Uvicorn, SQLite/FTS5, FAISS, Sentence Transformers, NumPy, pandas, pypdf, openpyxl/xlrd y Ollama. Frontend propio, sin Streamlit y sin CDN en ejecución. Las versiones del entorno Windows están fijadas en [requirements.lock](requirements.lock).

## Metodología

La adquisición se realiza mediante herramientas independientes, con catálogo de URLs, archivos, hashes y condiciones de uso. PDF, HTML, CSV y Excel siguen rutas de procesamiento diferentes: el texto narrativo se limpia y fragmenta; las tablas económicas se normalizan en series con unidad, territorio, frecuencia, edición y localizador de origen. Se conservan incidencias y cuarentena. No se presupone que cualquier tabla PDF sea un dato validado.

E5 usa `query:`/`passage:`, vectores normalizados y un límite documental configurado de 448 tokens. Qwen Embedding utiliza instrucciones de consulta y entradas documentales contextualizadas sin el prefijo E5; se verifica modelo, protocolo, dimensión y correspondencia de IDs. Los índices se mantienen independientes y **nunca se mezclan vectores de dimensiones distintas**.

En ejecución, E5 proporciona recuperación general; los dos índices Qwen refuerzan la histórica y comparten el vector de cada consulta compatible. FTS5 aporta búsqueda léxica. RRF combina posiciones; la selección equilibra corpus, pertinencia y partes de una comparación. Se conservan ventanas literales, permisos, referencias y límites por obra. E5/FTS5 sirven de respaldo si falla una rama Qwen.

El único generador es **`qwen3.5:4b`**. La síntesis permite hasta seis ideas respaldadas, sin longitud mínima. Los controles comprueban literalidad de las citas, cifras, anclas, atribución, negaciones y cobertura; **no certifican por sí solos toda la exactitud semántica**. El registro de permisos utilizado para generar es el mismo que se utiliza para publicar y volver a abrir respuestas.

Las consultas numéricas se resuelven sin LLM: SQLite selecciona observaciones y Python calcula con `Decimal`. Se explicitan las definiciones de PIB, fuentes, unidades y previsiones; no se suman series incompatibles ni se rellenan huecos. Las tablas mantienen el valor decimal original aunque la prosa muestre dos decimales. Los cálculos conservan fórmula y observaciones utilizadas.

## Estructura

```text
src/memoria_economica/
  backend/                    API y publicación segura
  llm/                        adaptadores; Ollama es el generador activo
  rag/ingesta/                 adquisición independiente
  rag/almacenamiento/          SQLite, normalización y cálculos
  rag/recuperacion/            E5, Qwen, FTS5, RRF y corpus
  rag/motor/                  clasificación, contexto, permisos y conversación
frontend/                     aplicación y bibliotecas estáticas locales
config/                       modelos, catálogos y permisos
scripts/                      herramientas de preparación y reproducción
tests/                        regresiones generales y frontend
docs/entrega/                  documentación final consolidada
data/, indexes/, models/      recursos locales; excluidos de Git según su clase
outputs/, .cache/             resultados y evidencias privadas; fuera de Git
iniciar_app.bat                lanzador de Windows
```

[Herramientas por etapa](scripts/README.md) · [Guía técnica](docs/entrega/guia_tecnica.md) · [Reproducción](docs/entrega/reproducibilidad.md) · [Evaluación y límites](docs/entrega/evaluacion_y_limites.md).

## Instalación y configuración

El equipo de referencia utiliza **CPython 3.13.7 x64 en Windows**. Desde la raíz del repositorio:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
```

Estas instrucciones requieren acceso a los paquetes y recursos externos correspondientes; **no se ejecutaron instalaciones durante el cierre**. Ollama debe estar instalado y disponer de `qwen3.5:4b` y `qwen3-embedding:0.6b`. Las etiquetas no garantizan una revisión idéntica: los adaptadores verifican los digests fijados en configuración. E5 debe existir en la ruta y revisión de `config/modelo_e5.json`.

**Clonar el repositorio no basta para ejecutar el RAG.** Deben restaurarse los recursos privados descritos en [reproducibilidad](docs/entrega/reproducibilidad.md), o prepararse por separado respetando las licencias. No hay un instalador que descargue automáticamente todo el corpus. La aplicación local no necesita clave de Groq; `.env` permanece excluido y nunca debe subirse.

## Arranque en el ordenador preparado

Doble clic en **`iniciar_app.bat`**, o desde PowerShell:

```powershell
.\.venv\Scripts\python.exe -B scripts\iniciar_app.py
```

Abrir **[http://localhost:8000](http://localhost:8000)**. Mantener el proceso del servidor abierto. El lanzador comprueba recursos, puede iniciar el servicio local de Ollama y prepara el motor; no descarga datos ni genera una respuesta de precarga. Si la aplicación ya está abierta, reutiliza el servidor existente.

Comprobación de arranque sin generar respuestas:

```powershell
.\.venv\Scripts\python.exe -B scripts\iniciar_app.py --comprobar
```

El estado operativo se consulta en `/api/salud` y `/api/recursos`. El botón **Copiar respuesta** conserva referencias y avisos; las tablas solo se incluyen/exportan cuando las condiciones de la fuente lo permiten.

## Ejemplos y evaluación

- «¿Cuál fue el PIB de Kazajistán en 2023?»
- «Compara la inflación de Francia e Italia entre 2010 y 2015».
- «¿Qué fue Bretton Woods y por qué terminó?»
- «¿Qué diferencias hubo entre las crisis de 1929 y 2008?»
- «¿Cómo evolucionó la economía española durante el franquismo?»

Se han utilizado pruebas unitarias, comprobaciones SQL, recuperación sin generación, trazas de respuestas y pruebas manuales de la aplicación. En el cierre funcional previo pasaron **58 regresiones seleccionadas**; la corrección de permisos se comprobó con **53 pruebas**, 12 respuestas guardadas y cinco lecturas HTTP. No son recuentos sumables de pruebas distintas ni una tasa de acierto histórico. Se verificó una consulta SQL real y recuperación de dos extractos de cada crisis en una comparación. Las últimas pruebas manuales del autor se consideran satisfactorias, sin convertirlas en una evaluación ciega del corpus completo. Las **60 preguntas finales reservadas no se han ejecutado** en estos cierres.

## Límites, licencias y continuidad

No se garantiza responder a cualquier pregunta: existen ruido de extracción, fragmentos incompletos, cobertura desigual y errores posibles de interpretación del modelo. Las comparaciones y cifras pueden requerir aclarar territorio, definición o fuente. Las abstenciones y respuestas parciales se mantienen cuando el soporte no permite más; más citas no demuestran mayor exactitud. La latencia depende del portátil y del contexto.

Wikipedia conserva atribución, revisión y licencia **CC BY-SA 4.0**, con sus condiciones y exclusiones de terceros. Los materiales institucionales y académicos tienen condiciones individuales: que una fuente sea pública no autoriza redistribuirla. No se publican originales restringidos, SQLite económica, modelos, índices, conversaciones ni claves. E5 declara MIT y el embedding Qwen Apache-2.0 en sus configuraciones; los pesos y bibliotecas mantienen sus licencias propias. El repositorio privado no sustituye los permisos de terceros. El código se entrega para evaluación académica; no se concede una licencia general sobre todo el corpus.

Posibles mejoras futuras: revisar calidad editorial y extracción, ampliar selectivamente carencias, mejorar la evaluación ciega y comparar sistemáticamente cobertura y fidelidad. Ninguna ampliación ni presentación se incluye en esta entrega.

# Arquitectura vigente: ejecución local

Proceso A: fuentes locales → extracción/limpieza → JSON/JSONL y metadatos → fragmentación → multilingual-e5-small → FAISS/FTS5/SQLite.

Proceso B: pregunta → interpretación determinista cuando hay definición suficiente → SQLite/Decimal o embedding y recuperación local → contexto con pasajes identificados → única generación qwen3.5:4b/Ollama → validaciones deterministas → respuesta con referencias. Las consultas numéricas simples no necesitan LLM. No se muestran tokens antes de validarlos.

Sin claves, fallback remoto, despliegue externo ni reconstrucción automática. El diseño web se conserva. Fechas de publicación y periodos históricos siguen separados. Pendientes de la próxima fase: calidad semántica de fragmentos, alineación de secciones y vecinos, calibración de recuperación y normalización de metadatos; no se han recalculado embeddings en esta migración.

## Arquitectura histórica anterior (Groq)

# Arquitectura de la aplicación

Decisión actualizada el 3 de diciembre de 2026: sustituir Streamlit por un frontend
web personalizado y un backend FastAPI. La preparación inicial del entorno se da
por finalizada. El 08/12/2026 se integró el motor RAG, el chat provisional y la API
conversacional; la interfaz web se completó el 08/12 con el posterior rediseño
minimalista solicitado. Véase [motor](motor_rag.md).
El 05/12 se añadió adquisición
previa real; consultar `adquisicion.md` y `modelo_datos.md`.

## Tecnologías adoptadas

| Capa | Tecnología | Estado |
|---|---|---|
| Navegador | HTML, CSS y JavaScript | Chat, historial y herramientas secundarias operativos |
| Gráficos | Plotly.js | Basic 4.3.1 MIT local, locale español; sin CDN |
| Backend | Python 3.13.7, FastAPI, Pydantic y Uvicorn | API conversacional, evidencia, tablas/gráficos e historial local |
| Cifras y metadatos | SQLite | Persistencia real, esquema v5, ediciones, procedencia y consultas Decimal |
| Búsqueda semántica | FAISS CPU | IndexIDMap2/FlatIP persistente, 78.411 vectores/384 dimensiones, validado |
| Búsqueda léxica | SQLite FTS5 | Índice existente reutilizado, alias bilingües y consultas parametrizadas |
| Embeddings locales | intfloat/multilingual-e5-small | 78.411 entradas reales, caché reanudable, modelo/revisión/hashes fijados |
| Generación | GPT-OSS 120B mediante GroqCloud | Interpretación, redacción y revisión estructuradas; pruebas reales en pruebas_motor.md |
| Repositorio | Git y GitHub | Privado: Juandeleongarcia/memoria-economica-rag; rama main |

La interfaz propia permite controlar la conversación, las tablas, las fuentes y
los gráficos económicos sin depender de un framework de interfaz Python. FastAPI
proporciona un contrato HTTP explícito; la lógica económica y RAG queda separada
de la presentación y del transporte. Esta separación añade trabajo de frontend,
por lo que se conserva JavaScript sencillo, sin añadir un framework ni compilador.

## Separación de responsabilidades

- `frontend/`: presentación, interacción y representación con Plotly.js.
  No contiene credenciales ni consulta Groq directamente.
- `src/memoria_economica/backend/`: rutas HTTP, validación de entradas y respuestas,
  estado del servicio y coordinación del motor en un hilo propietario.
- `src/memoria_economica/rag/`: adquisición y validación en `ingesta`; lectores,
  normalización, ediciones, documentos, chunking, consultas y cálculos deterministas
  en `almacenamiento`. `recuperacion` implementa E5, FAISS, FTS5, RRF y referencias;
  su ejecución y validación completas se registran en `estado_recuperacion.md`.
  `motor` integra conversación, contexto, Groq y validación. La ingesta y la
  recuperación siguen siendo independientes del cliente LLM.
- `src/memoria_economica/llm/`: cliente del único modelo Groq, carga explícita del
  archivo privado, validación de estructuras y errores saneados. Sustituye el
  marcador vacío anterior `rag/llm/` por este módulo independiente.
- `scripts/`: comprobaciones, adquisición y auditoría independiente del corpus.
- `config/`: declaraciones públicas; el endpoint de salud no lee configuración ni `.env`.

FastAPI sirve frontend y API desde el mismo origen con una lista cerrada de
recursos estáticos, comprobación de rutas resueltas y CSP. No monta el repositorio
ni habilita CORS. `backend/web.py` registra las rutas, `explorador.py` consulta
SQLite en solo lectura y `publicacion.py` aplica los permisos actuales antes de
enviar respuestas y conversaciones guardadas al navegador.

## Flujo implementado en navegador, API y terminal

```mermaid
flowchart TD
    F[Frontend HTML / CSS / JavaScript] --> A[Backend FastAPI]
    A --> I[Interpretación de pregunta: único LLM Groq]
    I --> P[Plan y parámetros validados]
    P --> T[Textos: FAISS y FTS5 locales]
    P --> S[Series: SQLite y cálculos reproducibles]
    T --> E[Paquete de evidencias]
    S --> E
    E --> G[Redacción: el mismo LLM Groq]
    G --> V[Validación de cifras y referencias]
    V --> R[Respuesta, tablas, series y fuentes]
    R --> F
```

La adquisición de fuentes, la normalización y la creación de índices se realizan
previamente y fuera del flujo conversacional. Las consultas no utilizan búsqueda
web, navegación del LLM ni APIs externas de recuperación. La API Groq se limita a
interpretar y redactar con evidencias aportadas por la aplicación.

Los datos de un gráfico o tabla proceden de consultas y cálculos del
backend con indicador, territorio, periodo, unidad y procedencia. Plotly.js los
representa: no realiza generación libre de cifras ni recuperación externa.

## Funcionalidades de producto implementadas

- Conversación personalizada con apariencia profesional y temática económica.
- Gráficos interactivos, tablas comparativas e historial.
- Panel de fuentes verificables y explicación de cálculos.
- Preguntas cualitativas, cuantitativas y mixtas.
- Evidencia parcial y abstención literal cuando corresponda.

Las capacidades se presentan en el chat web. El explorador y la biblioteca son
herramientas secundarias sin llamadas a Groq. Historial privado de veinte turnos,
siete días y cien conversaciones, con papelera recuperable durante 24 horas; sin
streaming. Contratos del motor en `motor_rag.md`; ampliaciones web, exportaciones
y controles en [aplicación web](aplicacion_web.md).

## API implementada

| Ruta | Método | Resultado |
|---|---|---|
| `/api/salud` | GET | Estado HTTP y preparación actual del motor |
| `/api/openapi.json` | GET | Contratos de todos los endpoints |
| `/api/preparar`, `/api/recursos` | POST / GET | Preparación única y recursos |
| `/api/conversaciones` | POST | Conversación nueva |
| `/api/preguntas` | POST | Respuesta, evidencia, cálculo, tablas/gráficos y métricas |
| `/api/busqueda-local` | POST | Referencias y extractos privados permitidos, sin llamadas al LLM |

Las rutas de historial, borrado y referencias/tablas/gráficos de cada consulta
están documentadas en `motor_rag.md`. La salud no certifica que una futura llamada
de Groq vaya a funcionar ni que exista cuota. Swagger/ReDoc están desactivados;
no se descargan recursos CDN. La API no lee secretos ni crea bases al importarse.

La revisión de permisos se describe en `permisos_documentales.md`. Un control
previo a Groq comprueba originales e identidad por SHA, decisiones individuales y
cuotas acumuladas. Las tarjetas `evidencias_locales` y su endpoint por consulta
permanecen separadas de los prompts. Recuperación textual prohibida se excluye
mediante una capa de permisos, sin reconstruir SQLite ni FAISS.

## Seguridad y decisiones pendientes

Se mantienen `.env` y los artefactos locales excluidos de Git. La clave de Groq
pertenece exclusivamente al backend: nunca al HTML, JavaScript o almacenamiento
del navegador. La clave se carga únicamente al crear el cliente explícitamente.
El endpoint de salud no la carga ni contacta con Groq. La autenticación y la
inferencia de GPT-OSS 120B se comprobaron el 05/12/2026 sin habilitar herramientas.

La fase SQLite se describe en `construccion_sqlite.md`; sus métricas de cierre se
calculan desde la base, separadas del inventario de adquisición.

Pendientes: confirmar en el panel privado los límites de cuenta no expuestos en
cabeceras (RPM/TPD), evaluar exhaustivamente respuestas y
curar alias/créditos bibliográficos; ampliación de fuentes y revisión de derechos antes de redistribución;
ampliar las autorizaciones de exportación por fuente; evaluación intensiva
y preparación posterior de la entrega académica.

Se mantienen pruebas pequeñas durante el desarrollo y evaluación exhaustiva al
final, con corrección y documentación de errores. No se inicia ahora una batería
extensa ni se entrena ningún modelo.

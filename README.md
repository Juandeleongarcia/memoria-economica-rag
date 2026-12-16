# La Memoria Económica

Asistente de historia económica desarrollado para el Caso 3 de Aprendizaje Automático, cuarto curso de Ingeniería Matemática de la UAX. Resuelve consultas históricas, cuantitativas y mixtas con datos y documentos locales, fuentes verificables y cálculos reproducibles. La adquisición previa de fuentes está separada de las consultas.

**Estado de entrega, 16 de diciembre de 2026:** aplicación funcional local. La parte cuantitativa está comprobada técnicamente; la síntesis histórica presenta omisiones, posibles atribuciones incorrectas y abstenciones injustificadas. No se ha demostrado el objetivo del 80 % de respuestas correctas. Las modificaciones de fase 18 no se han evaluado con nuevas generaciones: corresponde al usuario comprobar su calidad desde el navegador.

## Inicio en este ordenador

1. Abre `trabajoRAGjuan` y ejecuta **iniciar_app.bat** con doble clic.
2. Conserva abierta su consola. El lanzador comprueba el entorno, Ollama, el modelo y los archivos; inicia Ollama si hace falta y está instalado. No instala ni descarga nada.
3. Accede a **http://127.0.0.1:8000/#chat**. La preparación inicial carga los recursos de recuperación, sin generar preguntas de prueba. La primera pregunta histórica puede incluir la carga del LLM.
4. Para detener el servidor, pulsa **Ctrl+C** en la consola del lanzador. Ollama puede seguir como servicio independiente; puedes cerrarlo desde su aplicación si quieres liberar memoria.

Desde PowerShell, situado en la raíz:

```powershell
.\.venv\Scripts\python.exe -B scripts\iniciar_app.py --sin-navegador
.\.venv\Scripts\python.exe -B scripts\iniciar_app.py --comprobar
```

El segundo comando comprueba recursos sin generar respuestas. Si el puerto ya contiene esta aplicación, el lanzador la reutiliza; otro servicio en el puerto produce un aviso. Para cambiarlo: `--puerto 8001`. Después de actualizar código/configuración, detén el servidor anterior antes de arrancar la nueva versión.

**No hace falta Codex, ChatGPT, una clave API ni conexión a Internet para consultar**, siempre que los recursos locales estén completos. Fuentes, pesos, SQLite, diccionario e índices no se descargan automáticamente. Plotly y su traducción española se sirven localmente. El backend escucha solo en loopback; no está diseñado como servicio público multiusuario.

## Corpus y disponibilidad real

Censo SQLite/manifiestos/permisos: [recursos verificados](docs/entrega/recursos_verificados.json). Las cifras no son métricas de precisión.

| Recurso | Cantidad |
|---|---:|
| Documentos principales registrados, activos y con fragmentos | 283 |
| Páginas principales | 31.929 |
| Fragmentos y vectores principales | 79.537 |
| Documentos/unidades editoriales del complemento histórico | 39 |
| Unidades y vectores complementarios | 1.860 |
| Vectores totales de los dos FAISS | 81.397 |
| Versiones documentales autorizadas para extractos al LLM local | 184: 145 principales + 39 complementarias |
| Fragmentos principales pertenecientes a versiones autorizadas | 56.065 |
| Unidades complementarias pertenecientes a versiones autorizadas | 1.860 |
| Observaciones económicas vigentes | 10.704.424 |
| Observaciones almacenadas, incluidas ediciones no vigentes | 10.789.102 |
| Series activas | 150.264 |
| Indicadores nativos de las series activas | 9.275 |
| Países, territorios y agregados con series activas | 527 |
| Fuentes con series activas | 171 |
| SQLite principal | 5.912.801.280 bytes, aproximadamente 5,51 GiB |

Los 39 documentos complementarios incluyen unidades editoriales procedentes de obras mayores: no equivalen a 39 libros distintos. Registrar o vectorizar un documento no autoriza a enviarlo al LLM ni a redistribuirlo. Los 57.925 fragmentos/unidades asociados a versiones autorizadas siguen sujetos a cuotas por obra, restricciones de extracto, calidad y permisos vigentes. No todos pueden constituir contexto en cualquier consulta. La recuperación puede utilizar los dos índices, pero solo entrega extractos autorizados al modelo.

Las fuentes incluyen Banco Mundial, FMI, bancos centrales, BIS, Eurostat, organismos estadísticos, Maddison y materiales históricos institucionales/académicos. La cobertura, metodología, licencia y límites varían por fuente. Consultar `config/fuentes.json`, `config/fuentes_fase9.json`, `data/manifests/`, [condiciones documentales](docs/permisos_documentales.md) y [reproducción](docs/entrega/reproducibilidad.md). Los datos reales se distinguen de fixtures sintéticas de pruebas.

## Metodología y arquitectura

```text
Navegador: HTML/CSS/JavaScript + Plotly local
                  │ HTTP local
             Python + FastAPI
                  │
       Interpretación determinista
          ┌───────┴────────┐
 SQLite + Decimal     E5 + FAISS + FTS5
 cifras y cálculos    recuperación documental
          │           permisos → contexto → Qwen/Ollama
          └───────────────┬───────────────┘
                 citas y publicación
```

- **Datos cuantitativos:** los adaptadores leen formatos heterogéneos como CSV, Excel y JSON. SQLite conserva edición, territorio, frecuencia, unidad, metodología, valor decimal original y localizador. Las vistas vigentes excluyen ediciones incompletas/inactivas; la cuarentena no se incorpora como dato válido.
- **Documentos:** extracción de PDF, HTML y otros formatos, limpieza y OCR cuando está disponible. Se preservan páginas, secciones y procedencia. La fragmentación conserva identificadores estables y se comprueba con el tokenizador de E5. La extracción imperfecta de PDF sigue siendo una limitación.
- **JSON/JSONL:** los manifiestos JSON describen fuentes y hashes; SQLite conserva metadatos estructurados; el complemento utiliza unidades JSONL con texto y procedencia. `exportar_jsonl_documental.py` ofrece una proyección privada por fuente. JSON/JSONL no reemplaza ni inventa el documento original, ni incorpora soluciones de evaluación.
- **Embeddings:** `intfloat/multilingual-e5-small`, local, vectores de 384 dimensiones, prefijos `query:`/`passage:`, normalización y similitud coseno mediante producto interno. Los dos FAISS existentes se conservan; no se reconstruyen al iniciar.
- **Recuperación:** FAISS semántico y FTS5 léxico, vocabulario bilingüe local y fusión RRF. Pases complementarios por aspectos/episodios/territorios explícitos buscan cubrir la pregunta antes del relleno global. No se activa el reranker experimental de fase 17. Una coincidencia literal o un documento relacionado no prueba que exista respuesta suficiente.
- **Contexto:** máximo de cuatro extractos; selección bajo presupuesto y cuotas, texto contiguo, oraciones completas, IDs y offsets verificables. Antes del envío se releen los permisos y se valida/reserva el contexto. Ninguna consulta descarga conocimiento externo.
- **LLM único:** `qwen3.5:4b` mediante Ollama local, sin razonamiento activado, herramientas externas ni modelos de sustitución. La síntesis conservadora mantiene hasta dos afirmaciones desarrolladas; no se reactivan los esquemas ampliados descartados. Una llamada documental por pregunta, salida estructurada sencilla con IDs de pasaje; el programa incorpora las citas originales.
- **Controles:** identidad, literalidad, cifras, referencias y restricciones documentales. No certifican toda la semántica. Si falla la generación o falta soporte, se informa; una salida truncada no se publica como respuesta terminada.

### Preguntas y cálculos

- Las consultas **cuantitativas** usan exclusivamente SQLite y Python. Comparaciones, variaciones, puntos porcentuales, crecimiento acumulado, CAGR, medias y extremos son deterministas, con fórmulas y observaciones de origen. Se conserva precisión decimal; el redondeo de pantalla no modifica datos.
- Las **históricas** recuperan extractos autorizados y solicitan una síntesis local. Las referencias son comprobables, pero el usuario debe revisar que respalden cada afirmación.
- Las **mixtas** resuelven los dos componentes de forma independiente y conservan las cifras aunque falle la explicación. Los intervalos explícitos prevalecen sobre fechas de acontecimientos.
- `Desde un año hasta la actualidad` termina en el último año no previsto de las series seleccionadas en SQLite y comunica ese año, no presupone datos de hoy.
- El PIB sin definición en una solicitud de evolución se interpreta transparentemente como nivel real. Por defecto se prioriza la serie internacional del Banco Mundial en dólares constantes cuando está disponible y no se solicita otra moneda; no se empalman fuentes. Las ambigüedades restantes se comunican.
- Una comparación económica de acontecimientos entre países sin indicadores explícitos utiliza crecimiento anual del PIB real y desempleo, indicándolo. Sin intervalo explícito, una fecha de crisis puede abrir una ventana descriptiva: año previo y cinco posteriores, no una cronología causal certificada.
- Se admiten hasta cuatro territorios y tres indicadores por consulta. Las regiones requieren composición explícita. Porcentajes y puntos porcentuales se distinguen. No se promedian tasas nacionales para inventar agregados.

El frontend conserva historial, modos claro/oscuro, tablas, gráficas, tiempo de respuesta, copia, fuentes numeradas y alcance/limitaciones. Cada indicador utiliza su grupo compatible de tablas/gráficas: compartir porcentaje no hace comparables dos indicadores distintos. Las tres etiquetas superiores de suficiencia permanecen retiradas.

## Instalación en otro entorno

Entorno probado: **Windows x64, CPython 3.13.7**, entorno independiente `.venv`. Versiones directas en `pyproject.toml` y cierre de transitivas en `requirements.lock`. SQLite y FTS5 forman parte de Python. El SDK Groq permanece como dependencia histórica; no se utiliza en la aplicación local ni se requiere su clave.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
```

Estos comandos instalan dependencias; no se ejecutaron durante la fase 18. Instala Ollama por separado y prepara `qwen3.5:4b` antes del uso sin Internet. En otro ordenador, el modelo se obtiene mediante `ollama pull qwen3.5:4b`, sujeto a sus condiciones. Los pesos E5, datos e índices necesitan la preparación independiente descrita en [reproducibilidad](docs/entrega/reproducibilidad.md).

El equipo probado tiene un Ryzen 7 5825U, 8 núcleos/16 hilos y gráficos Radeon integrados; la inferencia utiliza CPU. Conviene disponer de al menos 16 GiB de RAM, cerrar aplicaciones pesadas y reservar decenas de GB para entorno, modelos, originales, SQLite e índices; el consumo exacto depende de cachés y versiones retenidas. No se garantiza el objetivo de 10–20 segundos. Los tiempos históricos anteriores incluyen respuestas de decenas de segundos y fallos; el plazo nominal del generador es 90 segundos. El primer acceso puede ser más lento.

## Organización y conservación

| Ruta | Finalidad |
|---|---|
| `src/memoria_economica/backend/` | FastAPI, publicación segura y explorador |
| `src/memoria_economica/rag/` | Ingesta, SQLite, recuperación y motor |
| `src/memoria_economica/llm/ollama.py` | Único cliente generativo activo |
| `frontend/` | Aplicación y bibliotecas estáticas locales |
| `config/` | Fuentes, definiciones, permisos y configuración |
| `scripts/` | Arranque, preparación, validación y herramientas clasificadas en su README |
| `scripts/historico/` | Experimentos archivados, fuera del arranque |
| `tests/` | Contratos y regresiones con fixtures; no acreditan precisión histórica |
| `docs/entrega/` | Estado definitivo, reproducibilidad y censo |
| `docs/fase*/`, `docs/historico/`, `evaluacion/` | Evidencias y protocolos de desarrollo; no los consulta el asistente |
| `data/raw/`, `data/processed/`, `indexes/`, `models/` | Recursos privados locales necesarios; no se publican en Git |
| `outputs/`, `.cache/` | Resultados, experimentos, trazas y cachés privados |

**Conservar localmente:** originales/manifiestos, SQLite principal, permisos/cuotas, complemento histórico completo, diccionario bilingüe, directorios de generación/snapshot activos de FAISS, modelos E5 y Ollama, recursos estáticos y entorno. `conversaciones.sqlite3` es historial privado, separado del corpus; no es necesario para reconstruir conocimiento. No borrar cuotas de extractos para eludir límites. No duplicar bases/modelos como supuesto paso de instalación.

`.env`, posibles copias, claves, entornos, modelos, datos, índices, cachés y conversaciones quedan excluidos de Git. El repositorio es privado; las condiciones de terceros no se sustituyen por la privacidad del repositorio. La carpeta hermana `enunciado` permanece fuera de Git y no se modifica.

## Verificación y límites

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests
node --test tests/frontend.test.mjs
.\.venv\Scripts\python.exe -B scripts\verificar_entrega.py
```

Las pruebas técnicas utilizan fixtures y transportes simulados; no evalúan respuestas nuevas con Qwen. El censo es de solo lectura y puede tardar por el tamaño de SQLite. `--solo-sql` reutiliza el censo previo y comprueba la interpretación/consulta cuantitativa, sin inferencias generativas. Las 60 preguntas finales siguen reservadas.

Véanse [cierre de fase 18](docs/entrega/fase18.md), [mapa de documentación](docs/README.md), [reproducción y exclusiones](docs/entrega/reproducibilidad.md) y [resultados previos honestos](docs/fase17/informe.md). Los documentos de fases antiguas describen sus versiones históricas, no la configuración actual. No se han preparado la presentación ni el guion.

## Alternativa Qwen3 Embedding auditada

Se ha comparado `qwen3-embedding:4b` de Ollama con E5 sobre 64 pasajes de 38 documentos, sin generar respuestas. En cinco diagnósticos con soportes mínimos, el recall macro de esos soportes en top5 pasa de 33,33 % a 100 %; MRR de 0,449 a 0,767. **No es un 100 % de respuestas correctas**: los soportes son parciales, la muestra es pequeña y Cuba carece de soporte demostrado.

La mediana de embedding de consulta es 0,65 s con Qwen frente a 0,047 s con E5. La indexación local del corpus completo se proyecta en aproximadamente 85–125 horas con el modelo caliente, según el tramo utilizado; no es una carga completa medida. El FAISS experimental de 64 vectores de 2560 dimensiones está separado. Se ha preparado una cola de 57.925 fragmentos de 184 versiones, **sin vectorizar de nuevo las observaciones económicas**. No se ha iniciado ni activado el índice completo por su coste y el plazo de entrega. E5 y ambos índices anteriores siguen activos y recuperables.

Ver [comparación y decisión](docs/entrega/embeddings.md). El modelo generativo continúa siendo exclusivamente Qwen 3.5 4B. El adaptador Qwen3 Embedding utiliza solo `/api/embed`, con instrucción de consulta y sin el prefijo E5 en los documentos, conforme a la [ficha oficial](https://huggingface.co/Qwen/Qwen3-Embedding-4B) y la [API de Ollama](https://docs.ollama.com/api/embed).

La auditoría distingue 31.006 páginas útiles de las 31.929 registradas: 580 vacías, 341 con ruido, una excluida y una con error de extracción (WDR 2020, página 77). Los originales se conservan; no se certifica ausencia de pérdida puntual. Ver el informe y el contraste de formatos antes de atribuir todo el bloqueo a los embeddings.

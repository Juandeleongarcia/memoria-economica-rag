# La memoria económica

Caso 3 de Aprendizaje Automático, cuarto curso de Ingeniería Matemática, UAX.

## Estado actual

La [fase 15](docs/fase15/estado.md) compara doce respuestas reales por HTTP:
la candidata obtiene tres correctas, dos parciales y una incorrecta; el control,
dos correctas, dos parciales y dos incorrectas. **La candidata no se activa**:
introduce una atribución institucional materialmente excesiva y no resuelve
la explicación mixta. Esta muestra no acredita fiabilidad global ni el 80 %.
Se conservan las [preguntas, respuestas completas, fuentes y tiempos](docs/fase15/respuestas_completas.md).

La configuración activa sigue siendo la de [fase 14](docs/fase14/estado.md): recuperación híbrida federada
sin reranker, la conservación de fragmentos y la segmentación corregida.
El generador mantiene dos afirmaciones, con contexto suficiente y sin la orden
de cuarenta palabras. La síntesis ampliada se descarta por errores materiales.
La calidad histórica global sigue pendiente: la configuración conservadora tiene
validación generativa limitada y aún produce respuestas parciales.
Véanse las [respuestas completas, controles y fuentes](docs/fase14/respuestas_completas.md).
Se conservan las configuraciones de respaldo de fases 13 y 14. Las trazas
literales y borradores de fase 15 permanecen privados en `outputs/fase15`.

Único LLM generativo activo: **qwen3.5:4b mediante Ollama local**, CPU,
razonamiento extendido desactivado y contexto de 4096 tokens. No necesita claves
ni utiliza Groq, búsqueda web o APIs económicas durante una consulta.

La aplicación FastAPI con frontend HTML/CSS/JavaScript conserva el lanzador
`iniciar_app.bat`, el historial, los gráficos y las fuentes. Datos y cálculos se
resuelven en SQLite/Python Decimal; recuperación documental con E5 Small,
FAISS, FTS5 y RRF entre índices; sin reranker en la ruta activa. La ingesta se ejecuta por separado.

Cierre de fase 4: **283 documentos, 31.929 páginas —incluidas virtuales HTML/TXT—,
79.537 fragmentos y 10.704.424 observaciones**. Se añadieron 25 documentos y
1.029 embeddings, conservando bit a bit los 78.508 anteriores. Hay 145 documentos
operativos para contexto local con permisos individuales; no es autorización
para redistribuir originales. El catálogo distingue 55 conceptos y 9.275
identidades de indicador con datos.

La recuperación histórica sigue siendo una limitación: 10/13 documentos positivos
conocidos, 2/13 anclas. No se garantiza responder cualquier pregunta ni tardar
menos de veinte segundos. Véanse [informe de fase 4](docs/fase4/informe.md),
[resultados medidos](docs/fase4/contraste.json) y
[reconstrucción](docs/fase4/reproduccion.md). Los informes de Groq que permanecen
en el repositorio documentan fases anteriores y no describen el flujo activo.

La [fase 5A](docs/fase5a/informe.md) añade análisis numérico escrito, comparaciones,
gentilicios y preguntas mixtas. El ensayo de respuestas históricas más largas no
se aprobó: se conserva la configuración histórica previa y se documenta el bloqueo.

## Abrir la aplicación en Windows

Haz doble clic en `iniciar_app.bat`, situado en la raíz del proyecto. Utiliza el
entorno `.venv` existente, comprueba los recursos locales, inicia un único servidor,
prepara automáticamente el motor y abre **http://127.0.0.1:8000/**. El arranque en
frío puede tardar: espera al mensaje de preparación. No instala dependencias,
no descarga modelos y no reconstruye SQLite, embeddings ni FAISS.

Mantén abierta la consola del lanzador. Para cerrar el servidor, pulsa **Ctrl+C**
en esa consola y espera a que termine. Cerrar solo la pestaña no detiene Python.
Una segunda ejecución reutiliza el servidor existente; no crea otro en el mismo
puerto. Si el puerto corresponde a otro programa, comunica el conflicto.

Alternativa manual desde PowerShell, en la raíz del proyecto:

```powershell
& .\.venv\Scripts\python.exe -B scripts\iniciar_app.py
# Solo comprobar recursos, sin arrancar ni abrir navegador:
& .\iniciar_app.bat --comprobar
# Puerto alternativo si 8000 pertenece a otra aplicación:
& .\iniciar_app.bat --puerto 8001
```

La clave ya configurada permanece exclusivamente en `.env`. El navegador no la
recibe. Se necesita conexión con Groq para interpretar y redactar; explorador y
biblioteca funcionan con recursos locales una vez preparado el motor. Los enlaces
a originales son opcionales y no constituyen búsqueda web del asistente.

La portada contiene solo «¿Qué quieres investigar hoy?» y el cuadro de preguntas.
La barra lateral se puede contraer; **Más herramientas** abre explorador,
biblioteca e información del proyecto, donde se mantienen las estadísticas reales.
El cuadro pasa a la parte inferior durante una conversación. Enter envía;
Mayús+Enter inserta una línea. Papelera recuperable durante 24 horas.

CSV y PNG están habilitados inicialmente solo para series Maddison 2023 con
atribución CC BY 4.0; las demás fuentes requieren revisión específica de exportación.
No se distribuyen documentos, conversaciones ni artefactos restringidos.

Uso, contratos, permisos y límites: [aplicación web](docs/aplicacion_web.md).
Resultados verificables: [pruebas web](docs/pruebas_web.md).

## Tecnologías acordadas

- Python 3.13.7 de 64 bits, con un entorno virtual exclusivo en `.venv`.
- SQLite y FTS5 incluidos en el intérprete de Python; no se instalan con pip.
- FAISS para recuperación vectorial y FTS5 para búsqueda léxica.
- Sentence Transformers; embeddings locales: `intfloat/multilingual-e5-small`.
- PyTorch para CPU, sin requerir GPU.
- GroqCloud mediante el SDK oficial `groq`; único LLM `openai/gpt-oss-120b`.
- FastAPI, Pydantic y Uvicorn para el backend HTTP de Python.
- HTML, CSS y JavaScript para la interfaz conversacional personalizada.
- Plotly.js Basic 4.3.1 y configuración española, empaquetados localmente con licencia MIT.
- Git y GitHub para el control de versiones y la entrega.

Python 3.13.7 se utiliza porque ya está instalado y las dependencias seleccionadas
disponen de paquetes compatibles con Windows x64. Las comprobaciones locales
deben pasar antes de considerar validado el entorno. No se modifica Python global.

## Organización

El repositorio contiene exclusivamente el proyecto `trabajoRAGjuan`. Los materiales
docentes de la carpeta hermana `enunciado` permanecen fuera del repositorio.
Secretos, entornos, cachés, temporales, datos locales y modelos no se publican.

```text
trabajoRAGjuan/
├── .env                         # Privado y excluido de Git
├── .env.example                 # Plantilla pública sin credenciales
├── .gitignore
├── .python-version
├── .venv/                       # Entorno local excluido de Git
├── config/
│   ├── configuracion.toml       # Configuración pública; único LLM seleccionado
│   ├── fuentes.json             # Catálogo reproducible y licencias
│   ├── esquema_sqlite.sql       # DDL base
│   ├── migraciones/             # Evolución reproducible del esquema
│   ├── tokenizador_e5.json      # Revisión, hash y límites de chunking
│   ├── modelo_e5.json           # Pesos/configuración fijados por hash
│   ├── recuperacion.json        # Lotes, hilos, top-k, RRF y diversidad
│   ├── alias_recuperacion.json  # Variantes documentales bilingües
│   ├── conceptos_motor.json    # Conceptos y equivalencias justificadas
│   ├── permisos_contexto.json  # Permisos remotos comprobados por SHA
│   └── referencias_revisadas.json # Créditos contrastados por hash de archivo
├── iniciar_app.bat              # Inicio Windows; venv y preparación automáticos
├── frontend/
│   ├── index.html               # Asistente minimalista y herramientas secundarias
│   ├── README.md                # Alcance y responsabilidades del navegador
│   ├── css/                     # Estilos claros/oscuros y responsive
│   ├── js/                      # Chat, historial, fuentes y gráficos
│   └── assets/                  # Logo propio y Plotly local con hashes
├── data/
│   ├── manifests/fuentes.json   # Procedencia, estado, fechas y hashes sin datos
│   ├── raw/                     # Originales reales; excluidos de Git
│   └── processed/               # SQLite, textos, OCR y cachés privados
├── docs/
│   ├── arquitectura.md          # Diseño y cambio de tecnología
│   ├── entorno.md               # Dependencias y alcance de las pruebas
│   ├── groq.md                  # Modelo, cuotas, seguridad y pruebas reales
│   ├── catalogo_groq.json
│   ├── verificacion_groq_real.json
│   ├── verificacion_entorno.json
│   ├── verificacion_http_local.json
│   └── historico/               # Registro anterior, identificado como histórico
├── indexes/                    # Caché de embeddings, snapshots e índices privados
├── outputs/                    # Resultados locales
├── scripts/
│   ├── comprobar_entorno.py
│   ├── comprobar_http_local.py
│   ├── adquirir_fuentes.py      # Descarga explícita, separada del asistente
│   ├── auditar_fuentes.py       # Validación local y cobertura calculada
│   ├── verificar_groq.py        # Catálogo y pruebas reales con flags explícitos
│   ├── procesar_corpus.py       # Actualización/reconstrucción local
│   ├── validar_base.py          # Integridad, celdas y todos los tokens
│   ├── verificar_idempotencia.py
│   ├── ejemplos_consultas.py
│   └── cobertura_sqlite.py      # Cobertura incorporada, distinta de descargas
├── src/memoria_economica/
│   ├── backend/
│   │   ├── app.py               # Conversaciones, preguntas, referencias y datos
│   │   ├── web.py               # Rutas web y recursos estáticos permitidos
│   │   ├── explorador.py        # Lecturas económicas acotadas y exportaciones
│   │   └── publicacion.py       # Permisos vigentes y representación pública
│   ├── llm/                     # Cliente, configuración y errores saneados
│   └── rag/
│       ├── almacenamiento/
│       ├── calculos/
│       ├── ingesta/             # Adquisición, validación y cobertura reales
│       ├── recuperacion/
│       └── motor/               # Interpretación, cálculo, contexto y validación
├── tests/                      # 146 pruebas Python y 10 JavaScript, sin cuota real
├── pyproject.toml              # Dependencias directas y paquete local
└── requirements.lock           # Versiones directas y transitivas
```

La carpeta docente `enunciado` es hermana de este repositorio, queda fuera de Git y
no debe modificarse. Los módulos de `rag` reservan sus responsabilidades; `rag/ingesta`
ya implementa adquisición, validación de formatos y auditoría de cobertura.
El frontend contiene la aplicación completa y Plotly.js local con hashes y licencia.
No se necesita npm ni compilación para utilizarla.

## Probar el asistente

Desde la raíz del proyecto y con los recursos locales ya preparados:

```powershell
.\.venv\Scripts\python.exe scripts\chat_rag.py
.\.venv\Scripts\python.exe scripts\chat_rag.py --pregunta "¿Cuál fue el PIB real por habitante de España en 1900 según Maddison?" --json
.\.venv\Scripts\python.exe -m uvicorn memoria_economica.backend.app:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
```

El chat acepta `/nueva`, `/fuentes`, `/locales`, `/buscar-local consulta` y `/salir`. La API ofrece OpenAPI en
`http://127.0.0.1:8000/api/openapi.json`. `POST /api/preparar` o la creación de la
primera conversación carga E5 y FAISS una vez; el endpoint de salud no los carga.
La clave se introduce únicamente en el `.env` local, nunca en preguntas ni Git.
No use varios workers ni publique el puerto: el backend está pensado para el equipo
del alumno. El plan gratuito exige espaciar consultas; se informa de la espera y
se conserva la misma `solicitud_id` para reanudar etapas sin repetir llamadas.

Las cifras y operaciones se renderizan por código. No se envían series numéricas
a Groq. La revisión individual registra 242 decisiones: **106 documentos** admiten
extractos remotos bajo condiciones; **104** están habilitados para nuevos extractos
(dos informes BIS conservan bloqueo por saldo histórico no conciliado). Otros
**33 documentos** permiten extractos literales privados solo locales. Ningún permiso
equivale a enviar o publicar la obra completa. Ver [revisión de permisos](docs/permisos_documentales.md)
y [registro individual](docs/registro_documental_permisos.md).

Consulta local sin llamadas al LLM:

```powershell
.\.venv\Scripts\python.exe scripts\chat_rag.py --busqueda-local "Industrialización de Centroamérica entre 1960 y 1980"
.\.venv\Scripts\python.exe scripts\revisar_permisos_contexto.py --fragmentos
```

`POST /api/busqueda-local` ofrece esa misma consulta privada. Las tarjetas locales
no entran en prompts ni respaldan la síntesis generada. Cinco fuentes quedan
excluidas incluso del buscador general por condiciones de almacenamiento/caching.
Los originales heredados permanecen locales, bloqueados para recuperación textual
cuando corresponde; su conservación/distribución requiere resolver esos permisos.

## Construir o actualizar la base local

Con los originales del manifiesto y el vocabulario ya disponibles, sin red:

```powershell
.\.venv\Scripts\python.exe scripts\procesar_corpus.py
.\.venv\Scripts\python.exe scripts\validar_base.py
.\.venv\Scripts\python.exe scripts\verificar_idempotencia.py
.\.venv\Scripts\python.exe scripts\cobertura_sqlite.py
.\.venv\Scripts\python.exe scripts\ejemplos_consultas.py
```

El primer comando reanuda checkpoints y activa cada edición cuando termina.
`--reconstruir` construye una base temporal, comprueba integridad y conserva un
respaldo antes de sustituir la vigente. La adquisición sigue siendo independiente;
no se descargan fuentes al preguntar ni al actualizar SQLite. Los archivos que
no coinciden con el manifiesto se rechazan. Véanse las condiciones y límites en
[construcción SQLite](docs/construccion_sqlite.md).

Los resultados medidos están en [cobertura real](docs/cobertura_sqlite.md),
[validación exhaustiva](docs/validacion_sqlite.json),
[idempotencia](docs/idempotencia_sqlite.json) y
[pruebas de regresión](docs/pruebas_sqlite.json). El
[registro de continuidad](docs/estado_construccion.md) conserva los puntos de
control y distingue resultados definitivos de las mediciones parciales anteriores.

## Actualizar y consultar el índice documental

```powershell
.\.venv\Scripts\python.exe scripts\actualizar_indice.py
.\.venv\Scripts\python.exe scripts\validar_indice.py
.\.venv\Scripts\python.exe scripts\verificar_idempotencia_indice.py
.\.venv\Scripts\python.exe scripts\buscar_documentos.py "Bretton Woods" --metodo hibrida --top-k 5
```

`actualizar_indice.py --reconstruir` rehace FAISS reutilizando los embeddings
válidos; no reconstruye SQLite ni vuelve a descargar nada. En una ampliación,
actualizar primero el corpus con `procesar_corpus.py` y después el índice.
Una copia nueva requiere preparar explícitamente el modelo local; sus pesos,
caché, snapshots e índices no están en Git. La aplicación carga una vez los recursos
mediante el servicio RAG y reutiliza el objeto: la primera carga tarda mucho más
que las búsquedas calientes. La orquestación conversacional ya está implementada.

## Utilizar el entorno preparado

Desde esta carpeta, en PowerShell:

```powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts\comprobar_entorno.py
```

No es necesario activar el entorno ni cambiar la política de ejecución de
PowerShell. Utilizar siempre su intérprete evita instalar en Python global.

## Arrancar el backend mínimo

Desde la raíz del proyecto:

```powershell
.\.venv\Scripts\python.exe -m uvicorn memoria_economica.backend.app:app --host 127.0.0.1 --port 8000
```

En otra terminal, comprobar `http://127.0.0.1:8000/api/salud`. La respuesta es:

```json
{"estado":"ok","servicio":"memoria-economica","rag_disponible":false}
```

`GET /api/openapi.json` describe el contrato. No se sirve todavía una página en
`/`, ni existen endpoints de conversación, historial, fuentes o gráficos. El
endpoint de salud no inicializa el cliente Groq ni lee `.env`. Finalizar con `Ctrl+C`.

## Recrear el entorno en Windows x64

Con acceso autorizado al repositorio privado:

```powershell
git clone https://github.com/Juandeleongarcia/memoria-economica-rag.git
cd memoria-economica-rag
```

Con Python 3.13.7 disponible, desde esa copia sin `.venv`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts\comprobar_entorno.py
```

El archivo de versiones incluye el índice oficial de PyTorch para la variante CPU.
Esta instalación descarga bibliotecas, pero no pesos de modelos ni fuentes
económicas. El bloqueo recoge versiones para este sistema; no contiene hashes de
distribuciones y no garantiza compatibilidad con otros sistemas operativos.

## Configuración histórica de Groq — inactiva

El archivo `.env` es privado y solo lo lee el cargador del cliente. La plantilla pública define
`GROQ_API_KEY` sin valor. La clave se introduce manualmente en el archivo privado,
sin enviarla al chat ni incluirla en código, frontend, documentación, capturas o
commits. En una nueva copia, crear `.env` manualmente
a partir de `.env.example` si no existe. No sobrescribir un `.env` ya configurado.

`cargar_configuracion_groq()` lee explícitamente `.env` mediante python-dotenv al
crear el cliente; admite UTF-8 con/sin BOM y no altera `os.environ`. No se lee al
importar módulos ni desde el endpoint de salud. La batería general de entorno
utiliza una clave ficticia y HTTP simulado. Las pruebas reales consumen cuota y
se ejecutan solo con los flags explícitos de `scripts/verificar_groq.py`.

Para verificar la exclusión sin mostrar el contenido:

```powershell
git check-ignore -v -- .env
```

## Alcance de las comprobaciones

`scripts/comprobar_entorno.py` verifica SQLite en memoria, FTS5, búsqueda FAISS,
una canalización sintética local de Sentence Transformers, la API FastAPI mediante
TestClient y el SDK Groq con transporte HTTP simulado. También comprueba PDF y
Excel mediante documentos sintéticos en memoria. La prueba FastAPI comprueba el
contrato de salud, OpenAPI, errores 404/405 y ausencia de Streamlit.

`scripts/comprobar_http_local.py` comprueba además Uvicorn por HTTP real en un
puerto temporal de localhost y detiene el proceso al terminar. Su último resultado
está en `docs/verificacion_http_local.json`.

No descarga ni ejecuta E5-small. La comprobación de Sentence Transformers valida
la biblioteca y PyTorch con un módulo local de vocabulario, no la calidad ni el
funcionamiento del modelo de embeddings definitivo. La prueba general de Groq es
simulada; el catálogo autenticado, cuatro consultas reales, tokens y latencias
se registran por separado en `docs/verificacion_groq_real.json` y `docs/groq.md`.

## Pruebas históricas del cliente Groq — fuera del flujo activo

Sin red ni credenciales reales:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_cliente_groq.py -v
```

Con solicitudes reales explícitas (el segundo comando realiza cuatro generaciones):

```powershell
.\.venv\Scripts\python.exe -B scripts\verificar_groq.py --catalogo
.\.venv\Scripts\python.exe -B scripts\verificar_groq.py --pruebas
```

Un solo modelo, sin herramientas, navegación ni fallback. Ante errores de conexión,
autenticación, timeout o cuota se devuelve un error técnico saneado; no se cambia
el modelo ni se activa un nivel de servicio premium.

## Restricciones del proyecto

- Un único LLM durante el funcionamiento del asistente.
- Recuperación sobre fuentes incorporadas previamente, sin búsqueda web ni APIs
  externas de información durante las consultas.
- Adquisición de fuentes independiente de la aplicación conversacional.
- Cifras y cálculos mediante código reproducible con procedencia.
- Abstención explícita cuando no haya evidencia suficiente.
- Secretos, entornos, modelos, datos pesados y salidas locales fuera de Git.

## Adquisición previa del corpus

Desde la raíz del proyecto:

```powershell
.\.venv\Scripts\python.exe -B scripts\adquirir_fuentes.py
.\.venv\Scripts\python.exe -B scripts\adquirir_fuentes.py --descargar
.\.venv\Scripts\python.exe -B scripts\auditar_fuentes.py --revalidar
```

El primer comando solo valida el catálogo; el segundo accede a fuentes públicas
y reutiliza descargas verificadas. No utiliza Groq ni claves. El tercero lee los
originales locales, comprueba hashes y calcula estadísticas sin Internet. Las
fuentes fallidas quedan explícitas en el manifiesto; no son información disponible.
Consultar [adquisición y límites](docs/adquisicion.md) y [esquema SQLite](docs/modelo_datos.md).
No se redistribuyen originales ni textos completos en GitHub: el repositorio
contiene código, catálogo, manifiesto y estadísticas, con condiciones de uso por fuente.

## Documentación técnica

Consultar [arquitectura](docs/arquitectura.md), [entorno](docs/entorno.md) y
`docs/verificacion_entorno.json`. El estado inicial con Streamlit se conserva en
`docs/historico/` y no describe el entorno vigente. La licencia del código propio y
las condiciones de los futuros materiales de terceros se decidirán antes de publicar.
## Revisión experimental de recuperación 5B

La [fase 5B](docs/fase5b/informe.md) compara preprocesamiento y E5 Small/Base.
Se conserva el índice estable: el prototipo contextualizado no acredita una mejora
global suficiente. Experimentos reanudables en `scripts/ejecutar_experimento_fase5b.ps1`;
pesos, JSONL y resultados con extractos permanecen privados e ignorados por Git.

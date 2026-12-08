# Motor conversacional con evidencia local

Implementación del 8 de diciembre de 2026. El enunciado oficial prevalece sobre la
guía metodológica y el ejemplo. Revisados las cuatro páginas del PDF, la metodología
y el código del ZIP. Se conservan las exigencias: único LLM; recuperación sobre
fuentes incorporadas; cálculos reproducibles; referencias; distinción nominal/real,
unidades y bases; respuesta parcial o abstención exacta. Los parámetros del ejemplo
(75 palabras, otro embedding, Ollama) son orientativos, no obligatorios. Sus datos
simulados no se utilizan. La demostración, sus cinco preguntas aleatorias y el Excel
se prepararán al completar la aplicación visual.

## Flujo y responsabilidades

```mermaid
flowchart TD
  U[Pregunta y parámetros del turno anterior] --> P[GPT OSS 120B: Plan validado]
  P --> C[Catálogo local: conceptos, alias y metadatos nativos]
  C --> N[SQLite: plantillas parametrizadas y snapshot de lectura]
  N --> M[Decimal: cálculos y tablas/gráficos deterministas]
  P --> R[E5 local + FAISS + FTS5 + RRF]
  R --> E[Extractos completos, diversidad, permisos por SHA y presupuesto]
  E --> G[Mismo GPT OSS 120B: afirmaciones y citas literales]
  G --> V[IDs, citas, cifras, anclas y revisión semántica con el mismo LLM]
  V --> S[Descartar lo no respaldado / respuesta parcial / abstención]
  M --> S
  S --> A[FastAPI o terminal; referencias y métricas]
```

El código reside en `src/memoria_economica/rag/motor/`:

| Módulo | Responsabilidad |
|---|---|
| `esquemas.py` | Plan, afirmaciones, revisión y contratos JSON Pydantic |
| `catalogo.py` | Alias, equivalencias justificadas, FTS5 en RAM sobre nombres/códigos nativos, fuentes explícitas |
| `cuantitativo.py` | Selección, observaciones, operaciones, faltantes y datos gráficos |
| `contexto.py` | Consultas por aspectos, permisos, ventanas literales y metadatos |
| `permisos.py` | Registro individual, comprobación previa a SDK y cuotas acumuladas persistentes |
| `validacion.py` | Comprobaciones deterministas y aceptación conservadora de juicios |
| `cuotas.py` | Presupuesto temporal, headers y consumo reportado |
| `conversaciones.py` | Estado privado, aislamiento, retención e idempotencia |
| `motor.py` | Orquestación sin agentes ni herramientas externas |
| `servicio.py` | Un hilo propietario de conexiones/modelo/índice por proceso |

El backend importa los contratos sin cargar el modelo ni leer `.env`. La primera
preparación crea el motor en su hilo propietario y llama a `Recuperador.preparar()`.
Las siguientes consultas reutilizan recursos. Dos operaciones como máximo pueden
estar en curso/cola; se rechaza sobrecarga con 429. No se comparte una conexión
SQLite entre hilos ni se ejecutan inferencias CPU dentro del event loop HTTP.

## Interpretación y catálogo

El Plan distingue histórica, cuantitativa, mixta, ambigua y fuera de ámbito.
Contiene territorios, indicadores, fechas, acontecimientos, fuentes, frecuencia,
operación y peticiones de tabla/gráfico. No contiene SQL, comandos, rutas ni herramientas.
Los campos son obligatorios (nullable cuando procede), con listas y longitudes
acotadas. `ninguna` representa correctamente una explicación sin operación numérica.

`config/conceptos_motor.json` incorpora **54 entradas y 192 alias normalizados**.
Se han mapeado explícitamente **84 identidades**, que alcanzan **22.345 series activas
y 350 territorios**. Hay conceptos de descubrimiento todavía sin equivalencia
general revisada (salarios, balanza comercial y materias primas): se ofrecen
definiciones nativas, no se inventa una equivalencia. Los **9.275 indicadores activos**
siguen siendo accesibles. El índice de metadatos conserva además identidades
históricas/inactivas (9.374 identidades y 20.230 códigos en total); encontrar un
código no garantiza que tenga observaciones vigentes para el filtro solicitado.

Se distinguen: consumo total/hogares/gobierno; inversión total/fija; cuenta corriente/
balanza comercial; deuda/saldo/gasto/impuestos centrales/generales; tipos oficial/
corto/largo; M0–M4; niveles, cuotas del PIB y tasas; energía, electricidad y renovables;
productividad por trabajador, empleo/población, pobreza por umbral y Gini. Las
equivalencias señalan descubrimiento conceptual; **no equivalen unidades ni bases**.

Las descripciones y códigos originales se buscan con FTS5 parametrizado en RAM,
sin duplicar la base económica. Las definiciones completas de GMD/HFS no se envían
al intérprete: solo sus identificadores. Los candidatos de los demás proveedores
se acotan a metadatos breves. No se transmite ninguna observación al interpretar.

## Ruta cuantitativa y compatibilidad

Se reutilizan `Consultas`, `variacion`, `resumen`, `capitalizar_tasas` y
`periodos_ausentes`. Se abre un snapshot de lectura para toda la operación. Las
consultas tienen plantillas fijas y parámetros enlazados. El LLM nunca elige una
cadena SQL ni calcula resultados.

Se respetan fuente y frecuencia explícitas. A falta de fuente, se prioriza Maddison
para PIB real por habitante histórico; para otras familias se prioriza WDI solo
cuando existe una única definición nativa WB. La elección se devuelve como
limitación/política visible. EPA selecciona ambos sexos y edad total. Si subsisten
unidades, sectores, frecuencias o dimensiones alternativas, se solicita aclaración.
No se sustituyen faltantes por otra fuente ni se empalman PPA2011/2021.

Las previsiones se excluyen por defecto y requieren solicitud explícita o un
seguimiento de una petición explícita anterior. Se conserva `estado` del dato,
incluido `no_clasificado`; no se convierte en observado. Se devuelven metodología,
escala, moneda, precios, base, PPA, edición, SHA del archivo y celda/fila/columna.
No se devuelve la ruta local.

La operación `disponibilidad` permite preguntar qué años existen sin inventar
fechas de entrada. SQL calcula primer/último periodo y conteo de valores vigentes
desde 1900, excluyendo nulos y previsiones por defecto. Se citan serie y extremos
con ID de observación, edición y SHA; cobertura no significa continuidad.

Las operaciones usan Decimal y protegen cero/negativos, frecuencia, ajuste,
dimensiones, edición y definición. CAGR exige extremos positivos y A/Q/M. Los
puntos porcentuales requieren niveles en %. El acumulado de tasas anuales se
capitaliza, no se suma, y requiere todos los periodos. No se sustituyen extremos
solicitados por otros disponibles. Media/mínimo/máximo se calculan sobre valores
presentes; la media es aritmética no ponderada y no representa un agregado territorial.

Hasta 600 puntos por serie, cuatro territorios y tres indicadores; se solicita
reducir el ámbito antes de truncar o agregar. Las tablas conservan valores Decimal
como texto y las gráficas incluyen puntos originales, fechas, unidades, estado,
fuente e ID. Los cálculos pueden representarse como barras con sus observaciones
de origen. No hay interpolación. Los identificadores int64 se serializan como
texto para evitar pérdida de precisión en JavaScript; los valores originales
también permanecen como texto, aunque el futuro gráfico use una conversión visual.

## Evidencia documental y validación

Se recuperan hasta cuatro extractos con consultas acotadas por aspectos y países.
Se conservan rankings, fragmento, título, autor (solo si confirmado), institución,
fecha, páginas físicas, offsets, método y URL original. El contexto selecciona
ventanas contiguas de hasta 1.000 caracteres, con frases completas; descarta
comienzos que pierden el sujeto, tablas/listados probables, bibliografías, avisos
legales y citas de terceros identificables. Máximo 1.800 caracteres por documento
y consulta. La selección puede perder evidencias útiles: no garantiza exhaustividad.

Se verifica el permiso por **SHA del archivo**, no por el nombre del proveedor.
El registro v2 `config/permisos_contexto.json` contiene las 242 decisiones, incluidas
denegaciones e incertidumbres: 106 concesiones de extractos remotos y 104 habilitadas
para nuevo contexto (dos saldos BIS antiguos no certificables). El cargador exige
booleanos explícitos: pertenecer al registro NO autoriza. Nuevas versiones quedan
denegadas hasta revisión. Consulte [auditoría individual](permisos_documentales.md).
Las condiciones originales prevalecen; no se presupone permiso para cada obra del
Banco Mundial/ADB/CEPAL ni para material de terceros. Las concesiones CC BY/IGO
requieren atribución y señalizar las síntesis/traducciones como elaboración propia;
esa advertencia se devuelve con las referencias. No se utilizan imágenes ni tablas
de terceros como contexto. Las exclusiones conservadoras reducen cobertura.

[Federal Reserve History](https://www.federalreservehistory.org/terms-of-use) exige
autorización para transmisión: sus textos no se envían. GMD y HFS tienen condiciones
específicas; sus cifras se consultan y calculan solo localmente, sin enviarlas al LLM.
El documento HFS Data Notes sí tiene concesión individual de hasta 1.000 palabras,
con crédito a Kurt Schuler; no se extiende a la base HFS ni al artículo Cato.
No se publican datos, textos completos ni respuestas con series en GitHub. Este
backend es académico y local; su código no concede derechos de redistribución del corpus.

Cada generación, revisión y reparación vuelve a contrastar permiso, identidad,
huella del texto y literalidad contra SQLite. La comprobación precede también a la
reutilización de caché. Los límites BIS/IMF/HFS se reservan atómicamente en
`data/processed/cuotas_extractos.sqlite3`, excluida de Git. No borrar este libro para
restaurar cuotas. Las tarjetas locales se entregan por separado y nunca se envían
al LLM, ni mediante resúmenes ni como historial. `/api/busqueda-local` no llama a Groq.
Las exclusiones textuales se aplican antes de cargar fragmentos tanto en el motor
como en el buscador general. No se reconstruye el índice.

Groq recibe la pregunta, metadatos breves, el plan anterior y únicamente extractos
autorizados; no documentos completos ni cientos de observaciones. Según
[Groq](https://console.groq.com/docs/your-data), las inferencias no se conservan
por defecto, pero hay excepciones de fiabilidad/abuso de hasta 30 días y metadatos
de uso retenidos. **No se ha comprobado ni activado ZDR**. `store=False` no garantiza
ausencia absoluta de retención. No enviar secretos o información personal.

El LLM genera hasta tres afirmaciones (contrato: máximo cuatro), con ID y cita
literal. El programa comprueba ID recuperado, subcadena literal, números idénticos
en la cita, referencias libres no autorizadas, instrucciones y anclas de atribución.
Después el mismo LLM revisa sujeto, tiempo, alcance, relación con la pregunta y
causalidad. Juicios ausentes/duplicados no aprueban. Se descartan afirmaciones
fallidas; no se rellena con conocimiento previo. El ranking no prueba suficiencia.
La revisión del mismo modelo es una ayuda, **no una garantía semántica**.

Una prueba real confundió una motivación de la autarquía con el Plan de 1959.
Se documentó y corrigió mediante frases completas, anclas cita/título y revisión
explícita de sujeto/tiempo; se añadió regresión. Las pruebas reales corregidas
rechazan afirmaciones que no pasan todos los controles. Subsiste riesgo residual
de atribuciones o causalidad erróneas; la evaluación humana final sigue pendiente.

## Estados, conversación y cuotas

Estados: `suficiente`, `parcial`, `insuficiente`, `ambigua`, `fuera_ambito`,
`error_tecnico`, `limite_uso`. La insuficiencia devuelve exactamente:
**No dispongo de evidencia suficiente para responder**. Los fallos de red,
autenticación o cuota no se presentan como falta de evidencia económica. Una
entidad territorial desconocida sin mención documental tampoco se presupone real.

El estado privado vive en `data/processed/conversaciones.sqlite3`, separado del
corpus, excluido de Git. Se conserva el último plan y pregunta para resolver
seguimientos, no las afirmaciones previas del asistente como evidencia. Se releen
originales. Límite: veinte turnos, cien conversaciones y siete días de retención;
purga al iniciar/crear conversación. UUID separan conversaciones y cada consulta
solo es accesible en la suya. Borrar una conversación elimina sus turnos.
La tabla privada `eventos` registra también intentos técnicos y de cuota con
métricas saneadas; se limita a mil registros y se elimina junto a la conversación.

Cada solicitud usa `solicitud_id`: repetir pregunta/ID devuelve la respuesta sin
otra llamada; cambiar pregunta con el mismo ID da 409. Ante cuota/error se pueden
reutilizar etapas de Groq completadas en memoria durante cinco minutos, solo si
el contenido y las instrucciones coinciden por hash. Evidencias y cifras se
recuperan de nuevo. El chat reutiliza el ID al repetir una pregunta fallida.

Usa una llamada para cifras; normalmente tres para historia/mixta (interpretar,
redactar y revisar). Puede haber menos si no hay evidencias/afirmaciones válidas.
No hay fallback. SDK sin reintentos; como máximo una reparación controlada de
formato `json_validate_failed` por turno, con el mismo modelo. 429 no provoca
reintentos en bucle: devuelve espera. El script de comprobación espera y reanuda
de forma explícita, como máximo tres intentos por caso.

Límites observados: headers de 1.000 solicitudes y 8.000 tokens; la referencia
gratuita publicada distingue 30 RPM, 1.000 RPD, 8.000 TPM y 200.000 TPD. Los límites
RPM/TPD y el plan de facturación no se certifican solo con esos headers. No se
activa ningún servicio de pago. El control local es por proceso y conservador:
ventana de 60 s, techo 7.800 tokens contabilizados/reservados y 28 solicitudes;
también considera headers. Estima tokens como bytes UTF-8/3,8, incluido esquema,
más 1.100 de reserva para salida y margen, contrastado con muestras reales. El
ajuste sustituye la estimación inicial /3,3 que podía provocar pausas innecesarias.
**No es un tokenizador exacto de GPT-OSS**. Se registran por separado
estimaciones y `usage` real. El servidor Groq sigue siendo la autoridad de cuota.

Las métricas incluyen etapas/latencias/tokens/headers públicos, cálculos, recuperación,
rechazos y juicios. No se registran prompts SDK crudos ni claves. `total_segundos`
es la duración del intento, sin esperas externas de cuota; las etapas reutilizadas
conservan sus métricas originales y se identifican como tales. Los errores HTTP
sin `usage` no permiten certificar su consumo. No presentar esa ausencia como cero
consumo facturado. La evaluación pública contiene solo métricas y decisiones,
sin series ni extractos completos.

## API local y comandos

```powershell
.\.venv\Scripts\python.exe -m uvicorn memoria_economica.backend.app:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
```

| Método | Ruta | Resultado |
|---|---|---|
| GET | `/api/salud` | Servicio HTTP y preparación |
| GET | `/api/estado` | Estado ligero sin cargar recursos |
| POST | `/api/preparar` | Preparación única del motor |
| GET | `/api/recursos` | Catálogo y recursos preparados |
| GET | `/api/openapi.json` | Contratos y endpoints |
| POST | `/api/conversaciones` | UUID de conversación nueva |
| GET / DELETE | `/api/conversaciones/{cid}` | Historial acotado / eliminación |
| POST | `/api/preguntas` | Respuesta, evidencia, cálculo, tablas/gráficos y métricas |
| GET | `/api/conversaciones/{cid}/consultas/{qid}` | Respuesta guardada |
| GET | Ruta anterior + `/referencias`, `/tablas`, `/graficos` | Datos de la consulta |

Ejemplo PowerShell (IDs reales devueltos en tiempo de ejecución):

```powershell
$baseRag = 'http://127.0.0.1:8000'
$conversacionRag = Invoke-RestMethod -Method Post -Uri "$baseRag/api/conversaciones"
$solicitudRag = @{ conversacion_id=$conversacionRag.conversacion_id; solicitud_id=[guid]::NewGuid().ToString(); pregunta='PIB real por habitante de España en 1900 según Maddison' }
$resultadoRag = Invoke-RestMethod -Method Post -Uri "$baseRag/api/preguntas" -ContentType 'application/json; charset=utf-8' -Body ([System.Text.Encoding]::UTF8.GetBytes(($solicitudRag | ConvertTo-Json)))
$resultadoRag.respuesta
```

La pregunta está limitada a 1.600 caracteres; cuerpo HTTP a 12 KB, sin chunked.
Pydantic rechaza campos extra/UUID inválidos; los errores no reflejan el input.
Host, cliente y Origin deben ser locales y del mismo origen. No CORS global, ni
rutas arbitrarias, ni SQL/comandos del cliente. El puerto no debe exponerse como
servicio multiusuario: UUID e aislamiento local no sustituyen autenticación remota.
El backend queda preparado para un frontend del mismo origen, todavía no construido.

```powershell
.\.venv\Scripts\python.exe scripts\chat_rag.py
.\.venv\Scripts\python.exe scripts\chat_rag.py --pregunta "PIB real por habitante de España en 1900 según Maddison" --json
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\python.exe scripts\comprobar_http_local.py
# Estas dos comprobaciones realizan llamadas reales; consumen cuota de Groq:
.\.venv\Scripts\python.exe scripts\comprobar_motor_real.py
.\.venv\Scripts\python.exe scripts\comprobar_api_rag.py
```

## Actualización y limitaciones

Detener el backend antes de incorporar cambios; ejecutar los scripts establecidos
de procesamiento y actualización de índices, validar y reiniciar. El arranque
reutiliza el índice vigente; no genera embeddings ni descarga nada. Nuevos códigos
requieren refrescar el catálogo al reiniciar; nuevas equivalencias/permisos se añaden
en config y se prueban. Si el recuperador detecta un índice obsoleto se informa de
error técnico. No se reconstruye silenciosamente ni se usa una copia desactualizada.

No se ofrece SQL libre, agregación territorial inventada, conversión monetaria/PPA,
ponderaciones implícitas, anualización automática ni interpolación. Algunas series
complejas BoE/BdE conservan lectura literal pero bloquean cálculos hasta revisión de
unidades. El descubrimiento nativo no garantiza desambiguación automática. Quedan
pendientes la interfaz visual, evaluación conversacional extensa, revisión humana
de cobertura/atribuciones y ampliación justificada de permisos/equivalencias.

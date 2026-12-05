# Integración de GroqCloud

Fecha de consulta y pruebas: **5 de diciembre de 2026**.
Modelo único seleccionado: **`openai/gpt-oss-120b`**, mediante GroqCloud.
No se utiliza la API de OpenAI ni un modelo alternativo automático.

## Conexión y archivo privado

La lectura está implementada mediante `python-dotenv.dotenv_values`, con ruta
explícita relativa a la raíz del proyecto, codificación UTF-8 con/sin BOM e
interpolación desactivada. No depende del directorio de trabajo, no exporta la
clave a `os.environ` y una variable de entorno vacía no sobrescribe el archivo.
El TOML público indica `archivo_env = ".env"`.

La incidencia inicial era una extensión oculta: la copia recién guardada era
`.env.txt`; `.env` seguía siendo la plantilla vacía. Se verificó únicamente la
presencia de la variable y se renombró la copia a `.env`, sustituyendo la plantilla
sin modificar ni mostrar el contenido privado. `.env`, `.env.*` y `*.env` están
excluidos de Git. La clave no se incluye en pruebas, documentación ni informes.

El catálogo autenticado devolvió **HTTP 200**. La inferencia del modelo seleccionado
también funcionó en las cuatro consultas. `docs/catalogo_groq.json` conserva solo
fecha, estado e identificadores públicos, sin cabeceras de autorización.

## Modelos visibles en la cuenta y elección

El catálogo muestra 11 modelos activos. Para generación general se compararon
documentalmente estos candidatos:

| Modelo | Español, interpretación y evidencias | JSON estricto | Estabilidad y decisión |
|---|---|---|---|
| GPT-OSS 120B | Multilingüe; mayor capacidad esperada para interpretación y síntesis. Las cuatro pruebas del proyecto se hicieron con este modelo. | Sí | Producción; seleccionado |
| GPT-OSS 20B | Multilingüe y más rápido según el proveedor; no se ha medido su calidad económica en este proyecto. | Sí | Producción; no configurado como respaldo |
| Qwen 3.8 27B | Multilingüe y con razonamiento; la multimodalidad no es necesaria en esta fase. | Sí | Preview; menor estabilidad de disponibilidad |

Los otros ocho visibles son Whisper (dos modelos de audio), Orpheus (dos de voz),
dos Prompt Guard, GPT-OSS Safeguard y Allam 2 7B. Son alternativas especializadas
o menos apropiadas para el asistente económico en español. Llama 3.1 8B y Llama
3.3 70B no aparecen en el catálogo de esta cuenta; no se asumen accesibles por
estar mencionados en ejemplos o documentación anterior.

Visibilidad no equivale por sí sola a permiso de inferencia. Solo se ha confirmado
con generaciones reales **GPT-OSS 120B**; los demás se identifican como visibles,
no como modelos probados. No se realizó un benchmark comparativo entre modelos.

Se priorizó 120B por su condición de producción, salidas estrictas y capacidad
documentada, con la misma cuota pública que 20B. Groq anuncia aproximadamente
500 tokens/s para 120B y 1000 para 20B: son cifras del proveedor, no mediciones de
esta aplicación. La ficha de 120B declara contexto de 131.072 tokens; la cuota
gratuita de tokens es un límite práctico mucho menor. La prueba en español es
prometedora, pero no garantiza fidelidad o corrección para cualquier pregunta.

## Límites públicos y límites observados

Tabla pública consultada el 05/12/2026:

| Modelo | Solicitudes/minuto | Solicitudes/día | Tokens/minuto | Tokens/día |
|---|---:|---:|---:|---:|
| openai/gpt-oss-120b | 30 | 1.000 | 8.000 | 200.000 |
| openai/gpt-oss-20b | 30 | 1.000 | 8.000 | 200.000 |
| qwen/qwen3.8-27b | 30 | 1.000 | 8.000 | 200.000 |
| openai/gpt-oss-safeguard-20b | 3 | 1.000 | 2.000 | 200.000 |

**Comprobado en respuestas reales de esta cuenta para 120B:**

- `x-ratelimit-limit-requests: 1000`: solicitudes por día.
- `x-ratelimit-limit-tokens: 8000`: tokens por minuto.
- Tras las cuatro generaciones, solicitudes restantes: 996 en esa instantánea.

**No confirmado directamente para la cuenta:** 30 solicitudes/minuto y 200.000
tokens/día proceden de la tabla pública, no de las cabeceras recibidas. No se
inspeccionó el panel privado de límites/facturación. Los límites son por
organización y pueden variar; para confirmar todos los valores exactos debe
consultarse el panel de límites de la cuenta. Las cifras de otros modelos también
son públicas, no cuotas medidas con inferencia en esta cuenta.

No se activaron planes ni se modificó facturación. El cliente usa servicio estándar
`on_demand`, sin Flex, Performance, Batch ni selección automática de nivel. No
existe un parámetro de la API que certifique por sí solo el plan gratuito: el
acceso real y las cabeceras son la evidencia registrada. No se probaron límites
provocando una ráfaga de solicitudes.

## Cliente y comportamiento

Código modular: `src/memoria_economica/llm/`:

- `configuracion.py`: configuración inmutable; clave `SecretStr`, excluida del repr.
- `cliente.py`: catálogo, texto y JSON Schema estricto; métricas públicas.
- `errores.py`: errores saneados de configuración, autenticación, permisos,
  conexión, timeout, límite de uso, solicitud, servicio y respuesta.

El modelo se toma del TOML una sola vez por instancia. No se puede cambiar en una
llamada ni se sustituye ante errores. Se desactivan herramientas (`tool_choice=none`)
y no se envían `tools`, funciones, navegación, búsqueda ni herramientas de Groq.
No se siguen redirecciones ni proxies ambientales. El destino es `https://api.groq.com`.

Parámetros: temperatura 0, razonamiento bajo, salida máxima 1.024 tokens,
timeout de lectura 30 s y conexión 10 s. Entrada limitada a 12.000 caracteres como
control local, no como tokenizador exacto. Los reintentos automáticos del SDK están
desactivados: ante 429 se informa de `retry-after` si es válido; el llamador debe
esperar, sin cambiar modelo o plan. No se confunde un fallo técnico con ausencia
de evidencia.

Las respuestas estructuradas usan `strict=true` y se validan además con Pydantic.
Se rechazan respuestas truncadas, modelo inesperado o llamadas a herramientas.
La adherencia a JSON no garantiza que los campos sean semánticamente correctos.
No se guardan razonamientos internos, peticiones completas del SDK ni errores
crudos. Las métricas solo conservan tokens, latencia, modelo y cabeceras de cuota
permitidas; los logs HTTP del cliente están desactivados.

El cliente es síncrono. Una futura ruta asíncrona de FastAPI deberá invocarlo en
un threadpool; el endpoint de salud sigue sin cargar secretos ni conectar con Groq.
La incorporación a una conversación RAG permanece pendiente.

## Resultados reales

Registro: `docs/verificacion_groq_real.json`. Todos los casos usaron el mismo modelo.

| Caso | Resultado | Latencia de petición | Entrada | Salida | Total |
|---|---|---:|---:|---:|---:|
| Español | Texto fluido en español; revisión humana | 0,2716 s | 105 | 62 | 167 |
| Interpretación | JSON correcto: desempleo, España, 2008-2015, serie temporal | 0,6848 s | 367 | 162 | 529 |
| Evidencias | Datos simulados, caída del 5 %, referencias E1/C1 y sin atribuir causalidad | 0,5922 s | 301 | 138 | 439 |
| Abstención | Frase literal exigida, sin añadidos | 0,5569 s | 127 | 37 | 164 |

Total: **900 tokens de entrada, 399 de salida, 1.299 reportados por Groq**.
Latencia media: **0,5264 s**; rango: **0,2716-0,6848 s**. Son cuatro mensajes cortos,
no una estimación estadística ni una latencia del futuro RAG completo.

Puerto Claro es ficticio. El cálculo del -5 % se realizó con Decimal en Python y
se entregó al modelo junto con las evidencias: no se le delegó el cálculo. El
comprobador inicial solo reconocía el guion ASCII; la respuesta contenía un signo
negativo Unicode equivalente. Se corrigió la comprobación, se preservó el texto
original y se añadió una regresión sin repetir la llamada.

Pruebas locales adicionales: **12 tests unittest correctos**, sin red ni credenciales
reales. Cubren carga y BOM, variable ambiental vacía, errores 401/403/429/400/500,
timeout y conexión, ausencia de reintentos/herramientas, modelo único, esquema
inválido, truncamiento y protección de métricas. Los errores fueron simulados,
no provocados contra el servicio real.

## Repetir las comprobaciones

Sin consumir cuota ni cargar la clave real:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_cliente_groq.py -v
```

Con solicitudes reales explícitas y consumo de la cuota de la cuenta:

```powershell
.\.venv\Scripts\python.exe -B scripts\verificar_groq.py --catalogo
.\.venv\Scripts\python.exe -B scripts\verificar_groq.py --pruebas
```

El segundo comando consulta el catálogo y realiza cuatro generaciones. Los
informes no contienen secretos. La batería general de entorno sigue usando HTTP
simulado; no realiza estas llamadas reales automáticamente.

## Fuentes primarias consultadas

- [Modelos Groq](https://console.groq.com/docs/models).
- [Límites y significado de cabeceras](https://console.groq.com/docs/rate-limits.md).
- [GPT-OSS 120B](https://console.groq.com/docs/model/openai/gpt-oss-120b).
- [GPT-OSS 20B](https://console.groq.com/docs/model/openai/gpt-oss-20b).
- [Qwen 3.8 27B](https://console.groq.com/docs/model/qwen/qwen3.8-27b).
- [Salidas estructuradas](https://console.groq.com/docs/structured-outputs).
- [Errores](https://console.groq.com/docs/errors).

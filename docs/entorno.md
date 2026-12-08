# Entorno vigente: backend FastAPI y frontend web

Actualización: 5 de diciembre de 2026. Arquitectura web: 3 de diciembre.
Preparación inicial: 25 de noviembre de 2026.

## Cambio de arquitectura

Streamlit se sustituye por HTML, CSS y JavaScript en el navegador, FastAPI en el
backend y Plotly.js para los gráficos futuros. Consultar `arquitectura.md`.

Solo se ha desarrollado el endpoint de salud. La interfaz definitiva, Plotly.js,
el RAG siguen pendientes. El corpus real ya se ha adquirido; consultar `adquisicion.md`.
El cliente modular Groq, con GPT-OSS 120B,
está implementado y probado con cuatro consultas reales; consultar `groq.md`.
Los documentos
del 25/11 se conservan en `historico/` y no describen el entorno actual.

## Python y dependencias

- CPython 3.13.7 x64, Windows, entorno exclusivo `.venv`.
- `include-system-site-packages = false`; Python global no se modifica.
- Instalar mediante `.venv/Scripts/python.exe -m pip`.
- 15 dependencias directas fijadas en `pyproject.toml`.
- `requirements.lock`: 66 versiones, incluidas transitivas y herramientas; el
  paquete local editable `memoria-economica 0.1.0` se instala aparte.
- SQLite 3.50.4 y FTS5 incluidos en Python; no se instala un paquete `sqlite3`.
- PyTorch CPU utiliza `https://download.pytorch.org/whl/cpu`.

| Dependencia directa | Versión | Responsabilidad |
|---|---|---|
| faiss-cpu | 1.16.0 | Recuperación vectorial |
| fastapi | 0.165.1 | API HTTP |
| fonttools | 4.69.1 | Interpretación de fuentes embebidas en PDF reales |
| groq | 1.7.0 | SDK oficial del LLM |
| httpx | 0.28.1 | Transporte y pruebas locales |
| numpy | 2.5.5 | Vectores y matrices |
| openpyxl | 3.1.5 | Excel XLSX |
| pandas | 3.1.1 | Preparación tabular |
| pydantic | 2.14.4 | Contratos de la API |
| pypdf | 7.1.1 | PDF |
| python-dotenv | 1.2.4 | Carga explícita de configuración privada |
| sentence-transformers | 6.3.0 | Canalización de embeddings |
| torch | 2.15.0+cpu | Inferencia en CPU |
| truststore | 0.10.5 | Validación TLS nativa en adquisición; ya estaba instalada |
| uvicorn | 0.54.0 | Servidor ASGI local |

FastAPI 0.165.1 admite Python 3.11 o superior y es compatible con Starlette 1.10.0,
Pydantic 2.14.4 y AnyIO 4.16.0 ya instalados. Uvicorn y Pydantic pasan a ser
dependencias directas. FastAPI incorpora `opentelemetry-api 1.45.3` como dependencia
transitiva: no se configura un SDK, exportador ni envío de telemetría.

Se retiraron Streamlit y 17 dependencias que solo utilizaba, comprobando antes el
grafo de requisitos del nuevo proyecto: altair, attrs, charset-normalizer,
itsdangerous, jsonschema, jsonschema-specifications, pillow, protobuf, pyarrow,
pydeck, python-multipart, referencing, requests, rpds-py, urllib3, watchdog y
websockets. Las bibliotecas compartidas necesarias se conservaron. No se realizó
una actualización general de las demás dependencias.

## Comprobaciones realizadas

`scripts/comprobar_entorno.py` genera el registro vigente:

```powershell
.\.venv\Scripts\python.exe -B scripts\comprobar_entorno.py --informe docs\verificacion_entorno.json
```

Las **seis comprobaciones agrupadas han pasado**:

| Prueba | Resultado y alcance |
|---|---|
| SQLite y FTS5 | SQL parametrizado, MATCH y bm25 en memoria: correctos |
| FAISS | Vecino esperado y serialización en memoria: correctos |
| Sentence Transformers/PyTorch | BoW sintético y normalización en CPU: correctos |
| FastAPI | Salud JSON 200, errores 404/405, OpenAPI y ausencia de Streamlit: correctos |
| Groq | SDK con HTTP simulado: correcto, sin llamadas reales |
| Formatos/dotenv | PDF, XLSX, pandas y cadena dotenv sintéticos: correctos |

También se ejecutó `scripts/comprobar_http_local.py`: arrancó Uvicorn en
`127.0.0.1` con un puerto temporal, consultó `/api/salud` por HTTP real y detuvo su
proceso al terminar. Respondió **HTTP 200** con `rag_disponible=false`.
El registro está en `verificacion_http_local.json`. Se puede repetir con:

```powershell
.\.venv\Scripts\python.exe -B scripts\comprobar_http_local.py
```

`pip check` finaliza sin conflictos. El paquete local sigue instalado en modo
editable y encuentra el backend y los módulos reorganizados del RAG.

## Límites de las pruebas

La batería sintética no lee `.env` ni utiliza una clave real. La verificación real
de Groq se ejecutó por separado, con lectura privada mediante python-dotenv, sin
mostrar ni registrar el valor. Esta batería no descarga E5-small ni fuentes. La prueba BoW no
acredita funcionamiento ni calidad de E5. La salud HTTP no acredita un RAG útil.
No hay HTML, estilos, JavaScript o Plotly.js implementados ni prueba de navegador.

Se conserva el aislamiento del entorno y el bloqueo de versiones para Windows
x64/Python 3.13.7. No hay hashes de distribuciones ni una segunda reinstalación
limpia verificada; el lock no garantiza compatibilidad universal. No se instala
un framework de frontend, npm, Plotly para Python ni extras innecesarios de FastAPI.

## Credenciales, red y Git

`.env` sigue excluido mediante `.gitignore`; solo se lee desde el cargador explícito
del cliente. Se normalizó el nombre de la copia guardada como `.env.txt`,
sustituyendo la plantilla vacía sin mostrar ni cambiar la credencial.
La plantilla `.env.example` es versionable. Las claves no deben llegar al frontend.
La antigua exclusión `.streamlit/secrets.toml` se mantiene como protección de
archivos heredados, aunque la carpeta de configuración y Streamlit se han retirado.

El backend mínimo no lee `.env` ni `config/configuracion.toml`, no consulta modelos,
no inicializa bases de datos y no sirve el árbol del repositorio. La configuración
TOML declara la arquitectura; no se presenta como configuración ya consumida.

Las comprobaciones de FastAPI/TestClient y HTTP necesitan comunicación interna
local en Windows. En una sesión restringida puede hacer falta permitirla; desde
PowerShell normal no se requieren cambios globales. No se establece comunicación
externa durante las pruebas. La rama Git de trabajo es `main`; el repositorio
privado es `https://github.com/Juandeleongarcia/memoria-economica-rag`.

## Historial e incidencias

- La fase original recuperó `ensurepip` usando `.cache/tmp` por permisos del
  temporal de sesión; se conserva ese temporal local para las comprobaciones.
- La prueba antigua AppTest dependía de conexiones internas de asyncio. Ahora
  se ha sustituido por FastAPI TestClient; ya no hay dependencia de Streamlit.
- La importación de Sentence Transformers ya utiliza la ruta vigente del módulo
  sintético BoW. No ha sido necesario cambiar las versiones de embeddings.
- El registro original y el lock anterior se preservan en `historico/` antes de
  generar los resultados actuales. Los informes anteriores que citan Streamlit
  son históricos y quedan sustituidos como descripción de arquitectura.

La política acordada sigue siendo hacer pruebas pequeñas durante el desarrollo y
una evaluación exhaustiva al finalizar, corrigiendo y documentando errores.

## Integración Groq del 05/12/2026

No se añadieron dependencias: Groq, python-dotenv, HTTPX y Pydantic ya estaban
instalados. El módulo `src/memoria_economica/llm/` sustituye al marcador `rag/llm/`.
En aquella fase se mantenían 65 versiones fijadas más el paquete local. El registro del entorno
del 03/12 se conserva en `historico/verificacion_entorno_2026-12-03.json`.

Doce pruebas locales del cliente han pasado. El catálogo autenticado devolvió
HTTP 200 y las cuatro generaciones reales consumieron 1.299 tokens, con latencia
media de petición de 0,5264 s. Son pruebas pequeñas con datos sintéticos; no validan
un RAG completo. El detalle de cuotas, limitaciones e incidencias está en `groq.md`.

La primera repetición general se interrumpió durante las importaciones de la
biblioteca de embeddings tras el diagnóstico de 45 s. Se amplió ese umbral a
120 s y las seis comprobaciones finalizaron correctamente, sin reinstalar paquetes
ni descargar modelos. Ese umbral es de diagnóstico, no el timeout del cliente Groq.

## Preparación de GitHub del 05/12/2026

GitHub CLI 2.106.1 se instaló mediante el paquete oficial `GitHub.cli` de WinGet,
con verificación del hash del instalador. El usuario completó la autorización en
el navegador; no se incluyen tokens ni archivos de autenticación en el proyecto.

El repositorio se creó como privado en la cuenta `Juandeleongarcia`. Antes del
primer commit se revisaron las exclusiones y se compararon los archivos candidatos
contra la credencial real y patrones de secretos, sin imprimir sus valores.
`.env.example` es la única plantilla de entorno pública y no contiene valores.
La revisión también excluye copias `.env.txt`, temporales, credenciales, entornos,
cachés y posibles copias de los originales docentes. Los registros históricos
conservan el estado de cada fase y no deben confundirse con el estado actual.

## Adquisición real del 05/12/2026

Se añadió `fonttools==4.69.1` exclusivamente a `.venv` para leer fuentes CFF de
los PDF reales. `truststore==0.10.5` ya estaba instalada y pasa a dependencia directa
para la validación TLS nativa de las descargas, sin modificar globalmente SSL ni
el cliente Groq. Se mantienen 15 dependencias directas y 66 versiones bloqueadas.
`pip check` y las seis comprobaciones generales vuelven a pasar. El corpus se
documenta y mide separadamente en `adquisicion.md`; E5 continúa sin descargarse.

La primera ejecución de regresión en sesión restringida se bloqueó al crear los
sockets internos de FastAPI TestClient; se interrumpió ese proceso y se repitió
con acceso a localhost, sin modificar el backend. Las pruebas que crean temporales
usan `.cache/tmp` cuando los temporales de Windows no son escribibles en la sesión.

Referencias: [pruebas de FastAPI](https://fastapi.tiangolo.com/tutorial/testing/),
[servidor ASGI](https://fastapi.tiangolo.com/deployment/manually/) y
[paquete FastAPI](https://pypi.org/project/fastapi/).

## Ampliación del corpus: punto de control

Sin nuevas bibliotecas en esta ampliación. Se reutilizan openpyxl, pandas, pypdf,
httpx, truststore y bsdtar de Windows para el DTA de ETD. Las 34 regresiones pasan
con temporales en `.cache/tmp`; `pip check` no detecta conflictos. Las seis pruebas
de infraestructura pasan en `verificacion_entorno_ampliacion.json`. El sandbox
bloqueó los sockets internos de TestClient; se interrumpió esa ejecución y se
repitió autorizadamente con localhost. No se descargó E5 ni se llamó a Groq.

## Cierre del refuerzo histórico

Se añaden `cryptography==51.0.1` y `xlrd==2.0.2` para PDF públicos AES con
permiso de copia y los XLS originales de la historia monetaria española. Sus
transitivas son cffi 2.1.1 y pycparser 3.12. La instalación editable local se
actualiza sin resolver dependencias ni modificar Python global: 17 directas y
70 versiones fijadas. Pasan 40 regresiones, seis comprobaciones y pip check.

El OCR usa Windows.Media.Ocr con es-ES ya instalado y Poppler; no se descarga
ningún idioma ni modelo. El extractor alternativo pdfplumber 0.11.9 / pdfminer.six
20251230 se ejecutó en el runtime documental de Codex, separado de `.venv`; las
versiones se registran en el manifiesto. El script opcional exige un intérprete
con esas bibliotecas y un PDF local del proyecto, nunca lee credenciales ni red.
La portabilidad de este OCR a otros sistemas no está comprobada.

## Construcción SQLite y documental

Se declara directamente `tokenizers==0.23.3`, que ya estaba instalado como
transitiva: 18 dependencias directas declaradas y 70 versiones en el lock, sin
instalar nuevas bibliotecas en esta fase. Se reutiliza Python 3.13.7 y SQLite
3.50.4 del entorno del proyecto. El tokenizador E5 fijado es vocabulario, sin pesos
ni inferencia. Las pruebas se ejecutan con TMP/TEMP dentro de `.cache` cuando el
temporal del sandbox de Windows no permite escribir. No se modifica Python global.

## Recuperación semántica e híbrida

La fase posterior reutiliza las mismas 18 dependencias directas y el lock de
70 paquetes: no instala bibliotecas adicionales. Se descargan explícitamente los
pesos safetensors y archivos de configuración de E5 a `models/`, excluidos de Git.
La revisión coincide con el tokenizador de la fase anterior. Sentence Transformers
6.3.0, Transformers 5.24.1, PyTorch 2.15.0+cpu y FAISS CPU 1.16.0 ejecutan
inferencia y persistencia reales. Los resultados están en `rendimiento_e5.json`,
`comprobacion_modelo_e5.json` y `estado_recuperacion.md`.

La memoria se mide con `GetProcessMemoryInfo` de Windows mediante ctypes, sin
añadir psutil. Son working set y pico del proceso, no memoria total del equipo.
Las latencias frías, las pruebas concurrentes con la carga y las búsquedas calientes
deben interpretarse por separado. La IO de FAISS usa callbacks para rutas Unicode.


## Aplicación web local (08/12/2026)

Se conserva Python3.13.7 y el entorno existente. No se instalan dependencias Python
ni paquetes npm en esta fase: FastAPI, Uvicorn, httpx y las demás dependencias ya
están fijadas en el lock. Plotly Basic4.3.1, idioma español y licencia MIT se
incorporan como recursos JavaScript oficiales locales; sus hashes se verifican
al arrancar. No se instala Plotly para Python ni se usa CDN en las consultas.

`iniciar_app.bat --comprobar` valida venv, modelo local, SQLite, FAISS, permisos,
configuración y recursos estáticos sin inferir, descargar o reconstruir. El BAT
normal prepara el motor automáticamente y abre el navegador. Las pruebas nuevas
y recorridos reales están en [pruebas web](pruebas_web.md).

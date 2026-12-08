# Aplicación web de La Memoria Económica

Estado: operativa en localhost, revisada el 08/12/2026. La evaluación intensiva
de la calidad del RAG queda para la siguiente fase con el usuario.

## Inicio y cierre

`iniciar_app.bat` funciona por doble clic o desde cualquier directorio: localiza su
propia carpeta y ejecuta el Python de `.venv`. Comprueba SQLite, puntero e índice
FAISS, archivos del modelo local, registro de permisos, configuración del único
LLM, interfaz y hashes de Plotly. No muestra ni registra la clave.

Inicia Uvicorn con un trabajador en `127.0.0.1:8000`, sin autoreload ni logs de
peticiones. Un hilo espera la salud HTTP y llama a `POST /api/preparar`; abre el
navegador después de la preparación. El motor conserva un único hilo propietario
de SQLite, E5, FAISS y Groq. La preparación es idempotente por proceso: no ingiere,
no genera embeddings y no llama al LLM. La interfaz también prepara o reintenta
si se abre directamente la URL. El arranque frío puede tardar varios minutos en
comprobar/cargar recursos; el tiempo depende del disco y memoria disponibles.

Si ya existe el servicio reconocido en ese puerto, lo reutiliza. Otro programa
produce un mensaje de conflicto. `--puerto 8001` cambia el puerto; `--sin-navegador`
evita abrir una pestaña; `--comprobar` valida archivos sin arrancar el servicio.

Desde la raíz, PowerShell:

```powershell
& .\.venv\Scripts\python.exe -B scripts\iniciar_app.py
```

Mantener abierta la consola. **Ctrl+C** inicia el cierre de Uvicorn, el ciclo de
vida de FastAPI cierra los recursos del motor y el lanzador termina. Cerrar solo
el navegador deja el servidor funcionando. No hay un endpoint público de apagado.

## Uso y presentación

- Portada blanca: «¿Qué quieres investigar hoy?» y cuadro de preguntas. Sin
  cifras, tarjetas sugeridas ni textos promocionales. Las estadísticas reales
  permanecen en la información del proyecto.
- Barra lateral contraíble: nombre/logo, nueva conversación, historial y papelera.
  **Más herramientas**, en la parte inferior, abre explorador, biblioteca y proyecto.
- En conversación, las preguntas se distinguen de las respuestas y el compositor
  pasa al pie. Enter envía y Mayús+Enter permite varias líneas. Envíos concurrentes
  desde la misma interfaz se bloquean; la solicitud pendiente conserva su UUID.
- La pregunta se guarda en la sesión del navegador y se conserva ante conexión,
  timeout o cuota. El reintento reutiliza el UUID. Al recargar y recuperar un turno
  ya completado, se reconcilia por identificador: no aparece una segunda copia.
- La carga solo indica que hay una petición real en curso. No simula fases ni
  muestra objetos JSON, trazas o respuestas internas.
- Claro/oscuro con preferencia local; diseño adaptable y navegación por teclado.
  En móvil hay cierre explícito de la barra y el panel de fuentes ocupa la pantalla.

## Historial y privacidad local

Se utiliza la SQLite privada de conversaciones ya existente, separada del corpus.
Se conservan los límites de veinte turnos, siete días y cien conversaciones.
Eliminar mueve a una papelera recuperable durante 24 horas; restaurar devuelve la
conversación al historial. Se aplica también la retención general, por lo que la
papelera no amplía esos límites. Los borradores/peticiones pendientes se guardan
en `sessionStorage`; solo la preferencia visual usa `localStorage`.

El aislamiento se basa en los identificadores y contratos locales existentes.
No es un servicio multiusuario autenticado ni está preparado para publicarse en
Internet. Los usuarios del mismo perfil/equipo pueden ver el historial local.
Se recomienda un perfil de navegador limpio para la demostración: se observó una
extensión AITOPIA ajena al proyecto en Chrome. No se utilizó esa extensión ni sus
modelos; las comprobaciones del corpus se hicieron en el navegador integrado.

## Explorador determinista y exportaciones

Permite territorio, indicador, fuente, intervalo, definición exacta de serie y
comparación compatible. La disponibilidad se calcula desde las observaciones
activas; mínimo/máximo temporal no significan continuidad. Las consultas son
parametrizadas, de solo lectura y con instantánea de lectura, sin Groq ni SQL libre.

Se admiten de una a cuatro series por petición, máximo 600 puntos por serie, años
1900–2099. El cliente presenta una comparación entre dos territorios. Los catálogos
se acotan a 50 indicadores/fuentes o 600 territorios; se debe concretar la búsqueda
cuando hay más resultados. Se validan unidades, metodología y compatibilidad
mediante las funciones existentes. No se convierten unidades ni se empalman fuentes.

Tablas y CSV mantienen los decimales como texto. Los identificadores int64 viajan
como cadenas para evitar pérdida de precisión en JavaScript. Plotly convierte
valores a números únicamente para dibujar; no recalcula resultados económicos.
Las tablas muestran ausencias sin inventar observaciones. Para frecuencia anual,
trimestral o mensual se añaden posiciones de calendario nulas. Las frecuencias
diarias o irregulares se dibujan como puntos; no se presupone calendario económico.
Los intervalos muy grandes se interrumpen sin interpolar.

Las previsiones se excluyen por defecto y, si se solicitan, se representan en otra
traza discontinua con su estado. Un intervalo de un año se muestra mediante barras.
Se incluyen unidades, periodos, título/indicador y fuente. El origen abre referencias
con edición, localizador, metodología y observación cuando existen.

**Exportación positiva inicial: solo `mpd_2023`**, cuya licencia CC BY 4.0 ya está
verificada en el catálogo. CSV y PNG añaden atribución a Maddison Project Database
2023, Bolt y van Zanden (2024), y licencia. El CSV usa BOM, separador punto y coma,
valores exactos y protección frente a fórmulas. Al importar en una hoja de cálculo,
seleccionar tipo Texto para conservar todos los dígitos: el archivo CSV no puede
evitar el redondeo automático del programa externo. El servidor reconsulta la serie y
comprueba la autorización: ocultar un botón no es la única protección del CSV.
La copia de respuesta conserva citas/avisos e incluye únicamente tablas exportables.

Las demás fuentes permiten la consulta privada conforme al control existente;
sus descargas permanecen bloqueadas hasta una revisión específica. Esto no es una
afirmación de que todas prohíban exportar. No se ofrece descarga de PDFs ni de
textos íntegros del corpus. El usuario sigue sujeto a las condiciones de cada fuente.

## Evidencias y biblioteca

El panel numera las evidencias utilizadas. Presenta, cuando existen, autor,
institución, título, página física PDF, URL original, extracto permitido, unidad,
periodo, estado, fórmula, observaciones utilizadas, localizador y huella del archivo.
Las referencias de consulta exclusivamente local se agrupan aparte y se explica
que no respaldan la síntesis ni se han enviado a Groq.

`publicacion.py` vuelve a aplicar los permisos vigentes al recuperar respuestas
guardadas. Si una evidencia textual de una síntesis antigua ya no tiene permiso
remoto, se retiene esa síntesis completa; no se intenta eludir la restricción
mediante una transformación. El motor mantiene su control previo a Groq, sin
modificar `permisos_contexto.json`.

La biblioteca reutiliza FAISS, FTS5, E5 y fusión existentes, sin LLM. Filtra por
idioma, ámbito editorial territorial y años. Devuelve únicamente metadatos y
extractos permitidos para consulta privada. Algunos resultados solo incluyen la
referencia bibliográfica. Los enlaces originales se abren por decisión del usuario.

## Recursos y seguridad

Plotly **Basic 4.3.1**, localización española y licencia MIT están en
`frontend/assets/vendor/`; procedencia, tamaños y SHA-256 en `manifest.json`.
No hay CDN en ejecución, npm, framework de interfaz ni compilación. No se han
instalado dependencias Python adicionales para la web.

FastAPI sirve una lista cerrada de archivos. Comprueba rutas resueltas y enlaces;
no monta la raíz, `.env`, bases, corpus ni modelos. Mantiene loopback, Host/Origin,
sin CORS, límites de entrada y aislamiento por conversación. CSP restringe scripts
y conexiones al mismo origen; `nosniff`, `no-referrer` y permisos de cámara/micrófono/
geolocalización desactivados. Los errores de validación no reflejan el cuerpo.

Texto de preguntas, documentos y respuestas se inserta mediante `textContent`;
enlaces solo HTTP(S) sin credenciales y con `noopener noreferrer`. Las etiquetas
de Plotly se escapan. Los valores privados no se registran en la consola frontend.
La clave se carga solo en Python. El navegador nunca llama a Groq directamente.

## Ampliaciones HTTP

| Ruta | Método | Función |
|---|---|---|
| `/`, `/static/{nombre}` | GET | Interfaz y recursos autorizados |
| `/api/proyecto` | GET | Estadísticas reales y límites/privacidad |
| `/api/conversaciones?papelera=false` | GET | Historial o papelera |
| `/api/conversaciones/{cid}/restaurar` | POST | Restauración recuperable |
| `/api/explorador/catalogo/{tipo}` | GET | Territorios, indicadores o fuentes acotados |
| `/api/explorador/series` | GET | Definiciones de series activas |
| `/api/explorador/series/{id}/disponibilidad` | GET | Disponibilidad real |
| `/api/explorador/consulta` | POST | Tablas, gráficos y referencias locales |
| `/api/explorador/csv` | POST | Exportación autorizada reconsultada |
| `/api/conversaciones/{cid}/consultas/{qid}/tablas/{n}/csv` | GET | Tabla de turno validado y autorizado |

La creación/eliminación, preguntas, búsqueda local y recuperación de evidencias
reutilizan los contratos anteriores descritos en `motor_rag.md`.

## Límites conservados

Único LLM `openai/gpt-oss-120b`; Groq gratuito puede imponer esperas. No existe
fallback automático ni navegación del modelo. Groq no equivale a ejecución local
del generador; ZDR de la cuenta sigue sin comprobarse. Persisten los permisos
inciertos, cinco exclusiones textuales, dos saldos BIS bloqueados y limitaciones
heredadas de almacenamiento descritas en `permisos_documentales.md`.

El corpus y el OCR no garantizan todas las respuestas. Algunas consultas históricas
solo obtienen evidencia parcial o resultados documentales poco pertinentes.
Los estados originales no clasificados no se convierten en observaciones históricas
confirmadas. Los nombres/unidades de origen pueden permanecer en inglés.
La validación inicial de la web no sustituye la evaluación intensiva posterior.

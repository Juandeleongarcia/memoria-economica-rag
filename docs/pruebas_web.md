# Validación inicial de la aplicación web

Fecha: 08/12/2026. Ejecución real en Windows, Python 3.13.7 y navegador. Se
conserva el resultado anterior a la pausa y se amplía con la validación del
rediseño minimalista. No es la evaluación intensiva posterior del RAG.

## Regresión reproducible

Desde la raíz, con el entorno existente:

```powershell
& .\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
node --test tests/frontend.test.mjs
node --check frontend/js/app.js
node --check frontend/js/core.js
& .\iniciar_app.bat --comprobar
```

**146 pruebas Python: correctas**, 11,900 s en la última ejecución completa.
Incluyen todas las regresiones previas, trece pruebas del explorador/contratos
web y dos del lanzador. **10 pruebas Node: correctas**, sin paquetes npm.
Las pruebas automáticas usan datos sintéticos, cliente LLM simulado y recursos
temporales en `.cache`; no consumen Groq ni regeneran corpus/modelos/índices.
Node es una herramienta de comprobación, no un requisito para abrir la aplicación.

Cobertura nueva relevante: precisión Decimal e int64, ausencias/previsiones,
comparabilidad, SQL parametrizado, límites reales de 601 registros rechazados,
intervalos, filtrado de fuentes, autorización de CSV, fórmulas maliciosas, rutas
estáticas y CSP, retención de síntesis antiguas revocadas, restauración/purgado,
preparación segura del lanzador, huecos largos, enlaces y etiquetas, copia sin
exportar tablas cerradas, estructura de portada y destinos DOM sin referencias rotas.
Las pruebas de aislamiento, idempotencia, citas y abstención previas siguen pasando.

## Consultas reales a Groq, ejecutadas desde la aplicación

Todas mantienen `openai/gpt-oss-120b`. Tiempos medidos por el backend para el turno
completado, no tiempos de carga fría ni duración de una espera por cuota.

| Recorrido | Estado real | Referencias / tablas / gráficos | Tiempo aprox. | Tokens registrados |
|---|---|---|---:|---:|
| España, PIB real por habitante, Maddison 1900 | Suficiente | 1 / 1 / 0 | 1,1 s | 2267 |
| Seguimiento «¿Y en Francia?» | Suficiente | 1 / 1 / 0 | 1,3 s | 1916 |
| Comparación España/Francia, Maddison 2000 | Suficiente | 2 / 2 / 0 | 0,9 s | 2409 |
| Gráfico España, Maddison 2000–2020 | Suficiente | 21 / 1 / 1 | 1,1 s | 2429 |
| Cambios monetarios de Bretton Woods | Parcial | 1 / 0 / 0 | 7,1 s | 6578 |
| España 1959, Maddison y contexto del Plan de Estabilización | Parcial | 2 / 1 / 0 | 4,6 s | 7765 |
| Acontecimiento ficticio de Zorvania 1973 | Insuficiente | 0 / 0 / 0 | 1,3 s | 2576 |
| España, Maddison 1901; recarga y reenvío del mismo UUID | Suficiente | 1 / 1 / 0 | 1,419 s | 2322 |

Suma de métricas de los ocho turnos completados: **28.262 tokens**. No representa
un extracto de facturación ni cuenta dos veces los reintentos servidos desde caché;
las esperas y posibles intentos fallidos deben analizarse en sus propios registros.
La respuesta 1901 empleó una llamada de interpretación (2068 tokens de entrada,
254 de salida), sin redacción adicional para el dato determinista. No se repiten
las siete consultas guardadas para comprobar otra vez su presentación.

Contrastes reales: España 1900 = `2672.3905281378852`; Francia 1900 = `4584`;
España 1901 = `2881.4521933088222`; España 1959 = `5079.2999378259474`, con
unidades PPA internacionales de 2011 de Maddison. El gráfico conserva los 21
valores originales de 2000–2020. La respuesta histórica parcial cita Banco de
España, página física PDF 61, y distingue referencias solo locales. La consulta
ficticia produce la abstención literal sin inventar país ni cifras.

En la prueba adicional se envió por Enter, se recargó durante la petición y se
recuperó la respuesta guardada. El reenvío conservó el UUID: métrica de idempotencia
verdadera, un único identificador/turno en el DOM y un único turno guardado. No
consumió una segunda llamada a Groq. El compositor pasó al pie de la conversación.

## Errores reales y operaciones locales

- **Conexión:** se detuvo el servidor de desarrollo conocido antes del seguimiento.
  La interfaz comunicó el fallo, conservó la pregunta y permitió reintentar con
  el mismo identificador al reiniciar. No se inyectó un error ficticio en el DOM.
- **Cuota:** la consulta mixta alcanzó un límite real de Groq. El botón mostró la
  espera y se habilitó después; el reintento completó el turno aprovechando las
  etapas existentes. No hubo cambio de modelo ni activación de pago.
- **Explorador:** España/Francia 2000–2020, misma definición MPD, dos series y 42
  filas exactas. Disponibilidad: 123 valores por territorio entre 1900 y 2022.
  Cero llamadas a Groq. Consulta de un año comprobada también como barras.
- **Biblioteca:** industrialización en Centroamérica 1960–1980: ocho resultados,
  cuatro con extracto privado permitido y cuatro bibliográficos. Cero llamadas
  a Groq. Persisten algunos resultados poco pertinentes/OCR que requieren revisión.
- **Historial:** recuperación de siete turnos, apertura de fuentes y tablas sin
  inferencia nueva. Conversación de prueba creada, enviada a papelera y restaurada
  desde la interfaz, sin borrar conversaciones anteriores del usuario.
- **Copia:** comprobación real del portapapeles; conserva la respuesta y referencias
  numeradas. Las pruebas adicionales verifican las tablas permitidas y avisos.

## CSV, PNG y atribución

Se descargó un CSV real de la serie española 2000–2020 desde el botón de la
interfaz. Sus 21 filas se comprobaron con el parser CSV: el primer valor es
`26994.860120291742`, sin redondeo, y se incluye la atribución/licencia.

Se descargó el PNG y se inspeccionó visualmente. La primera imagen tenía fondo
transparente y la atribución podía quedar cortada al exportar a mayor tamaño.
Se corrigió el fondo y se ancló el pie mediante desplazamiento en píxeles. La
nueva descarga **1400×800** tiene fondo opaco y las tres líneas de atribución
completas dentro de la imagen. Se conserva fuente, periodo, unidad y leyenda.
La descarga nativa de Chrome se completó aunque el evento de seguimiento del
automatizador agotó su espera; el archivo real fue comprobado en disco y abierto.

Solo se ofrecen exportaciones MPD2023. Las pruebas rechazan CSV de otras fuentes
y no copian en bloque las tablas sin permiso. Los documentos originales no se
sirven ni se exportan.

## Diseño y navegador tras el rediseño

Portada limpia comprobada en **1280×720** y móvil **390×844**, modos claro y
oscuro. Se revisaron conversación activa, tabla, gráfico, respuesta histórica con
extracto y referencias, panel local separado, historial, menú inferior, navegación
de biblioteca/proyecto y contracción/cierre de barra. Las dimensiones temporales
de prueba se restablecen al finalizar. Los botones no son decorativos.

Sin errores ni advertencias de la aplicación en la consola del navegador integrado
en las comprobaciones finales. Se conserva el tratamiento de los fallos de red y
cuota intencionados anteriores. Una extensión ajena a la aplicación apareció en el
Chrome personal; no se usó para las consultas ni se modificó su configuración.

Capturas y respuestas completas son privadas en `outputs/capturas/` y
`outputs/validacion_web_real.json`; no se suben al repositorio para evitar publicar
historial o extractos del corpus. Las capturas definitivas llevan sufijo
`definitivo`/`definitiva` y muestran la aplicación real, sin maquetas ni retoque.

## Lanzador, seguridad y conservación

BAT ejecutado realmente desde la carpeta padre: Python 3.13.7, Plotly4.3.1,
recursos correctos, sin descargas/reconstrucciones. Inicia el servicio, prepara
automáticamente y abre el navegador. Segunda ejecución con `--sin-navegador`
confirmada: **mismo PID de escucha 31916** antes/después, motor preparado.
El cierre implementa Ctrl+C/Uvicorn y limpieza FastAPI; el cierre del ciclo de
vida se prueba automáticamente. No se automatizó Ctrl+C sobre una consola Windows
no expuesta por la herramienta de interfaz; el servidor se deja abierto para uso.

SQLite económico conserva esquema5, **5.866.487.808 bytes**, 242 documentos y
78.411 fragmentos. Estadísticas reales de la API: 10.704.424 observaciones,
150.264 series, 9275 indicadores, 527 territorios/agregados y 413 fuentes
integradas. No deben confundirse con los 443 recursos del inventario de adquisición.
FAISS conserva SHA-256
`b75009a26b5fbbea50eecbffd9e15f600f9611244a8991327e5a6a5f5c8bb67e`.
El registro de permisos y los hashes del PDF, Markdown y ZIP de `enunciado`
permanecen iguales. No se regeneran los 78.411 embeddings ni se descarga corpus.

Antes de publicar se contrastan candidatos con credenciales conocidas en memoria
y patrones habituales, sin mostrar valores ni huellas de secretos. `.env`, posibles
`.env.txt`, entorno, cachés, bases, modelos, índices, documentos y salidas privadas
siguen excluidos. La comprobación no garantiza detectar cualquier secreto desconocido.

## Pendientes de la fase siguiente

Evaluación intensiva de respuestas con el usuario, pertinencia documental/OCR,
ampliación de exportaciones tras revisión por fuente, permisos y almacenamiento
heredados, ZDR/límites de cuenta no expuestos y eventual preparación académica.
No se declara que las respuestas parciales sean completas ni que el corpus cubra
todos los países, indicadores o acontecimientos. No se inicia esa fase aquí.

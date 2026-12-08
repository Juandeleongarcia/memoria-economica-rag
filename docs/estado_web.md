# Aplicación web — desarrollo en curso

Punto de partida: e22309e (main sincronizada). Se releen PDF oficial de cuatro
páginas y metodología, contratos FastAPI, motor y permisos v2. Se conservan corpus,
SQLite, FAISS, E5 y único modelo Groq. No se adquieren fuentes económicas nuevas.

Alcance autorizado: frontend HTML/CSS/JS local, Plotly.js empaquetado localmente,
explorador determinista acotado, biblioteca local filtrada, conversaciones y
trazabilidad; inicio Windows, pruebas en navegador y regresión, commits/push privados.

Pendientes: endpoints de presentación seguros y explorador; interfaz; launcher;
pruebas locales y Groq/navegador; documentación y cierre. Los datos/índices,
conversaciones, cuotas y secretos permanecen fuera de Git.

Riesgos a conservar: restricciones documentales y almacenamiento heredado; dos
saldos BIS bloqueados; ZDR de cuenta no comprobado; pausas por cuota; evidencia
histórica pertinente no garantizada. No se convierten permisos locales en remotos.

Primer punto de control: interfaz inicial servida en localhost:8000, Plotly Basic
4.3.1 MIT local (manifest con SHA), estadísticas reales visibles y consola inicial
sin errores. 131 regresiones previas pasan. Backend ampliado: explorador acotado,
CSV limitado a MPD2023, proyección de permisos, listado/restauración de historial
y papelera de 24h (solo SQLite privada de conversaciones). Pendientes principales:
pruebas nuevas, validación de los diez recorridos reales, launcher, refinamientos
visuales/responsive y documentación final. Servidor de desarrollo sin --reload: parar
y reiniciar tras cambios Python; recargar navegador tras cambios JS/CSS.

Segundo punto de control: lanzador iniciar_app.bat y scripts/iniciar_app.py;
comprobación de recursos correcta (Python 3.13.7, Plotly4.3.1; cero descargas/reconstrucciones).
13 pruebas nuevas Python y 6 Node pasan. Corregidos huecos de calendario (posiciones
sin observación, no interpolación), filtros de fuentes por indicador, reintento tras
fallo de conexión, IDs int64 en biblioteca y contenido histórico revocado.
Pruebas reales ya hechas en navegador: cuantitativa ESP1900, seguimiento FRA1900
tras pérdida de conexión real y reintento con mismo SID; comparación ESP/FRA2000;
gráfico ESP2000–2020; Bretton Woods parcial con fuente PDFp61 y panel local separado.
Pendientes: mixta, abstención, explorador/biblioteca visuales, PNG/CSV, papelera,
temas/responsive, launcher nativo y regresión/documentación final. Capturas privadas
en outputs/capturas. Servidor actual lanzado mediante scripts/iniciar_app.py
--sin-navegador en puerto8000; sin autoreload. Cambios Python posteriores necesitan
reinicio antes de prueba final. Snapshot inicial preservado en commit d99eeff.


Reanudación y cambio de diseño solicitado (08/12/2026, tarde): se conservan los
commits d99eeff y ee51619 y los cambios locales posteriores. No había servidor
escuchando en 8000 al reanudar; arrancado el BAT desde la carpeta padre en consola
visible. Preparación automática añadida también al lanzador (POST idempotente
local, no consume Groq). No se repiten embeddings, índice, corpus ni ingesta.
La nueva portada elimina estadísticas, introducción y sugerencias: solo pregunta
central y compositor. Barra lateral contraíble, historial y menú inferior con
explorador/biblioteca/proyecto. Diseño revisado en navegador real a 1280×720.
PNG corregido y descargado realmente: fondo opaco, atribución completa visible
en imagen 1400×800. CSV MPD descargado y contrastado con Decimal original.
Ya completadas antes de la pausa: siete consultas reales (cuantitativa,
seguimiento, comparación, gráfico, histórica, mixta y abstención); conexión/cuota
reales y reintento; papelera/restauración; búsqueda documental local y explorador.
144 Python y 8 Node pasan en último registro. Pendiente de cierre: regresión
tras preparación del BAT, revisión final de nueva interfaz/tema/móvil/historial,
documentación, seguridad, commit y push. No repetir consultas Groq ya guardadas
para revisar presentación. Resultados/capturas privados en outputs/.

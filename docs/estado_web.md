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

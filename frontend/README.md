# Interfaz de La Memoria Económica

Aplicación HTML, CSS y JavaScript sin compilación ni framework. FastAPI sirve una
lista cerrada de recursos del mismo origen; el repositorio completo no se monta
como contenido estático.

- `index.html`: chat minimalista, historial y menú inferior con tres herramientas.
- `css/app.css`: presentación responsive, modo claro y oscuro, panel de fuentes.
- `js/app.js`: navegación, conversaciones, reintentos, explorador y biblioteca.
- `js/core.js`: DOM seguro, tablas exactas, citas, enlaces, gráficos y exportaciones.
- `assets/logo.svg`: identidad propia.
- `assets/vendor/`: Plotly Basic 4.3.1, idioma español, licencia MIT y hashes.

No hay CDN, llamadas a servicios externos, claves ni cálculos económicos en el navegador.
Solo se representan resultados deterministas del backend. Los valores conservan
sus cadenas decimales originales en tablas/CSV; Plotly usa números para dibujar.
El backend decide qué textos se muestran y qué tablas/gráficos se pueden exportar.

Ejecutar `iniciar_app.bat` desde la raíz. Detalles en
[aplicación web](../docs/aplicacion_web.md) y [pruebas](../docs/pruebas_web.md).

Para restaurar exclusivamente los recursos oficiales de Plotly si faltasen:
`python scripts/descargar_plotly.py`. Es una tarea de mantenimiento con red;
el arranque ordinario no la ejecuta. No descarga fuentes económicas.

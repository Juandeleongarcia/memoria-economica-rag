# Registros históricos

Los archivos de este directorio conservan la preparación inicial del 25/11/2026,
cuando la interfaz prevista era Streamlit. No representan la arquitectura ni el
entorno actuales y no deben utilizarse para instalar la versión vigente.

- `requirements_2026-11-25.lock`: versiones anteriores a la migración.
- `verificacion_entorno_2026-11-25.json`: seis comprobaciones sintéticas de aquella
  fase, incluida la prueba de Streamlit.
- `verificacion_entorno_2026-12-03.json`: verificación posterior a la migración a
  FastAPI, antes de implementar el cliente modular y las pruebas reales de Groq.

La documentación actual está en `../arquitectura.md`, `../entorno.md` y en el
README principal. La verificación vigente está en `../verificacion_entorno.json`.

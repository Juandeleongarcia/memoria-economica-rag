# Estado del motor RAG

## 8 de diciembre de 2026 — fase en curso

Punto de partida: commit a0234e9, corpus e índice existentes conservados. No se
reconstruyen SQLite ni embeddings. Se implementan interpretación estructurada,
catálogo de indicadores ampliable, consultas y cálculo local, contexto documental
con permisos revisados, validación, conversación, API y terminal.

Restricciones: un solo LLM (openai/gpt-oss-120b), recuperación exclusivamente
local, sin interfaz definitiva, sin nuevas fuentes, sin credenciales en registros.
Los documentos sin permiso de transmisión comprobado quedan fuera del contexto
remoto; continúan disponibles en la recuperación local. Las cifras se procesan
localmente y no se envían automáticamente al LLM.

Pendiente: implementación, pruebas locales y reales, documentación y sincronización.

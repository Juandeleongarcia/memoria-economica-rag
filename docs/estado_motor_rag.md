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

## Punto de control ea9850d y correcciones posteriores

Implementados los módulos, API y terminal. 92 pruebas locales superadas (66
anteriores + 26 nuevas). Verificada salud HTTP real. Verificados numéricamente
Maddison, seguimiento sobre Alemania, comparación, CAGR y gráfico.

La muestra histórica detectó una atribución incorrecta (autarquía frente a reforma)
y un error HTTP 400 del esquema al no admitir operación sin cálculo. Se corrigieron
ventanas de frases completas, anclas de atribución, instrucciones de revisión y
la operación `ninguna`. La prueba histórica corregida recuperó el discurso de
José Luis Malo de Molina, página 1, y rechazó una tercera afirmación no respaldada.
La respuesta quedó correctamente marcada como parcial. 23 documentos tienen
permiso de contexto registrado; no se presume permiso del resto.

En curso: muestra real final y prueba HTTP del RAG completo. Pendiente: cierre de
documentación, registro de resultados y sincronización final. Resultados detallados
privados en outputs; no publicarlos sin revisar las licencias.

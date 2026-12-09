# Optimización profunda — fase en curso

Checkpoint 09/12/2026. Base a4984f8; no está terminada.

128 baseline conservados con SHA privados; finales 60 reservados. Correcciones de interpretación, alias, procedencia y cuotas implementadas. Comparación sobre el mismo corpus de 78.411 fragmentos: reranking 25/38 documentos y 7/38 anclas frente a 18/38 y 5/38. No alcanza objetivo 80 %. Refuerzo de ranking por metadatos descartado por no mejorar documentos y perder anclas. Configuración experimental elegida: expansión + pool amplio + vecinos + reranker, sin refuerzo FTS de metadatos. Pendiente evaluación integrada.

Metadatos JSON auxiliares construidos; esquema tipado añadido, pendiente validación integral/idempotencia. Descargadas 16 fuentes (15 textos CC0 Milestones, una publicación institucional BCE), pendientes permisos individuales e indexación. Ingesta inicial en validación SQLite; corrección de ligaduras del nuevo PDF BCE contrastada visualmente en páginas 1/6/12, requiere reprocesar solo esa fuente. Ningún embedding previo recalculado.

Regresiones anteriores: 170 correctas antes de los últimos cambios; 13 contratos de optimización correctos. La nueva ejecución completa está diagnosticando un bloqueo; no se da por superada. Groq no consultado todavía en esta fase.

Continuar: terminar ingesta, permisos por SHA, actualización FAISS incremental, pruebas y comparación remota reducida en revisión independiente. No reanudar masivamente baseline_v1. No publicar datos/modelos/respuestas privados. Cuatro eliminaciones ajenas pendientes de aclaración (.python-version y tres .gitkeep), excluidas del commit.

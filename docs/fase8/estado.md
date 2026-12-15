# Fase 8 — checkpoint de recuperación, sin generaciones

Base `141d958`. Se conserva MotorLocal y el índice FAISS principal. Cuatro
eliminaciones antiguas ajenas fuera del trabajo.

Preparado recurso lingüístico general FreeDict Spanish-English completo:
4.484 lemas indexados, fuente TEI de 1.601.083 bytes, GPL-2.0-or-later,
revisión y SHA fijados en config/lexico_bilingue.json. No contiene respuestas
del banco. Datos derivados en data/processed/linguistica, excluidos de Git;
conservar TEI y avisos si se redistribuye. No es una fuente económica ni un LLM.

Construido índice adicional de 145 títulos de documentos autorizados con E5
Small. No se recalculan los 79.537 vectores documentales. No se descargan modelos.
El artefacto tiene manifiesto, SHA, IDs y versión de las fuentes.

Protocolo previo en outputs/fase8: 24 consultas (12 grupos, original y
reformulación), positivos conocidos de desarrollo/diagnósticos ya contrastados,
no exhaustivos. Tres estrategias: estable, bilingüe global y bilingüe jerárquica.
Se registran ramas semánticas/léxicas/títulos, fusión, candidatos del reranker,
ranking posterior y extractos finales, con checkpoints por consulta/estrategia.

Pendiente: terminar comparación, medir conservación de anclas además de IDs,
revisar pertinencia, congelar una estrategia y realizar ocho consultas reales
con Qwen 3.5 4B (cinco fuera del ajuste de recuperación). No usar las 60 finales.
No generar antes de tener una mejora de recuperación medida.

Reanudación de recuperación: Python de .venv, scripts/evaluar_recuperacion_fase8.py
ejecutar. Conserva los archivos ya completados. Log outputs/fase8_recuperacion.log.
La aplicación se restaurará en localhost:8000 al cerrar la fase.

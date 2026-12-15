# Fase 13 — checkpoint

Base estable `0d561f5`. Se conservan las cuatro eliminaciones antiguas. Ninguna descarga de fuentes/modelos, reconstrucción de embeddings ni cambio de frontend/cálculos.

La comparación corregida incluye 56.065 fragmentos principales autorizados para el contexto local y los 1.860 complementarios existentes; 184 documentos/versiones autorizados registrados. La primera pasada omitió el permiso heredado de registros antiguos: quedó archivada en `outputs/fase13/*permiso_incompleto*` y no se usa para la selección. Los permisos se interpretan con la misma regla vigente: `llm_local_extractos` si existe, en su defecto `groq_extractos`; una denegación explícita prevalece.

Se compararon A semántica directa, B FTS5, C RRF híbrida, D reranker, E funciones actuales de selección y compactación sobre D. E es una ablación controlada del mismo conjunto de candidatos, no una repetición de todas las ramas del buscador avanzado. Se midieron documentos y soportes textuales por separado.

Se añadió una comparación por rangos entre índices para evitar que sus distribuciones de coseno se mezclen como si fueran idénticas. Se reutilizaron todos los vectores. En los contextos se probaron 2/4 fragmentos y presupuestos de 500/900/1200 tokens E5 como proxy; los tokens reales de Qwen se medirán en las respuestas.

Elección fijada antes de generar: híbrida federada con RRF k=60, sin reranker, 4 fragmentos, 900 tokens proxy y ajuste literal al cupo restante por obra. Conserva 9/12 soportes conocidos en desarrollo; no significa 75% de respuestas correctas. El ajuste permite incluir oraciones completas que caben en lugar de descartar entero el siguiente fragmento. No amplía permisos ni cuotas.

Evaluación en curso: seis formulaciones nuevas fijadas de antemano, dos generadores sobre la misma recuperación automática. Se captura el JSON original del cliente estable y el texto natural del candidato, con las salidas posteriores a validación. Máximo 12 inferencias, reserva antes de HTTP y sin reintentos. Orden de generadores alternado entre preguntas. Latencia incluye recuperación y cálculos; preparación en frío se registra aparte de las consultas. Las 60 finales no se leen.

La versión de producción continúa estable. El servidor propio está temporalmente detenido para liberar memoria y se restaurará al finalizar. No hay decisión de activación mientras no se revisen las respuestas completas.

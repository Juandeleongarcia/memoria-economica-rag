# Fase 5B — checkpoint del bloque 1

Base: e18185f. Cuatro configuraciones terminadas; 24 consultas de recuperación,
20 mínimos originales anotados y cuatro diagnósticos sin gold. Muestra privada
fijada: 29 documentos autorizados, diez distractores, 104 páginas; 254 fragmentos
actuales y 436 hijos contextualizados. Resultados: outputs/fase5b/v2 y
comparacion.json. Ni corpus ni índice activo se sustituyen.

Decisión provisional: conservar A (E5 Small y fragmentación vigente). Base con
chunking actual recupera 15/20 mínimos a K=10 tras reranking frente a 14/20 de A;
no demuestra una ventaja suficientemente clara para migrar el corpus completo.
Contextualizar y dividir páginas no produce una mejora global de recuperación.
75 pruebas dirigidas correctas. Descarga única: E5 Base oficial, revisión fijada,
licencia MIT, modelo aislado y privado. Configuraciones y dimensiones separadas.

Bloque 2: validación reducida de la versión conservada con tres generaciones
máximo, dos preguntas distintas del ajuste. No hay reconstrucción aprobada por
los resultados. No se preparará una migración automática que aparente una mejora.

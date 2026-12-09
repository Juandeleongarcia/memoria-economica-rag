# Fase3 — checkpoint en curso

Base7dd33ee. Cuatro eliminaciones ajenas intactas. Ninguna fuente, modelo nuevo o vector principal reemplazado. JSONL privado de state_marshall_plan generado con dos fragmentos y metadatos/offsets/permisos.

Implementados caché inmutable de consultas E5, caché del mapa de IDs invalidada al recargar documentos y normalización lexical acotada. Métricas separadas de embedding/FAISS/FTS/reranker, prompt y decodificación. Selector contextual por oraciones completas, diversidad y presupuesto de caracteres; pendiente cierre experimental de1200/2000 caracteres.

Comparación de13 casos:64candidatos recuperan9documentos y3anclas;32recuperan9/2;16recuperan8/1;sin reranker7/1. Se mantiene64 para no empeorar pasajes. Latencias cacheadas no prueban ahorro ante preguntas desconocidas.

Experimento6preguntas sobre páginas de seis documentos:ventanasactuales41fragmentos,anclas4;parrafos160con título82,anclas3;sin título82,anclas4. Recall documental4/6 en los tres. No se justifica reconstrucción global ni cambio de E5. Originales reutilizados desdeFAISS; solo candidatos experimentales nuevos se codifican fuera del índice principal.

Auditoría:78.508fragmentos,0>448tokens;48.354empiezan en minúscula,12.724sin puntuación final,3.164con guion al fin de línea,18grupos duplicados,7documentos con OCR. Son señales no errores confirmados. Extractorreal:pypdf7.1.1,noPyMuPDF.

En marcha4inferenciasQwen locales pareadas sobre dos preguntas de desarrollo(.cache/fase3_contexto.log). Pendientes:análisis de respuestas/tiempos,criterio final del contexto,regresiones completas,documentación e inventario de fuentes,rearranque del backend y sincronización final. No ejecutar finales ni Groq.

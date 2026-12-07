# Recuperación semántica e híbrida: continuidad

Inicio: 07/12/2026, desde `febc223`. SQLite y su corpus se conservan; no se repite
la extracción ni se descargan nuevas fuentes económicas.

## Alcance y contratos

- E5 local fijado a la misma revisión que el tokenizador existente; descarga
  explícita de safetensors y configuración oficial, sin código remoto ni API de
  embeddings. El único LLM generativo sigue siendo `openai/gpt-oss-120b`.
- Entradas documentales exactas de SQLite con `passage: `; preguntas con `query: `.
  Se cuentan tokens sin truncación. Vectores float32, dimensión 384, normalización L2.
- Caché persistente por hash de entrada/modelo; cada lote confirmado es reanudable.
- Índice exacto IDMap2/FlatIP, IDs int64 de fragmentos, snapshot y activación atómica.
  Archivos inmutables de cada generación; cursor de consumidor actualizado solo
  después de publicar correctamente. Nunca activar una generación incompleta.
- Recuperación local semántica, léxica y RRF, referencias completas y diversidad;
  filtros conservadores con tratamiento explícito de metadatos desconocidos.
- Resultados de recuperación son candidatos de evidencia, no certificación
  automática de suficiencia ni instrucciones para el LLM. Cálculos numéricos aparte.

## Bloques pendientes

1. Verificar/descargar modelo oficial y medir lotes/CPU con muestra real.
2. Implementar caché y generación reanudable; procesar los 78.411 fragmentos.
3. Construir, persistir y validar FAISS y sincronización con SQLite/cola.
4. Implementar búsquedas, filtros, alias y fusión con diversidad documental.
5. Pruebas incrementales/de interrupción, comprobación cualitativa y latencias reales.
6. Documentación, auditoría de publicación y sincronización final con GitHub.

Los pesos, textos íntegros, cachés, embeddings e índices permanecen fuera de Git.
Se registrarán mediciones reales y checkpoints debajo a medida que terminen.

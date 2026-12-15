# Trazas de recuperación — positivos conocidos

Por consulta, número de fragmentos positivos encontrados. Las ramas se solapan: no se suman. La fusión contiene todos los candidatos; el recorte es anterior al reranker. Después del reranker se registra la lista completa, y top20 permite localizar pérdidas por rango. Contexto cuenta IDs, no certifica que el extracto contenga el hecho. Anclas es una comprobación literal adicional.

| Consulta | Positivos | Semántica ES/original | Semántica expandida (unión) | Títulos (unión) | FTS | Fusión | Recorte | Top20 | Contexto | Anclas |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Q0001_a | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0/1 |
| Q0001_b | 1 | 0 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0/1 |
| Q0013_a | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0/1 |
| Q0013_b | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0/1 |
| Q0016_a | 1 | 1 | 1 | 0 | 1 | 1 | 1 | 1 | 1 | 1/1 |
| Q0016_b | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1/1 |
| Q0022_a | 2 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0/1 |
| Q0022_b | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0/1 |
| Q0029_a | 1 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0/1 |
| Q0029_b | 1 | 1 | 1 | 0 | 1 | 1 | 1 | 1 | 0 | 0/1 |
| Q0031_a | 1 | 0 | 1 | 0 | 1 | 1 | 1 | 1 | 1 | 1/1 |
| Q0031_b | 1 | 1 | 1 | 0 | 1 | 1 | 1 | 1 | 1 | 1/1 |
| Q0073_a | 1 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0/1 |
| Q0073_b | 1 | 1 | 1 | 0 | 1 | 1 | 1 | 0 | 0 | 0/1 |
| Q0081_a | 1 | 0 | 0 | 0 | 1 | 1 | 1 | 1 | 0 | 0/1 |
| Q0081_b | 1 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0/1 |
| Q0019_a | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0/1 |
| Q0019_b | 1 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0/1 |
| Q0044_a | 1 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0/1 |
| Q0044_b | 1 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0/1 |
| D1_a | 4 | 0 | 1 | 3 | 4 | 4 | 3 | 3 | 2 | 1/1 |
| D1_b | 4 | 4 | 4 | 3 | 4 | 4 | 4 | 4 | 2 | 1/1 |
| D2_a | 3 | 0 | 3 | 2 | 2 | 3 | 3 | 3 | 2 | 1/2 |
| D2_b | 3 | 0 | 2 | 2 | 3 | 3 | 3 | 2 | 1 | 0/2 |

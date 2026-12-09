# Fase3: cierre10/12/2026

Ver docs/fase3/informe.md y sus JSON para resultados completos. JSONL real privado:outputs/fase3/jsonl/state_marshall_plan.jsonl.

Preservados corpus,observaciones y78.508vectores;sin nuevas fuentes/modelos. Experimentos:13preguntas×4estrategias de recuperación;6preguntas de fragmentación,41vectores reutilizados y164candidatos nuevos privados;1caso de clasificación sin caché para64/32/16candidatos;4generacionesQwen locales en dos preguntas. Finales60reservadas.

Se mantiene el chunker principal y reranker64 porque alternativas no mejoran pasajes. Selección de contexto1200caracteres,2000multiaspecto,oraciones completas; cachés de consultas/mapas/normalización sin alterar el contrato E5. Metadatos versionados y proyecciónJSONL implementados sin duplicar la base. No se afirma haber migrado aPyMuPDF:extractorrealpypdf7.1.1.

Recall de13casos9/13 y3anclas,igual al sistema anterior. Objetivos80%recall,90%exactitud y10–20s completos siguen sin acreditarse. Qwen generación19,17–21,84s,totales21,47–31,43s en la comparación; cachés y primera consulta impiden comparaciones ingenuas. Casos históricos parciales; no evaluación humana independiente.

Regresiones iniciales188Python y10frontend correctas; ejecución final y arranque se registran en comprobaciones.json. Las cuatro eliminaciones ajenas no se restauran ni se incluyen en commits. Mantener repositorio privado sin secretos/corpus/modelos/resultados privados.

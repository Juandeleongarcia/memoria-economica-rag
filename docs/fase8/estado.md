# Fase 8 — cierre y punto de continuación

15/12/2026. Base `141d958`, checkpoint inicial sincronizado `aa5c56b`.
Recuperación terminada: 24 consultas, cinco modos (el quinto reutiliza rankings),
120 checkpoints. Ocho consultas generativas reales terminadas y reservadas en
`outputs/fase8/llamadas.json`. No repetirlas ni utilizar las 60 finales.

Selección experimental: contexto_conceptual, E5 Small, títulos + FAISS/FTS5,
Qwen3.5:4b, thinking:false, 4096/512 tokens, ocho hilos, una llamada.
Recall@20 conocido: 32,99% → 39,24%; respuestas: cuatro parciales, cuatro incorrectas.
**No se activa el candidato**: motor estable productivo conservado. El problema
histórico permanece abierto. No ampliar corpus ni cambiar modelos automáticamente.

Resultados completos, trazas, JSONL CC0 y preservación en esta carpeta.
Datos lingüísticos/índice adicional/contextos/resultados brutos quedan locales en
data/processed/linguistica, indexes/jerarquico_fase8 y outputs/fase8, fuera de Git.
No se altera FAISS principal ni se regeneran vectores documentales.

Regresión: 258 Python en batería completa; ocho de fase 8 tras añadir dos casos
(260 pruebas distintas), diez frontend. Cuatro eliminaciones antiguas ajenas
se conservan fuera de los commits. Consultar informe.md para diagnóstico y siguiente
experimento propuesto; no reanudar automáticamente generación ni optimización.

# Fase 5B — cerrada sin sustitución del índice

Base e18185f. Checkpoint preliminar 72044f2 sincronizado; v2 se conserva y v3
corrige el muestreo de HTML y un falso título contable, reutilizando vectores
compatibles. Resultado final: 29 documentos, 104 páginas, 24 consultas, 20 mínimos
anotados, diez distractores, 296 fragmentos actuales y 436 hijos contextualizados.

Se conserva A (Small). C añade un mínimo en R@10 tras reranking (15/20 frente a
14/20), con mayor coste y una muestra reducida. El nuevo chunking no acredita
ventaja global y conserva falsos títulos; no se activa. No hay reconstrucción
pendiente ni migración automática autorizada por estos resultados.

76 pruebas dirigidas correctas, 732 entradas y 436 offsets comprobados.
Tres generaciones Qwen reales guardadas: H1 parcial, H2 abstención indebida por
pérdida del mínimo tras diversidad, M1 parcial con análisis numérico conservado.
Sin uso de Groq, frontend, banco final ni modificaciones al corpus o índice.
Detalle y comandos en informe.md. Resultados y extractos completos en outputs
privado, con checkpoints. El fallo histórico no se declara resuelto.

# Estado del motor RAG

## 8 de diciembre de 2026 — fase completada

Punto de partida a0234e9. Puntos de control ea9850d y 3f9a69c sincronizados.
Corpus, SQLite, E5 y FAISS conservados, sin nuevas fuentes ni modelos descargados.

Implementados: interpretación estructurada, catálogo (54 entradas, 192 alias,
84 identidades mapeadas/22.345 series), consultas parametrizadas y Decimal,
contexto híbrido con permisos por SHA, validación de afirmaciones/citas,
conversación privada, caché de etapas, cuotas, API y chat de terminal.

99 pruebas de regresión superadas (66 anteriores y 33 nuevas). Doce casos reales
reconciliados: catorce llamadas/30.495 tokens; incluye historia, cifras, cálculo,
mixta, seguimiento, gráfico, ambigüedad, ausencia, ficción, petición externa e
inyección. Prueba HTTP real: una llamada/2.303 tokens; aislamiento, fuentes,
tablas/gráficos, idempotencia, conflicto y borrado. Tres celdas del XLSX original
contrastadas sin float mediante XML y hash del archivo.

La estimación inicial de cuota causó una pausa evitable en una mixta: 64,3107 s.
Ajustada de bytes/3,3 a /3,8 con reserva de salida y headers. Reprueba real:
5,0941 s, un intento, tres llamadas, 6.476 tokens, fuentes por ruta verificadas.
La cuota remota sigue pudiendo exigir pausas. No es una promesa de latencia.

Errores detectados/corregidos: operación sin cálculo ausente (HTTP 400);
atribución de una motivación del régimen previo a una reforma (ventanas con
frases completas, anclas y revisión de sujeto/tiempo); mezcla de parte histórica
y estadística; territorio ficticio tratado como aclaración; repetición tras cuota.
Las respuestas históricas y mixtas quedaron parciales tras descartar afirmaciones.
La revisión del mismo LLM no garantiza veracidad; la evaluación humana sigue pendiente.

Al cerrar la implementación inicial había 23 documentos con permiso remoto.
La revisión posterior de esta misma fecha está en `estado_permisos.md`: registra
106 concesiones individuales y 104 habilitadas para nuevos extractos. No aplicar
el recuento inicial como estado vigente. GMD/HFS no envían cifras ni definiciones completas al proveedor;
Data Notes de Schuler tiene una concesión documental propia acotada.
No se ha comprobado ZDR de Groq. Secretos, datos, modelos, índices, textos y
resultados detallados excluidos de Git. No se modificó enunciado.

Documentación vigente: motor_rag.md, pruebas_motor.md/json y README.
Resultados completos privados: outputs/motor_real_validado.json,
reprueba_motor_real.json, mixta_fuentes_real.json, ajuste_presupuesto_real.json,
api_rag_real.json y contraste_original_motor.json. No publicarlos automáticamente.

La consulta de disponibilidad temporal también fue implementada y probada con
Groq: metadatos de cobertura calculados localmente sin exigir fechas artificiales.
Prueba SQL de exclusión de ausentes/previsiones y periodos anteriores a 1900.

Fase de motor y API completada. Sin frontend definitivo ni batería extensa.
Git: main en el remoto privado existente. Último hash verificable mediante git log;
no se guarda aquí el hash del propio documento para evitar referencias circulares.
Fases posteriores: frontend definitivo, evaluación conversacional amplia,
revisión humana y ampliación justificada de equivalencias/permisos.

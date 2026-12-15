# Fase 7 — cerrada; candidato inactivo

Base e0ae7c2. Checkpoints 3e2a0ff y 2cee448 conservados y sincronizados.
La continuación inspecciona el estado real y no ejecuta nuevas inferencias.

Terminadas antes de la interrupción: seis llamadas de comparación de modelos,
seis de mapeo en dos pilotos, dos revisiones semánticas y seis de mapeo en dos
preguntas fuera del diseño: 20 llamadas, diez respuestas y dos diagnósticos.
Todas están recibidas; no quedan procesos de evaluación activos ni preguntas
pendientes de ese protocolo.

Qwen2.5 no se adopta. El mapeo con Qwen 3.5 mejora Bretton Woods y conserva una
respuesta parcial a la depresión tras descartar una negación invertida. Fuera
del diseño: reparaciones, incorrecta; China, parcial y 221,53 s. Final del
candidato: 1 correcta, 2 parciales, 1 incorrecta; sin abstenciones. No es una
estimación del rendimiento global ni del banco final.

Decisión: no activar MotorFundamentado. ServicioRAG conserva MotorLocal y
qwen3.5:4b. Revisor semántico retirado del módulo productivo; su script solo lee
los dos diagnósticos guardados. No se añaden nuevos controles en la continuación.

El sondeo FTS local encuentra la fuente autorizada sobre Dawes/Young/deudas
interaliadas; sus cuatro fragmentos conocidos no estaban en candidatos ni
unidades del fallo de reparaciones. Principal oportunidad: consulta bilingüe y
recuperación por conceptos, luego selección de secciones pertinentes. No se
implementa otra fase ni se amplía corpus.

252 pruebas Python y 10 frontend correctas. Aplicación estable preparada en
localhost:8000, HTTP 200. Índice SHA original y 79.537 vectores conservados.
Sin cambios en frontend, cálculos, permisos ni fuentes, sin modelos adicionales,
sin Groq ni preguntas finales. Cuatro eliminaciones antiguas ajenas conservadas.

Informe y todas las respuestas: docs/fase7/informe.md y respuestas_completas.md.
Checkpoints privados: outputs/fase7. No borrar los registros de llamadas.

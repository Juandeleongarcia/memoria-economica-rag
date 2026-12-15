# Fase 11 — cierre y decisión

Base: `19a631b`. Fecha: 15 de diciembre de 2026. **El bloqueo histórico no está resuelto.** No se activa un candidato que empeore la fiabilidad. Se conserva Qwen 3.5 4B local, sin razonamiento extendido, y la recuperación estable. No se usaron Groq, servicios externos durante consultas, modelos nuevos ni preguntas finales reservadas.

## Qué se cambió realmente

- Corrección activa y general de interpretación: una consulta mixta con año explícito («en 2020», «durante 2020», «para 2020») conserva ese año; no amplía automáticamente al intervalo 2019–2025. No cambia ninguna fórmula ni dato.
- Soporte experimental de instrucciones por pasaje y párrafos de hasta 1.400 caracteres. El cliente estable mantiene sus dos afirmaciones, 40 palabras y contrato original.
- Modo experimental de validación por oraciones completas, **desactivado por defecto y no activado en la aplicación**. Conserva las mismas guardias documentales y numéricas; no certifica semántica. Las condiciones, negaciones y antecedentes perdidos impiden rescates inseguros. Las pruebas reales evidencian que sigue aceptando errores de significado, de modo que no se recomienda promoverlo.
- Scripts reanudables con reservas antes de inferir, trazas completas y sin repetición automática de solicitudes reservadas. Resultados locales en `outputs/fase11/`; informe portable en [respuestas_completas.md](respuestas_completas.md), métricas en [resultados.json](resultados.json).

## Comparación controlada: mismos pasajes manuales

Estos ensayos diagnostican generación y formato, **no** recuperación automática ni el pipeline estable completo. Reutilizan los contextos P1_C/P3_C de fase 9, con permisos y referencias comprobados.

| Configuración | Reparaciones | Marshall | Conclusión |
|---|---:|---:|---|
| Qwen 3.5 4B estable | 18,07 s | 18,14 s | Hechos pertinentes pero respuestas demasiado breves/incompletas. |
| 4B natural, sin JSON | 42,97 s | 42,88 s | Más desarrollo, pero errores causales, citas ausentes y temporalidad incorrecta en «inicialmente». |
| 4B con razonamiento | 198,73 s | No ejecutada | Consume 1.536 tokens de salida sin respuesta final; se descarta repetir la segunda pregunta con ese presupuesto. |
| 4B por pasaje | No ejecutada | 38,38 s, dos llamadas | Explicación industrial y comercial útil; otro párrafo desaparece por moneda. Prometedor solo con contexto manual. |
| Qwen 2.5 7B natural | No ejecutada | 78,53 s | Redacción mayormente fiel pero atribución entre pasajes imperfecta; los límites de formato/moneda eliminan la respuesta. No justifica sustituir al 4B. |

El 7B ya estaba instalado. Se descargó de RAM el 4B antes de cargarlo; no se descargó ningún modelo. Portátil CPU con aproximadamente 13,8 GiB de RAM utilizable: la latencia y la coexistencia con embeddings/reranker desaconsejan promoverlo sin una mejora clara. La prueba de razonamiento solo descarta la configuración ensayada, no todas las posibilidades teóricas.

## Preguntas nuevas con recuperación automática

| ID | Tema | Modelo | Tiempo total | Juicio manual |
|---|---|---|---:|---|
| A1 | Reforma agraria y zaibatsu en Japón | 4B por pasaje | 57,65 s | Parcial: evidencia pertinente, explicación redundante y poco desarrollada. |
| A2 | Instrumentos Marshall frente a Dawes | 4B por pasaje | 41,43 s | Parcial: no resuelve el componente Dawes. |
| A3 | España/Francia, PIB 2020 y pandemia | 4B por pasaje | 47,20 s | Incorrecta: periodo ampliado, versiones y mecanismo confundidos. |
| B1 | Problemas que pretendía resolver Bretton Woods | 7B natural | 103,16 s | Incorrecta: confunde creación con crisis posterior. |
| B2 | Comercio en Depresión frente a cooperación de posguerra | 7B natural | 47,90 s | Parcial: contraste general, faltan instrumentos e instituciones. |
| B3 | Desempleo español 2008–2015 y crisis financiera | 7B natural | 74,45 s | Incorrecta: cálculo correcto, explicación confunde indicadores y fuentes. |

Criterio exigente: correcta solo si resuelve las partes esenciales sin errores materiales. **0 correctas, 3 parciales y 3 incorrectas**; ninguna abstención total. Muestra exploratoria pequeña, dos configuraciones y preguntas distintas: no es una comparación A/B del rendimiento global ni una estimación estadística. Las tres preguntas del 7B se fijaron antes de ejecutar ese lote. No se ha alcanzado ni demostrado el 80 %.

En B3, SQLite/Decimal calcula correctamente **22,057 − 11,254 = 10,803 puntos porcentuales** con observaciones WDI trazables. El texto generado mezcla ese indicador con el porcentaje de desempleados que llevan más de dos años en paro (9,9 % y 44,2 %), procedente de otro documento. Las reglas aceptan las cifras literales, pero no detectan el cambio de denominador ni la atribución errónea al Banco Mundial. Este candidato permanece inactivo.

## Diagnóstico por componentes

1. **Recuperación:** relevancia léxica no equivale a pertinencia temporal. B1 recupera el fin de Bretton Woods para explicar su creación; A2 no cubre los dos instrumentos. Una puntuación alta no acredita cobertura de la pregunta.
2. **Selección/compactación:** limitar a dos pasajes deja sin cubrir mecanismos o episodios. A1 selecciona dos representaciones casi idénticas. La deduplicación normalizada posterior evita ese duplicado literal, pero no resuelve la cobertura.
3. **Comprensión/generación:** incluso con evidencia manual correcta, el 4B invierte relaciones causales o convierte «eventualmente» en «inicialmente». El 7B no resuelve la confusión de indicadores. El razonamiento ensayado agota el presupuesto sin respuesta final.
4. **Validación y formato:** un párrafo útil de más de 650 caracteres se descarta. La conversión de `$` a «dólares» se rechaza; no se relaja globalmente porque el símbolo también representa otras monedas. Las reglas de anclas/cifras no prueban respaldo semántico completo. Conservar más texto puede conservar también errores.
5. **Prompt:** el límite estable de 40 palabras impide desarrollar una explicación suficiente. Quitar JSON y ampliar longitud mejora fluidez, pero no demuestra mejor exactitud. La exigencia de una fuente por párrafo sigue siendo útil para trazabilidad, aunque el modelo incumple etiquetas o mezcla procedencias.

## Trazas, revisión y reproducibilidad

Se reservaron y completaron **17 inferencias locales**: cinco diagnósticas, dos por pasaje manual, seis automáticas con 4B, una manual con 7B y tres automáticas con 7B. Precargas vacías no se cuentan como respuestas. No se guardan ni publican cadenas de razonamiento; únicamente contenido final y métricas.

La última guardia conservadora del modo por oraciones se editó mientras el proceso B ya estaba cargado. Los resultados B conservan su validación original. `scripts/informar_fase11.py` genera adicionalmente una revalidación offline con el código final en `outputs/fase11/revalidacion_offline.json`, sin nuevas inferencias y sin reemplazar los resultados originales. Tampoco transforma fallos en éxitos.

```powershell
.venv\Scripts\python.exe -X utf8 -B scripts/informar_fase11.py
.venv\Scripts\python.exe -X utf8 -B -m unittest discover -s tests
node --test tests/frontend.test.mjs
.venv\Scripts\python.exe -X utf8 -B scripts/iniciar_app.py --sin-navegador
```

Los scripts diagnósticos existentes reutilizan sus reservas; no deben borrarse para repetir preguntas. Las huellas registran la configuración al ejecutar cada lote. El informe reconstruye resultados ya guardados, no vuelve a evaluar el modelo.

## Decisión y siguiente intervención concreta

No cambiar el modelo activo ni activar validación por oraciones. La única corrección funcional promovida es el año explícito de consultas mixtas, con prueba de regresión. El objetivo principal sigue pendiente: no se presenta la fase como una mejora histórica conseguida.

La intervención prioritaria es **seleccionar contexto por cobertura documental y periodo antes de generar**, conservando párrafos vecinos completos dentro de los permisos y descartando duplicados. Evaluar primero, sin inferencia, si el contexto automático incluye los mecanismos de cada lado de una comparación; después comparar estable/natural con exactamente ese contexto. No añadir otro validador para compensar evidencia mal seleccionada. No se implementa una fase nueva ni se reconstruye el índice aquí.

Los cálculos, frontend, corpus e índice principal se conservan; las cuatro eliminaciones antiguas siguen fuera de los commits. Comprobaciones de HTTP, seguridad, pruebas e integridad se anotan al cierre en `comprobaciones.md`.

# Evaluación, evidencias y límites

Se distinguen tres niveles: integridad técnica, recuperación de evidencias y calidad de respuestas. Pasar una prueba unitaria o recuperar un documento relacionado no acredita exactitud histórica.

## Verificado antes del cierre

- 58 regresiones seleccionadas del cierre funcional, con fixtures y sin modelos reales.
- 53 regresiones de publicación/permisos; validación del contrato de los 331 artículos de Wikipedia; 12 respuestas guardadas y cinco consultas HTTP conservadas tras corregir el registro compartido.
- Clasificación numérica comprobada para PIB, inflación, desempleo y deuda en varios países. Consulta real de SQLite sin LLM.
- Recuperación comparativa real con dos pasajes asignados a cada crisis. Las anotaciones de cobertura se conservan hasta el generador; no certifican por sí solas todas las relaciones semánticas.
- El autor comunicó que las últimas pruebas manuales resultaron satisfactorias. Esto no es una tasa de acierto ciega del sistema.

Los recuentos se solapan y **no deben sumarse** como número de pruebas distintas. Las 60 preguntas finales reservadas no se ejecutaron en los últimos cierres. Los resultados parciales de fases antiguas no se presentan como una evaluación definitiva ni se atribuyen a la configuración actual.

Los artefactos privados se conservan localmente en `outputs/fase22/`, `outputs/fase23/`, `outputs/fase24/` y `outputs/entrega/`. Incluyen rankings, pasajes, comprobaciones SQL/HTTP y trazas de las pruebas manuales. No se usan como evidencias del asistente y no se suben a GitHub.

## Límites

La extracción y el preprocesamiento no son perfectos: hay ruido, tablas no validadas, páginas vacías y fragmentos que pueden comenzar dentro de una explicación. La cobertura de fuentes, años, territorios e indicadores es desigual. Los permisos pueden impedir usar materiales descargados. Un artículo sobre un acontecimiento no demuestra que documente todos sus efectos económicos.

El contexto es acotado y la generación puede interpretar mal una relación, omitir un aspecto o producir una afirmación que deba rechazarse. Las citas literales y anclas no constituyen una prueba semántica completa. Se mantiene la abstención o información parcial cuando no hay soporte suficiente, y no se publica una salida truncada como correcta.

La disponibilidad temporal depende de cada fuente y se separan previsiones cuando están identificadas. Los datos no clasificados no se convierten por defecto en observaciones históricas confirmadas. No se interpolan huecos ni se mezclan metodologías incompatibles. La redacción redondeada no sustituye al valor original de la tabla.

No hay un compromiso de latencia: depende del portátil, modelos cargados y contexto. La versión final no añade llamadas generativas para mejorar el formato de cifras. La reproducción requiere recursos adicionales sujetos a sus licencias.

## Trabajo futuro

Evaluación ciega con rúbricas de exactitud, pertinencia, cobertura y respaldo de citas; revisión editorial selectiva de originales; mejor contextualización de fragmentos y adquisición dirigida a lagunas demostradas. Estas líneas no se implementan ni se presentan como resultados de esta entrega.

## Comprobaciones de entrega

26 regresiones Python seleccionadas y 13 pruebas del frontend correctas. Comprobada una respuesta SQL con el formato final, sin modificar valor original, tablas ni referencias. Botón Copiar verificado en el navegador: cifras, citas y referencias presentes en el portapapeles. Una única comprobación técnica directa de Qwen3.5 4B devolvió OK (22 tokens de entrada y 2 de salida); no es una evaluación histórica. La aplicación se reinició para la entrega.

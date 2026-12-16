# Fase 15: hipótesis y límites del experimento

Base recuperable: `4bf4749`. Se copian las configuraciones activas de contexto y recuperación a `config/*_respaldo_fase14.json` antes de cambiar nada.

Se reutilizan los borradores, contextos y revisiones de fase 14. No se repiten sus generaciones. El límite de dos afirmaciones es una posible fuente de omisiones, pero no explica todos los errores: la variante anterior de cuatro posiciones devolvió a menudo solo dos ideas y produjo errores de fechas y dirección de pagos. Ninguna de sus doce inferencias terminó por agotamiento de tokens; no se atribuyen esas omisiones a un truncamiento inexistente.

La compactación agresiva ya se desactivó en fase 14. Se mantiene la recuperación federada y la conservación de los fragmentos. La respuesta mixta de desempleo 2008–2015 carecía de contexto histórico pertinente: ampliar la generación no arregla ese fallo de recuperación. Los errores sobre el destinatario de las reparaciones y la fecha de aprobación de una ley sí pertenecían a la interpretación del modelo. Los validadores numéricos podían aceptar un año presente en otra oración del mismo pasaje, sin comprobar correctamente su relación con la afirmación.

## Candidata congelada antes de observar resultados

Una única inferencia con Qwen 3.5 4B, sin razonamiento activado ni servicios externos. Mismos fragmentos automáticos, permisos y presupuesto de contexto que la configuración activa. Se presentan las oraciones literales con identificadores propios; las que comienzan con una referencia pronominal conservan también la oración anterior. Los identificadores siguen enlazados al fragmento y documento originales. No se añade un validador semántico ni una nueva arquitectura de recuperación.

La síntesis admite hasta seis ideas, sin exigir un mínimo ni que se ocupen todas las posiciones. Las instrucciones piden responder a la naturaleza de la pregunta y conservar actores, fechas, condiciones y dirección de pagos. El presupuesto de salida pasa de 384 a 1024 tokens como techo; no es una longitud objetivo. La candidata combina estos cambios y el experimento no permite atribuir causalmente una mejora a uno solo de ellos.

## Comparación

Seis preguntas de desarrollo fijadas en `diseno.json`, dos configuraciones y un máximo global de doce solicitudes, reservadas en disco antes de enviarlas. Se utiliza la API HTTP real de la aplicación con conversaciones nuevas, incluyendo recuperación, cálculos, permisos, generación, validación y publicación. No se selecciona evidencia manualmente ni se accede a las sesenta preguntas finales. Los borradores originales, pasajes y respuestas completas quedan en `outputs/fase15`, excluido de Git.

La evaluación humana distingue exactitud, cobertura, profundidad, pertinencia, citas, errores graves, abstenciones y latencia. Una cita existente no basta para considerar correcta una afirmación. No se activará una candidata que introduzca errores históricos materiales nuevos. La muestra es exploratoria: no estima el rendimiento ante todas las preguntas desconocidas.

## Enmienda antes de iniciar la candidata

Q2 de la configuración activa descubre otro límite real: ambas cadenas llegan exactamente a 350 caracteres y terminan en «sobre Ar» y «se llev». Ollama informa `stop`, no `length`: el techo del esquema por afirmación puede cortar una frase sin agotar los tokens. Por eso se amplía solo en la candidata el techo operativo por afirmación hasta los 1400 caracteres ya admitidos por el contrato de borradores. No se exige longitud mínima. Se conserva el techo global de 1024 tokens y la detección de salida agotada. Esta enmienda se realiza después de observar el control y antes de la primera generación candidata; no se presenta el diseño como completamente preregistrado. No se repite ninguna consulta ni se cambia el banco. Durante el lote candidato no se ajusta la configuración.

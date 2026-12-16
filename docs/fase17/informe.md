# Fase 17 — cierre funcional, 16 de diciembre de 2026

## Decisión

Se activan las correcciones cuantitativas, de interpretación y de presentación. **No se ha resuelto el bloqueo histórico.** Se rechazan la recuperación candidata y las síntesis ampliada y por apartados por errores factuales y una regresión. La recuperación federada y el generador conservador de `b82d6f5` se restauran sin reranker nuevo en producción. No se certifica una mejora histórica global ni se alcanza el objetivo del 80 %.

Las [respuestas completas](respuestas_completas.md) contienen el historial original, los resultados HTTP, tiempos, fuentes y juicios explícitos. R2, R3, N1 y N2 muestran el candidato rechazado; no son mediciones del perfil de producción restaurado. R6 y N4 se volvieron a medir tras restaurarlo. Las salidas fallidas de todos los perfiles se conservan en [ensayos descartados](ensayos_descartados.md). Los datos estructurados están en [resultados.json](resultados.json). No se mezclan perfiles para anunciar un porcentaje de acierto de la aplicación activa.

## Cambios activados

- El intervalo estadístico explícito prevalece sobre la fecha del acontecimiento. Repetir el año inicial al pedir el aumento hasta el máximo ya no reduce la serie a un dato.
- Las preguntas mixtas separan el texto histórico del intervalo estadístico; el resultado numérico se conserva aunque no se valide la explicación documental.
- Desempleo español: se recuperan 2008–2015, el máximo de 2013 y el aumento hasta ese máximo de **14,84 puntos porcentuales**. En la pregunta mixta se incluye 2007: existe en SQLite, con valor original **8.232** y observación `3715219102208821069`.
- Síntesis cuantitativa conjunta, menos cálculos irrelevantes y sin gráficas duplicadas. Un único valor no genera automáticamente una gráfica ni un máximo redundante. No se alteran las fórmulas ni la precisión almacenada.
- Una gráfica comparativa, una tabla conjunta cuando son compatibles, dos decimales en pantalla, unidades traducidas y referencias agrupadas por serie/edición/fuente. Se conservan las referencias originales y la precisión para la procedencia.
- Se retiran las tres etiquetas de suficiencia solicitadas. Las limitaciones siguen disponibles. Se corrigen duplicaciones de «Tasa de» y la atribución fija a Maddison en gráficos de otras fuentes.
- Las peticiones de información en tiempo real se rechazan por capacidad, sin reglas particulares para Bitcoin, Madrid u oro y sin llamadas al LLM.

## Resultado de la experimentación histórica

La recuperación por facetas, el reranker multilingüe ya instalado y el equilibrio de ventanas aportaron algunos pasajes útiles sobre ambos episodios y sobre la crisis española. Sin embargo, no demostraron una mejora segura de extremo a extremo. Una prueba acabó sin respuesta pese a existir evidencia; las nuevas preguntas mixtas revelaron atribuciones geográficas incorrectas. Se restauró el componente anterior, sin añadir un validador para ocultar el problema.

El esquema de causas/consecuencias facilitó cubrir más aspectos, pero introdujo cifras estadounidenses sin ámbito explícito en una respuesta mundial y confundió financiación neta con deuda. La síntesis ampliada produjo además afirmaciones sobre España presentadas como hechos de Alemania. No se activan estos cambios. Su código y configuración están en el checkpoint privado `outputs/fase17/candidato_no_activado/`; el primer commit de esta fase también conserva la implementación inicial para revisión. No son módulos nuevos del flujo de producción.

El generador estable sigue omitiendo mecanismos y consecuencias y puede abstenerse innecesariamente. Las citas literales y las comprobaciones deterministas no acreditan por sí solas la atribución semántica. Los registros muestran tanto errores del modelo antes de validar como afirmaciones rechazadas; no se atribuyen todos los fallos a los embeddings.

## Validación y límites de la evidencia

Se ejecutaron **27 generaciones locales sobre 12 preguntas distintas**, en varios perfiles, con checkpoints previos y resultados persistentes. Se contabilizan todas, no solo el perfil seleccionado: 26.444 tokens de entrada y 8.450 de salida registrados. Hubo seis errores HTTP 503 previos a la inferencia al proponer demasiados pasajes; se mantuvo el guardián de cuatro fragmentos y se corrigió la configuración. No se desactivaron los permisos.

Tras retirar el código experimental: **305 pruebas Python y 12 de frontend superadas**. Los 309 tests del prototipo no se presentan como validación del código final. Las pruebas de ingesta/embeddings usan fixtures temporales y modelos simulados; no descargan fuentes ni recalculan los índices reales.

Comprobación real en navegador: comparación del PIB con una gráfica, una tabla de 24 años y tres grupos de referencias; todas las observaciones siguen accesibles. Sin errores de consola observados. Los dos índices tienen las mismas huellas que al inicio: [verificación](indices_verificados.json).

Las solicitudes se hicieron con salida del proceso limitada a loopback mediante `scripts/iniciar_sin_red_externa.py`; no se observaron intentos de conexión externa. **No se desconectó físicamente el adaptador** ni se modificó la conectividad de otras aplicaciones. Ollama es un proceso independiente, local, con pesos ya instalados; no se habilitaron herramientas externas. Esta comprobación no equivale a certificar todo el sistema operativo sin Internet.

Se mantienen Qwen 3.5 4B, E5 Small, SQLite y ambos FAISS; no se descargan modelos ni fuentes, no se usan servicios de pago/Groq y no se accede a las 60 preguntas reservadas. No se modifica `enunciado`. Las cuatro eliminaciones antiguas quedan fuera de los commits.

## Estado al cerrar

La aplicación queda en `http://localhost:8000`, con recuperación histórica estable, correcciones numéricas/visuales y sin trazas generativas permanentes. El lanzador habitual sigue siendo `scripts/iniciar_app.py --sin-navegador`. El envoltorio de prueba mantiene el servidor local con salida externa bloqueada solo para ese proceso.

Los resultados y el historial de pruebas contienen evidencia de evaluación, no conocimiento para el corpus. Las trazas completas, extractos y copia de historial permanecen privados e ignorados. La exploración histórica se detiene: las limitaciones señaladas requieren una decisión posterior, no más experimentos automáticos en esta fase.

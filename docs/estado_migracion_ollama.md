# Migración a Ollama — checkpoint en curso

Solicitud vigente: repositorio como entrega, ejecución íntegramente local, único generativo qwen3.5:4b instalado. No ejecutar Groq ni descargar modelos/corpus.

Conservados 258 documentos, 31.624 páginas, 78.508 fragmentos y vectores, SQLite y 128 baseline Groq. La fase anterior obtuvo 68,42 % Recall@8 de positivos conocidos, sin lograr 80 %. Dos respuestas remotas nuevas guardadas antes del TPD; no continuar ese lote.

Implementados cliente Ollama localhost sin claves/proxies/fallback, think=false, keep_alive=-1 y contexto4096; MotorLocal como fábrica FastAPI; interpretación numérica determinista y consultas/cálculos existentes; una generación documental, validación literal/cifras/anclas. Lanzador prepara Ollama/modelo sin descargar. Se mantienen permisos conservadores previos.

Pruebas iniciales del RAG local en outputs/migracion_ollama: primeras históricas 78,56 s y 50,09 s, con rechazos de citas; tres numéricas correctas por estado del motor, 0,07–0,11 s y cero llamadas LLM. No se afirma exactitud general. Ocho casos están ejecutándose con checkpoints; log .cache/pruebas_ollama_real.log.

Optimización posterior del cliente: IDs cortos de pasajes canónicos, reconstrucción programática de citas y salida breve. Esta versión aún requiere dos contrastes reales adicionales, comparados por separado con los ocho iniciales. No mezclar versiones ni presentar tiempos cacheados como desconocidos.

Regresiones anteriores a la optimización final del cliente:181 correctas. Pendientes: terminar ocho pruebas, dos contrastes optimizados, nuevas regresiones, medición de memoria, revisión de respuestas y seguridad de red, actualización final de documentación/configuración y reinicio del backend local actualizado. No dar por completada la migración sin esas verificaciones.

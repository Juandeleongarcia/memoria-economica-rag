# Migración a Ollama: cierre técnico del 10/12/2026

Backend local integrado y operativo; objetivos de velocidad y calidad histórica aún no alcanzados. Único generativo qwen3.5:4b, instalado previamente. Think=false, keep_alive=-1, contexto4096, ocho hilos, HTTP loopback sin proxies, claves ni fallback. Modelo Q4_K_M, CPU, sin descargas. La fábrica FastAPI usa MotorLocal; el constructor remoto histórico sin cliente explícito está deshabilitado. Groq y sus resultados permanecen como historial.

## Conservación
258 documentos,31.624 páginas,78.508 fragmentos/vectores y SQLite conservados. No se han generado embeddings de corpus ni adquirido fuentes durante esta migración. Los 128 baseline Groq siguen intactos; las 60 finales no se ejecutan. La optimización anterior quedó guardada: 97 embeddings nuevos en aquella fase, 68,42 % Recall@8 de positivos conocidos, sin lograr 80 %. No se continúan las evaluaciones remotas.

## Flujo y cambios
Interpretación determinista de conceptos revisados, territorios, fechas y operaciones; SQLite/Decimal devuelve las cifras sin LLM. Historia utiliza FAISS/FTS5, expansión y reranking locales existentes. Una generación selecciona IDs cortos de pasajes y redacta hasta dos afirmaciones breves. El programa inserta las citas canónicas, verifica identidad, literalidad, cifras y anclas. No se presenta texto progresivo antes de validarlo. Las respuestas documentales se consideran parciales por prudencia, sin certificar completitud semántica.

La primera versión duplicaba citas en la salida: cuatro respuestas históricas sufrieron rechazos, frente a cuatro numéricas operativas. Se sustituyó la copia por selección de pasajes y después se eliminaron títulos e identificadores repetidos en el prompt. La generación compacta consumió 799/849 tokens y tardó 26,74/27,69 s; recuperación 26,92/2,62 s y total 53,84/30,43 s. La primera consulta aún incluía carga diferida de E5: se trasladó posteriormente al arranque y calentamiento técnico. Ese ahorro no se presenta como tiempo medido de una nueva respuesta. Las comparaciones reutilizan ranking cacheado, no prueban tiempos de preguntas desconocidas.

Se detectó una formulación causal demasiado categórica sobre 1929. Se añadió una guardia conservadora y un test que la rechaza cuando el pasaje solo señala un factor. Esto no resuelve toda la validación semántica: las citas auténticas siguen sin garantizar la pertinencia o el alcance. La explicación del franquismo cubre principalmente autarquía, no todo el régimen. No se declara resuelta la calidad histórica.

## Validación real
Ocho preguntas únicas: crac/Depresión, franquismo, nivel de PIB por habitante, comparación de países, variación porcentual, Bretton Woods, petróleo y tabla de desempleo. Se efectuaron doce ejecuciones contando cuatro repeticiones controladas de las dos primeras preguntas para contrastar dos optimizaciones. Versiones separadas en outputs/migracion_ollama y docs/migracion_ollama_resultados.json. No banco masivo ni finales.

Cifras:0,067–0,120 s, cero llamadas LLM. Historia:una llamada, pero supera20 s. Las primeras cinco preguntas secuenciales sumaron128,93 s, con fallos históricos de la versión inicial: no equivale a cinco respuestas correctas de una defensa. En el cliente HTTP real únicamente se configura localhost; trust_env=false y pesos locales offline. Tests verifican ausencia de cabecera de autorización, herramientas y think. No se ha hecho captura global de red del ordenador.

Memoria:Ollama declara 3,15 GB; llama-server muestra 4,22 GB RSS y Python 2,65 GB RSS en muestras; memoria privada Python 6,75 GB. Solo~1,05GiB de RAM libre en una muestra. No son picos por consulta. Evitar procesos duplicados; la presión de RAM y el reranker CPU limitan la velocidad.

184 regresiones Python y10 frontend correctas. FastAPI real:portada,salud,OpenAPI y preparación HTTP200 con modelo qwen3.5:4b. Los últimos ajustes conservadores se verifican por regresiones; no se atribuyen a una nueva pasada completa de las ocho consultas. Pruebas y respuestas no se confunden con calificación independiente.

## Arranque
Ejecutar iniciar_app.bat. El iniciador detecta Ollama, intenta iniciar su ejecutable local si el servicio falta, verifica el modelo instalado y lo precarga. No instala ni descarga. Arranca FastAPI en localhost y abre el navegador; --sin-navegador permite pruebas. Preparar antes de la defensa: la carga de pesos queda fuera de las preguntas. .env y claves antiguas no son necesarios para el backend local ni se publican.

## Siguientes mejoras, sin ejecutarlas ahora
Medir candidatos y reranking más pequeños frente a los positivos verificados antes de reducir calidad; distinguir prefilling y decodificación; reducir memoria concurrente. Mejorar secciones/contexto histórico en JSON/JSONL, límites semánticos de fragmentación y trazabilidad de vecinos; separar fechas editoriales e históricas y referencias bibliográficas. Evaluar embeddings conservando una partición independiente antes de cualquier reconstrucción. Ampliar corpus solo en la siguiente fase y con permisos individuales.

No se redistribuyen corpus, pesos, textos restringidos, conversaciones ni claves. Se conserva el subconjunto documental previamente revisado; permiso local de visualización no se equipara automáticamente a permiso para inferencia generativa. No hay despliegue externo ni presentación creada. Cuatro eliminaciones ajenas (.python-version y tres .gitkeep) se conservan fuera de los commits, pendientes de aclaración.

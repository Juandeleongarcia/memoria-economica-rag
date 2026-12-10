# Fase 4 — punto de control, 10 de diciembre de 2026

Estado: corpus ampliado e indexado; aceptación y cierre en curso. Base `9bc5499`.
Primer checkpoint sincronizado: `c33b877`.

- 25 documentos nuevos: once ICE, ocho OWID, cuatro Milestones, un informe EC y un estudio ADB.
- 283 documentos, 31.929 páginas, 79.537 fragmentos; 10.704.424 observaciones intactas.
- 1.029 embeddings nuevos; los 78.508 anteriores son idénticos bit a bit por ID.
- 25 revisiones individuales locales nuevas, cero nuevas autorizaciones Groq.
- 145 documentos operativos para contexto local; no es permiso de redistribución.
- SQLite global: quick_check correcto y cero errores FK en dos cargas; revisión documental posterior correcta.
- FAISS: correspondencia completa y actualización idempotente, cero inferencias adicionales.
- JSONL contextual previo a fragmentación y 25 exportaciones trazables privadas.

Comparación aislada de nueve páginas: pypdf se mantiene. Solo EC 2009 utiliza
una extracción revisada PyMuPDF 1.26.7 sin OCR/layout ML. La prueba inicial de
la versión más reciente 2.2 instalaba componentes de layout innecesarios: se
retiró íntegramente esa herramienta y se fijó 1.26.7 sin dependencias, sin modelos
ONNX presentes. No es dependencia del backend ni se distribuye; respetar AGPL
si se redistribuye la herramienta. Ambos resultados y el original se conservan.

Recuperación v1: 9/13 documentos positivos, 2/13 anclas. v2 añade rama temporal
suave, facetas financieras y terminología comercial: 10/13 documentos, 2/13
anclas. Baseline anterior: 9/13 y 3/13. No se acredita mejora del pasaje concreto.
Qrels antiguos intactos; cuatro positivos alternativos nuevos, revisados antes
del experimento, se evalúan también por separado. Sin preguntas finales.

Pendiente cerrar revisión semántica de aceptación, ajustar cualquier fallo de
selección explícita de fuentes que aparezca, regresión final, documentación y
arranque local. Ninguna mejora se declara suficiente para veinte segundos:
las primeras respuestas históricas medidas tardan 26–27 segundos.

Las cuatro eliminaciones ajenas no se han modificado ni incluido en commits.
Enunciado y estética conservados. Groq no se utiliza.

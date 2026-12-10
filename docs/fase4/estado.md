# Fase 4 — punto de control, 10 de diciembre de 2026

Estado: en curso, no evaluación definitiva. Base de partida: `9bc5499`.

Se han adquirido 25 documentos explicativos nuevos: once artículos de ICE,
ocho textos de Our World in Data, cuatro artículos Milestones, un informe de
la Comisión Europea y un estudio ADB. Originales privados, fuera de Git.
Las diez ampliaciones de ICE complementan autarquía, desarrollismo, euro,
comercio, industria, financiación del déficit y migraciones.

La primera ingesta de quince documentos se encuentra en validación global.
Pendientes: integrar los diez artículos adicionales y la extracción EC revisada,
registrar permisos individuales, actualizar metadatos/FAISS incrementalmente,
ejecutar recuperación y aceptación con Qwen, regresión y comprobar el lanzador.
No se han ejecutado preguntas finales ni consultas Groq.

Se han introducido contratos para separar permiso local de permiso remoto,
JSONL contextual previo a fragmentación, facetas bilingües y resolución
geográfica explícita. Pruebas iniciales: seis contratos nuevos correctos;
España/zona euro devuelve 24 observaciones anuales por territorio de Eurostat
(2000–2023) con composición variable EA documentada. Europa/Asia requieren
definición explícita: no se sustituyen por UE, zona euro o Asia oriental.

La comparación de nueve páginas detecta espacios intrapalabra en pypdf para
EC 2009. Solo ese PDF tiene una extracción PyMuPDF revisada, en orden interno:
ordenar por coordenadas mezclaba columnas. PyMuPDF 2.2 se ha instalado como
herramienta experimental aislada `.cache/herramientas_pdf`; no forma parte del
backend ni se distribuye. Revisar AGPL antes de una eventual integración.
No se cambian el extractor ni los vectores del corpus previo.

Las cuatro eliminaciones ajenas siguen sin resolver y no se incluyen en commits.
Enunciado y estética conservados. Resultados y limitaciones finales se añadirán
al concluir los experimentos; este checkpoint no certifica calidad o latencia.

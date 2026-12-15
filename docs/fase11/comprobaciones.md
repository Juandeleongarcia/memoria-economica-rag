# Comprobaciones de cierre — 15/12/2026

- Python: **271 pruebas superadas**, 15,090 s. Registro local `outputs/fase11/pruebas_cierre_autorizado.log`. La primera ejecución en el entorno restringido quedó bloqueada y se interrumpió; no se cuenta como una pasada. La nueva ejecución con permisos locales terminó correctamente.
- Frontend: **10 pruebas superadas**, `node --test tests/frontend.test.mjs`. Ningún archivo del frontend modificado.
- Pruebas nuevas: año explícito en consulta mixta; rechazo de cifra inventada conservando una oración independiente en modo experimental; no conservar un antecedente perdido ni separar condiciones/negaciones. No se considera que estos tests prueben calidad histórica.
- HTTP: `/`, `/api/salud`, `/api/openapi.json` y `/api/preparar` devuelven 200. Después de preparar, `rag_disponible=true`. Detalle en [http.json](http.json). Solo Qwen 3.5 4B cargado en Ollama al cerrar; 7B descargado de RAM.
- FAISS principal: SHA-256 `01785768c3f6ad20488d8e018d6c67ca0c67933861d419a0be06dee9422b6281`, idéntico al inicial. No se reconstruyó ningún índice del proyecto. Las pruebas de ingesta/embeddings usan fixtures temporales sintéticas, no el corpus.
- Sin cambios en fórmulas, datos, configuración de permisos ni frontend. No se ingieren respuestas generadas ni datos de evaluación.
- Seguridad: auditoría de candidatos sin coincidencias con credenciales conocidas ni patrones habituales; verificación sin mostrar valores. `.env`, `.env.txt`, entorno y modelos excluidos; resultados crudos permanecen locales bajo `outputs/`. Esta comprobación no garantiza detectar cualquier secreto desconocido.
- Publicación: solo README, soporte experimental, corrección de interpretación, scripts, tests e informes de fase 11. Las cuatro eliminaciones antiguas no se incluyen. Repositorio privado existente, rama `main`; la sincronización se verifica tras el commit.

La aplicación funcional y las pruebas de regresión no acreditan el 80 % de calidad histórica. Los candidatos históricos permanecen inactivos.

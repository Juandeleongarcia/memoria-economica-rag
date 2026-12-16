# Recursos locales y reproducción

El repositorio contiene código, configuraciones, catálogos y evidencias técnicas publicables. No contiene el entorno, pesos, SQLite, documentos completos, extractos privados ni FAISS. Clonar Git no basta para una ejecución sin conexión.

## Conservar en el equipo de entrega

1. `data/raw/` y `data/manifests/`: originales y versiones verificadas.
2. `data/processed/memoria_economica.sqlite3`: datos y textos canónicos.
3. `data/processed/historico_fase9/`: documentos, unidades JSONL/SQLite, permisos y cuarentena del complemento.
4. `data/processed/linguistica/`: recursos bilingües fijados.
5. `data/processed/cuotas_extractos.sqlite3`: registro de cuotas; no se reinicia para eludir restricciones.
6. `indexes/e5/`, incluidos puntero, generación, manifiesto, snapshot y caché; `indexes/historico_fase9/`.
7. Pesos/tokenizador en `models/` y los modelos de Ollama, mantenidos por Ollama fuera del proyecto.
8. `frontend/assets/vendor/` y sus licencias/manifiesto, que sí están versionados.

El historial `conversaciones.sqlite3`, `.env` y los resultados de `outputs/` son privados; no se redistribuyen como corpus. Ninguna clave es necesaria para el flujo local. Los recursos experimentales Qwen3 Embedding están separados en `indexes/qwen3_embedding4b/`; no sustituyen los dos índices activos.

## Reproducir desde fuentes autorizadas

Estos comandos son instrucciones para otro entorno, **no se ejecutaron para regenerar el corpus durante el cierre**. Revisar catálogos, licencias y permisos antes de descargar o publicar. Las URLs pueden cambiar y las versiones actuales no garantizan los mismos bytes; los manifiestos fijan hashes y ediciones. Si una versión no puede recuperarse legalmente, debe declararse ausente, no sustituirse silenciosamente.

```powershell
# Adquisición previa y explícita, con red; no forma parte del asistente.
.\.venv\Scripts\python.exe -B scripts\adquirir_fuentes.py --descargar
.\.venv\Scripts\python.exe -B scripts\adquirir_fase9.py
# Preparación E5 fijada, con red solo para los pesos si faltan.
.\.venv\Scripts\python.exe -B scripts\preparar_tokenizador.py
.\.venv\Scripts\python.exe -B scripts\preparar_modelo_e5.py --descargar
# Procesamiento local incremental, sin --reconstruir.
.\.venv\Scripts\python.exe -B scripts\procesar_corpus.py --fase todo
.\.venv\Scripts\python.exe -B scripts\actualizar_indice.py
.\.venv\Scripts\python.exe -B scripts\preparar_fase9.py
```

El recurso bilingüe se prepara explícitamente con `preparar_lexico_fase8.py` y `ampliar_lexico_fase8.py`, que pueden descargar vocabularios si faltan. Para exactitud histórica, restaurar las versiones fijadas y sus avisos de licencia. La recuperación no ejecuta esos scripts.

La exportación JSONL es opcional, privada y filtrada por permisos:

```powershell
.\.venv\Scripts\python.exe -B scripts\exportar_jsonl_documental.py --fuente ID_DEL_CATALOGO
```

La reconstrucción documental puede depender de extracciones alternativas y OCR registrados en el manifiesto. Consultar `construccion_sqlite.md`, `recuperacion_ocr.json` y los registros de fase 4; no se promete reproducir esas páginas con un extractor diferente. No se instalan herramientas ni se copian originales restringidos de manera automática.

## Piloto alternativo de embeddings

El usuario instaló `qwen3-embedding:4b` en Ollama. `config/modelo_qwen_embedding.json` fija el digest y el protocolo. `/api/embed` es el único endpoint de inferencia del adaptador; no usa `/api/chat` ni `/api/generate`. Las consultas llevan instrucción y `Query:`; los documentos no llevan `passage:`. Se valida dimensión 2560, normalización, ausencia de truncamiento y correspondencia de IDs. No se mezclan esos vectores con los 384 componentes de E5.

Los comandos del piloto guardan checkpoints y no repiten entradas cacheadas:

```powershell
.\.venv\Scripts\python.exe -B scripts\comparar_embeddings_fase18.py preparar
.\.venv\Scripts\python.exe -B scripts\comparar_embeddings_fase18.py vectorizar
.\.venv\Scripts\python.exe -B scripts\comparar_embeddings_fase18.py medir
```

`medir` requiere los soportes mínimos revisados en `outputs/fase18/embeddings/soportes_conocidos.json`; esas anotaciones son evaluación, no conocimiento para el corpus. No son un gold exhaustivo. El índice de muestra no acredita cobertura de los 184 documentos/versiones autorizados. No activar un índice incompleto ni vectorizar las observaciones económicas como sustituto del motor SQL.


La cola autorizada completa ya está preparada en `outputs/fase18/embeddings/corpus_autorizado.jsonl`. Incluye solo los 57.925 fragmentos de 184 versiones autorizadas, nunca observaciones económicas. El comando siguiente consume tiempo de embeddings local y puede tardar varios días para la cola entera; **no se ejecutó en este cierre**:

```powershell
.\.venv\Scripts\python.exe -B scripts\comparar_embeddings_fase18.py vectorizar --corpus --max-lotes 10
```

Repetirlo reutiliza los vectores confirmados y procesa como máximo diez lotes nuevos. Omitir el límite solicita toda la cola. Antes de reanudar, verificar permisos y que la cola corresponda a la versión vigente del corpus. `corpus.faiss` solo se publica en el directorio experimental al terminar; no se modifica el puntero de producción. No borrar la caché ni las cuotas para forzar una carga.

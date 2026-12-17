# Reproducción y recursos no distribuidos

## Arranque del equipo preparado

Desde la raíz: `iniciar_app.bat` o `.\.venv\Scripts\python.exe -B scripts\iniciar_app.py`. Abrir `http://localhost:8000`. Conservar el servidor abierto y Ollama disponible. No hace falta configurar una API ni tener Groq. `--comprobar` valida los recursos básicos; `/api/recursos` confirma la carga real de las ramas adicionales.

## Después de clonar

Instalar Python 3.13 x64, crear `.venv`, instalar `requirements.lock` y el paquete editable como indica el README. Instalar Ollama y recuperar **las versiones fijadas** de `qwen3.5:4b` y `qwen3-embedding:0.6b`. La aplicación comprueba el digest: una etiqueta con pesos actualizados no es intercambiable con la revisión de los índices.

El repositorio no incluye los siguientes recursos necesarios:

| Ruta | Contenido que debe restaurarse |
|---|---|
| `data/processed/memoria_economica.sqlite3` | Base económica/documental preparada |
| `data/processed/historico_fase9/` | Documentos, unidades, permisos y SQLite complementarios |
| `data/raw/` | Originales y procedencia; en particular, los 331 JSON originales de Wikipedia |
| `indexes/e5/` | Puntero activo, generación, manifiesto y snapshot correspondiente |
| `indexes/historico_fase9/` | Índice complementario y manifiesto |
| `indexes/qwen3_embedding06b/experimental_fase18/` | FAISS de 4.355 vectores y su manifiesto |
| `outputs/fase18/embeddings_06b/` | `corpus_autorizado.jsonl` y `plan_corpus.json`, necesarios para verificar el mapa original |
| `outputs/fase21/preprocesado/` | `corpus_wikipedia.jsonl` y resumen del corpus |
| `indexes/qwen3_embedding06b/wikipedia_fase21/` | FAISS de 8.919 vectores y manifiesto; la caché permite reanudar preparación |
| `models/` | E5 y su revisión, con los archivos de `config/modelo_e5.json` |
| Instalación local de Ollama | Pesos generativos y de embeddings compatibles con configuración |

Al restaurar **el mismo equipo/proyecto**, conservar también `data/processed/cuotas_extractos.sqlite3`: reiniciarlo no debe servir para eludir límites de una obra. No es necesario distribuir `conversaciones.sqlite3`, que contiene historial privado. La aplicación puede crear un historial vacío. No copiar `.env` ni claves.

No se ofrece un paquete público con originales restringidos. El autor conserva el conjunto local para la defensa. Un tercero debe obtener legítimamente cada fuente o un paquete autorizado, respetar la misma estructura y verificar hashes. **No se promete ejecución completa tras un simple clon ni reproducción bit a bit desde fuentes web que hayan cambiado.**

## Preparación independiente desde originales

Las herramientas se ejecutan desde la raíz; requieren revisión de sus parámetros y de las licencias. No forman parte del arranque automático:

1. `adquirir_fuentes.py` / `adquirir_fase9.py`: catálogos y adquisición previa.
2. `procesar_corpus.py --fase todo`: carga incremental de datos y documentos. `--reconstruir` es una operación distinta, potencialmente costosa; no debe ejecutarse sobre el equipo preparado para una demostración.
3. `actualizar_indice.py` y `preparar_fase9.py`: construcción de recursos E5 con cachés y versiones compatibles.
4. `comparar_embeddings_06b.py preparar-corpus` / `vectorizar --corpus`: herramientas de preparación del refuerzo Qwen. La selección de la cola puede variar con permisos/corpus; generar hoy otro conjunto no garantiza reproducir exactamente los 4.355 vectores de la entrega.
5. `preprocesar_wikipedia_fase21.py` y `vectorizar_wikipedia_fase21.py`: preparación de Wikipedia a partir de sus originales, con controles de hash y reanudación. Los catálogos de selección usados por los descargadores son recursos privados de `outputs/fase21/`; el catálogo bibliográfico público conserva URLs y revisiones para recuperar los artículos legítimamente.

Estas herramientas pueden descargar o producir recursos si el usuario las ejecuta expresamente. **No se ejecutaron descargas, preprocesamientos ni vectorizaciones en el cierre.** No usar los experimentos históricos como instalador.

## Verificación técnica sin generar respuestas

```powershell
New-Item -ItemType Directory -Force .cache | Out-Null
.\.venv\Scripts\python.exe -B scripts\iniciar_app.py --comprobar
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_publicacion_permisos_locales.py
node --test tests/frontend.test.mjs
```

La primera comprobación necesita los recursos locales. Las regresiones aisladas usan fixtures y transportes simulados; otras pruebas generales requieren recursos del proyecto. Node se usa para comprobar el frontend, no para servir la aplicación. No se ejecutan automáticamente preguntas reservadas ni inferencias generativas reales.

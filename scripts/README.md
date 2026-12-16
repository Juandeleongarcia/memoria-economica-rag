# Herramientas del proyecto

## Aplicación y comprobación técnica

- `iniciar_app.py`: lanzador que utiliza `iniciar_app.bat`.
- `verificar_entrega.py`: censo de solo lectura y comprobaciones SQL sin generación.
- `auditar_preprocesamiento_fase18.py`: tokenización, originales y offsets sobre muestra guardada, sin LLM.
- `comparar_embeddings_fase18.py`: piloto local E5 frente a Qwen3 Embedding; no genera respuestas y no activa su índice en la aplicación.

## Preparación independiente, fuera de las consultas

- `adquirir_fuentes.py`, `adquirir_fase9.py`: adquisición previa; requieren red y revisión de fuentes.
- `preparar_documentos.py`, `procesar_corpus.py`: extracción, fragmentación y SQLite.
- `exportar_jsonl_documental.py`: proyección JSONL privada por fuente.
- `preparar_modelo_e5.py`, `preparar_tokenizador.py`: recursos E5 fijados.
- `actualizar_indice.py`, `preparar_fase9.py`: actualización de vectores e índices, reutilizando cachés.
- `validar_base.py`, `validar_indice.py`: validaciones específicas, potencialmente costosas.

## Desarrollo archivado

Los ejecutores descartados de fases 6 y 7 se trasladan a `historico/`. No tienen consumidores en producción y conservan la raíz obtenida del paquete. Los demás ejecutores `evaluar_*`, `experimento_*`, `informar_fase*`, `diagnosticar_*` y herramientas de anotación son desarrollo, no arranque; se conservan en su ruta para no romper importaciones y protocolos históricos. No deben ejecutarse como paso de instalación. Algunos consumen inferencias o acceden a evaluaciones reservadas: no se ejecutaron en el cierre.

Los resultados y cachés privados permanecen en `outputs/` y `.cache/`, fuera de Git. No se borran datos, modelos ni índices por limpieza. El commit `02ee0b2` conserva íntegra la versión anterior a fase 18.

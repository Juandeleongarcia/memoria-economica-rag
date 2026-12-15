# Fase 12 — checkpoint experimental

Base estable recuperable: `6404a70`. Diseño y preguntas fijados en `diseno.json`; las 60 reservadas no se leen.

Muestra documental: 16 documentos del corpus existente, escogidos por diversidad institucional, temática y geográfica. No se descargan documentos ni modelos.

Se conservan 435 párrafos originales; 325 padres tienen extractos narrativos aptos para el piloto. Hay 378 extractos con offsets canónicos. Índices separados: 969 vectores actuales reutilizados y 327 vectores por variante nueva (sin/metadatos). Dimensión 384, E5 Small; máximos 350/388 tokens, por debajo de 448. Los párrafos largos usan varios vectores sin truncar. El índice principal no se sustituye.

Metadatos: título, sección, institución, URL, fecha editorial si consta, países/conceptos/acontecimientos literalmente mencionados, licencia, bloque y offsets. No se inventan páginas HTML ni se confunde fecha editorial con periodo histórico. El periodo histórico queda sin inferir cuando no está delimitado; los años mencionados se registran aparte. Se extraen 59 oraciones con conectores, enlazadas al original; no son resúmenes ni relaciones causales validadas.

La recuperación se comparó primero en 10 formulaciones. Se conserva la primera selección y el ajuste por rondas entre párrafos. Se corrigió asimismo un corte por abreviatura U.S.; no se recalcularon los vectores, todos se reutilizaron en esa comprobación. Los textos enviados al LLM siguen pasando las guardias narrativas, permisos por obra, literalidad y cuotas originales. Los padres completos son almacenamiento/representación local; no se envían documentos completos al modelo ni se publican en Git.

Variante elegida antes de generar: `completas`, porque los metadatos no muestran una ventaja consistente. Se prueban 6 preguntas pareadas (estable/candidato), máximo 12 generaciones, una por respuesta, Qwen 3.5 4B, sin razonamiento extendido, sin JSON generativo en el candidato. Los cálculos cuantitativos no se cambian. Resultados y reservas locales en `outputs/fase12/`.

Estado al checkpoint: generación en curso; **no hay decisión de activación ni resultado final**. La aplicación estable se ha detenido temporalmente para liberar memoria; se restaurará al cerrar. Las cuatro eliminaciones antiguas no se incluyen en commits.

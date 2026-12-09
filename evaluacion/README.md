# Evaluación intensiva reproducible

Estado: **parcial**. Este directorio contiene preguntas y anotaciones publicables,
no respuestas del corpus ni credenciales. Punto de continuación:
[`docs/estado_evaluacion.md`](../docs/estado_evaluacion.md).

## Protocolo congelado

280 preguntas distintas: 220 de desarrollo y 60 finales, particionadas por grupos.
`manifest.json` fija sus SHA-256. El ejecutor bloquea un banco alterado. Las preguntas
se redactaron antes de ejecutar el lote. Las finales no se usan para ajustar el motor.
La línea base congela código `rag`, cliente `llm` y cinco configuraciones. Cambiar
motor/permisos exige otra revisión; no mezclar respuestas de versiones diferentes.

Se utiliza el MotorRAG real, SQLite, E5/FAISS/FTS5 existentes y el único modelo
`openai/gpt-oss-120b`. No hay web, API económica ni juez LLM adicional en las consultas.
Las conversaciones de evaluación están aisladas del historial personal. Los grupos
temáticos comparten conversación; los cuatro turnos de seguimiento conservan orden.
Esto mide también contexto conversacional y no constituye una muestra IID.

Las referencias numéricas se contrastan con celdas CSV/XLSX originales y SHA del
archivo, con lexemas decimales. El oráculo usa Decimal independientemente del
calculador productivo. No asumir que una definición alternativa legítima es errónea.
Las documentales proceden de lectura asistida y contraste de páginas físicas/HTML;
sus qrels son positivos conocidos no exhaustivos, no etiquetas humanas completas.
Una referencia que respalda un aspecto no es una respuesta causal exhaustiva.
Las referencias/oráculos no se insertan en el corpus ni se envían en los prompts:
el motor recibe únicamente la pregunta y su conversación de evaluación.

## Qué se puede medir

- Determinista: coincidencia con originales, unidades/fechas/territorios trazados,
  cálculos contra oráculo, referencias existentes, extractos literales.
- Automático: clasificación contra anotación previa, cobertura de observaciones de
  referencia, Recall@8 de documentos positivos conocidos, MRR@8 y presencia del
  fragmento con ancla. No se calcula precisión sin negativos ni exhaustividad ficticia.
- Asistido: diagnóstico de fallos leyendo pregunta, plan, trazas y originales.
- Humano: pendiente. Veracidad causal, respuesta completa, pertinencia de fuentes y
  abstención requieren revisión. Los juicios del mismo GPT son diagnósticos internos,
  **no evaluación independiente**. El estado «suficiente» no constituye un acierto.

## Uso desde la raíz del proyecto

```powershell
# Ninguna inferencia remota:
& .\.venv\Scripts\python.exe -X utf8 -B scripts\evaluar_rag.py
& .\.venv\Scripts\python.exe -X utf8 -B scripts\preparar_referencias_evaluacion.py
& .\.venv\Scripts\python.exe -X utf8 -B scripts\anotar_referencias_documentales_evaluacion.py
& .\.venv\Scripts\python.exe -X utf8 -B scripts\preparar_referencias_controles.py
& .\.venv\Scripts\python.exe -X utf8 -B scripts\preparar_referencias_ausencias.py
& .\.venv\Scripts\python.exe -X utf8 -B scripts\evaluar_recuperacion_local.py
# Experimento posterior solo de desarrollo; no se activa en el RAG:
& .\.venv\Scripts\python.exe -X utf8 -B scripts\diagnosticar_expansion_local.py
& .\.venv\Scripts\python.exe -X utf8 -B scripts\informe_evaluacion.py
& .\.venv\Scripts\python.exe -X utf8 -B scripts\calificar_evaluacion.py
& .\.venv\Scripts\python.exe -X utf8 -B scripts\coste_evaluacion.py
& .\.venv\Scripts\python.exe -X utf8 -B scripts\matriz_evaluacion.py
& .\.venv\Scripts\python.exe -X utf8 -B scripts\resumir_evaluacion.py

# Solo tras comprobar que no sigue activo otro ejecutor y que la cuota permite continuar:
& .\.venv\Scripts\python.exe -X utf8 -B scripts\evaluar_rag.py --ejecutar
# Solo al completar desarrollo y congelar la versión candidata:
& .\.venv\Scripts\python.exe -X utf8 -B scripts\evaluar_rag.py --ejecutar --particion final --final-congelado
```

No regenerar el banco. Los preparadores no validan por sí mismos hechos no leídos:
completar las referencias pendientes desde los originales antes de ejecutar esos IDs.
El script documental materializa únicamente anotaciones expresas ya contrastadas.
Revisar el alcance de cada ancla y no convertir una búsqueda por título en un gold.

Desde el 09/12: los controles cronológicos contrastan originales; los matemáticos
usan contraejemplos formales explícitos, no datos históricos simulados. Tres vacíos
WDI se contrastan con sus celdas CSV originales; son ausencia en la fuente
canónica, no demostración de ausencia global ni aprobación automática de abstención.
El calificador combina reglas numéricas estrictas con revisiones asistidas
expresas vinculadas al SHA del resultado. Publica porcentajes con denominador y
clases `no_evaluada` y `fallo_tecnico`. No convierte `suficiente` en acierto ni
certifica con cifras una explicación mixta. Toda revisión humana sigue pendiente.
El informe de coste diferencia usage, tokens contados por proveedor y esperas sin
429 remoto registrado (posible presupuesto local). Consultar sus límites de medida.

Resultados privados en `outputs/evaluacion_intensiva/baseline_v1/`: un JSON atómico
por pregunta, intentos, UUIDs, conversaciones aisladas, llamadas reales con usage y
registro unificado de esperado/obtenido/comprobaciones. `continuacion.json` identifica
la pregunta interrumpida por cuota. Los resultados terminales se omiten al reanudar;
los errores técnicos se registran como tales, no como respuestas correctas.

Una pausa de minuto conserva el UUID y las etapas cacheadas del mismo proceso;
TPD/RPD detiene el lote. La caché productiva de etapas dura cinco minutos y vive en
memoria: tras perder el proceso puede repetirse una etapa incompleta. No se promete
exactamente una llamada ante cualquier fallo. El journal separa tokens nuevos de
usage lógico cacheado; errores sin usage no son consumo conocido. No es facturación.

## Revisión humana pendiente

Para cada resultado, abrir el registro unificado y la página/celda original; marcar
por separado interpretación, selección metodológica, cifras, cálculos, alcance
temporal/geográfico, pertinencia y respaldo de **cada** afirmación, citas, cobertura
y abstención. Usar `correcto/parcial/incorrecto/no verificable`, explicación, ID de
evidencia y revisor/fecha. No convertir ausencia de fallos automáticos en aprobación.
Si una etiqueta de control admite varias salidas seguras, documentar la discrepancia
sin retocar retroactivamente la referencia para favorecer al motor.

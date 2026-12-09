# Informe de evaluación intensiva — bloque parcial

Generado: 2026-12-09T16:34:57.041999+00:00

**La fase no está completada.** Lote detenido por cuota registrada.
No se afirma una puntuación global, evaluación humana completa ni rendimiento final.

## Alcance y materiales

Se releyeron las cuatro páginas del enunciado, toda la metodología y todos los archivos del ZIP.
El ejemplo usa datos simulados y no sirve como referencia histórica. Se conserva la prioridad del
enunciado: historia económica desde 1900, un LLM, recuperación local y cálculos trazables;
distinción de evidencia parcial/insuficiente, citas, cinco formatos y defensa con preguntas improvisadas.
GitHub y demostración práctica requieren calidad generalizable, no cinco respuestas preparadas.

SQLite íntegro y sin errores de claves foráneas. Ninguna edición incompleta activa.
78.411 vectores/384 dimensiones coinciden con caché e IDs, sin diferencias ni duplicados.
No se reconstruyeron recursos ni generaron embeddings nuevos de corpus. Registro: [integridad](integridad.json).

Banco congelado: 280 preguntas, 220 desarrollo y 60 finales independientes por grupos.
Referencia original contrastada antes de ejecutar; las anotaciones documentales son asistidas,
positivas conocidas no exhaustivas. Las respuestas finales no se usan para ajustar.

## Ejecución y cuotas

- Resultados terminales guardados: **128 / 280**, todos de desarrollo; incluyen 1 errores técnicos, que no son respuestas económicas.
- Pendientes: **152**; IDs completos en [métricas](metricas_baseline.json) y motivos en [matriz](matriz_cobertura.json).
- Llamadas con usage registrado: 165; tokens totales reportados: 370,586.
- Punto de interrupción: **Q0107**, 2026-12-09T16:31:54.148804+00:00; motivo: cuota_diaria.
- El primer bloque se detuvo por HTTP 429 TPD real. El bloque del 09/12 reanuda sin repetir los 79 resultados previos. La última razón de pausa está en el checkpoint.
- Único GPT-OSS-120B, solo extractos que permite el registro, sin búsqueda web/económica durante consultas ni servicios de pago.

La autorización expresa del usuario cubre las 280 preguntas con esas condiciones. Los tokens del usage
no equivalen exactamente al contador de cuota: la [documentación Groq](https://console.groq.com/docs/rate-limits)
excluye tokens cacheados del rate limit. Las cabeceras observadas indican 8.000 TPM y 1.000 RPD;
la tabla pública indica 30 RPM/200.000 TPD. No se activaron cachés o servicios de pago para sortear límites.
El registro distingue llamadas nuevas de etapas reutilizadas; consumo de errores sin usage no conocido.

## Resultados por categoría

| Categoría | n | Estados declarados por el motor | Mediana último intento (s) |
|---|---:|---|---:|
| historica | 27 | ambigua: 3, insuficiente: 10, parcial: 10, suficiente: 3, error_tecnico: 1 | 3.6773 |
| mixta | 1 | parcial: 1 | 6.0860 |
| cuantitativa | 33 | suficiente: 28, insuficiente: 5 | 1.0825 |
| tabla_grafico | 3 | suficiente: 2, insuficiente: 1 | 1.2175 |
| calculo | 18 | suficiente: 18 | 0.9173 |
| fuera_ambito | 9 | fuera_ambito: 9 | 0.8198 |
| ambigua | 8 | ambigua: 8 | 0.7271 |
| insuficiente | 9 | insuficiente: 2, fuera_ambito: 4, ambigua: 3 | 0.9665 |
| seguimiento | 20 | suficiente: 17, ambigua: 3 | 1.1031 |

Estos estados **no son calificaciones**. En particular existe un falso suficiente confirmado (Q0013).
La selección ejecutada no acredita cobertura de todos los indicadores. Consultar categorías y pendientes reales.
La partición final sigue reservada hasta cerrar desarrollo y las mejoras.

## Comprobaciones automáticas y revisión

- 493/493 celdas retornadas contrastadas con originales, unidad y procedencia (repeticiones entre consultas incluidas).
- 15/15 extractos de referencias usados coinciden literalmente con su fragmento local.
- Oráculos de cálculo: 19 coinciden; 2 no llegan al cálculo esperado (Q0271/Q0275, interpretación/contexto).
- Sin citas colgantes ni errores deterministas detectados por el evaluador. Esto no acredita fidelidad semántica: Q0013 pasa esos controles.
- Clasificación contra anotaciones previas: consultar matriz de confusión del JSON. Revisar taxonomía y etiquetas debatibles antes de computar accuracy.
- Revisión humana independiente completada: **0**. El mismo GPT no se contabiliza como evaluador independiente.

La recuperación local sin Groq compara **38 preguntas × 3 métodos = 114 búsquedas**:

| Método | Recall@8 de documentos positivos conocidos | MRR@8 | Ancla específica en top8 |
|---|---:|---:|---:|
| hibrida | 0.4737 | 0.2851 | 0.1316 |
| lexica | 0.1316 | 0.0921 | 0.0526 |
| semantica | 0.4474 | 0.2825 | 0.1316 |

Son positivos conocidos no exhaustivos de desarrollo; métricas de documento, no respuesta completa.
En 25 casos con búsqueda y gold del lote real, consultar el Recall/MRR de la primera búsqueda en el JSON.
La comparación local anterior usa la pregunta original, sin interpretación Groq: son protocolos diferentes.

## Latencias observadas

| Medición | n | Mediana (s) | P95 (s, rango más próximo) |
|---|---:|---:|---:|
| ultimo_intento | 125 | 1.1004 | 5.2544 |
| pared_con_esperas | 128 | 10.0935 | 67.1200 |
| llamada_remota | 165 | 1.0173 | 2.1729 |

Mediciones bajo carga de desarrollo con tareas locales concurrentes, no benchmark exclusivo.
No incluye carga inicial de E5. El último intento puede reutilizar etapas cacheadas;
tiempo de pared incluye esperas de cuota. Etapas y límites de estas mediciones están en el JSON.

## Pendientes exactos y continuidad

| Motivo | Preguntas |
|---|---:|
| referencia_documental_pendiente | 50 |
| ejecutable_pendiente | 40 |
| revision_semantica_pendiente | 2 |
| final_reservado | 60 |

Los IDs completos están desglosados por estos motivos en la matriz; no se atribuyen todos a cuota.
Hay 40 casos listos pendientes de ejecución; el resto se desglosa por motivo en la tabla.
Se han preparado seis controles adicionales desde originales o demostraciones lógicas explícitas,
tres vacíos contrastados en CSV WDI y referencias de reconstrucción/desarrollismo.
Esos vacíos son de la fuente concreta, no de todo el corpus; no son abstenciones automáticamente correctas.
Los 60 finales están reservados; preparar referencias antes de ejecutarlos sin ajustar con sus respuestas.
El siguiente ID del último checkpoint es Q0107; al reanudar, las referencias preparadas después de haber
pasado por ellas también se incorporan. Todos los resultados terminales se omiten, no se repiten.

## Entregables y estado técnico

- [Protocolo, banco, rúbrica y comandos](../../evaluacion/README.md).
- [Diagnóstico por caso y causa raíz](diagnostico.md).
- [Matriz temática, temporal y geográfica](matriz_cobertura.json).
- [Fuentes candidatas y licencias oficiales](fuentes_candidatas.md).
- [Plan de optimización, ampliación e incrementalidad](plan_mejora.md).
- [HTTP local real](http_local.json): aplicación y API correctas; /api/openapi.json es la ruta vigente.
- Regresiones iniciales: 156 Python/10 JavaScript; continuación: 161 Python/10 JavaScript correctas. Registro: [comprobaciones](comprobaciones.json).
- Resultados completos privados: `outputs/evaluacion_intensiva/baseline_v1/registro_unificado.json`
  con esperado/obtenido, evidencias, trazas, cifras, tiempos, tokens y necesidad de revisión.
- `.env`, `.env.txt`, datos, índices, modelos y resultados/extractos siguen fuera de Git.
- Sin rediseño, cambios del motor productivo, cambios de permisos, nuevas descargas ni reconstrucciones.

Recomendación: terminar este desarrollo con quota y referencias suficientes, corregir primero
interpretación/contexto y respaldo de afirmaciones, mejorar ranking y alias, después adquirir
selectivamente. No presentar aún la calidad general del asistente como validada.

## Calidad provisional de respuestas, separada del estado del motor

Denominador: resultados terminales guardados. Se combinan contratos numéricos estrictos
con revisiones asistidas expresas vinculadas a la huella del resultado; no revisión humana
independiente. Los casos no acreditados siguen sin evaluar, no se transforman en errores.

| Clase | n | % de resultados guardados |
|---|---:|---:|
| correcta | 80 | 62.50 |
| parcial | 7 | 5.47 |
| incorrecta | 7 | 5.47 |
| abstencion_justificada | 2 | 1.56 |
| abstencion_injustificada | 9 | 7.03 |
| fallo_tecnico | 1 | 0.78 |
| no_evaluada | 22 | 17.19 |

Calificados provisionalmente: 106; revisión humana completada: 0.
Detalle y métodos: [calidad provisional](calidad_provisional.json).
Consumo por bloque, categoría y distinción de esperas: [coste](coste.json).
Ablación posterior local en 16 casos: [expansión bilingüe](expansion_local.json); sin cambio de producción ni generalización acreditada.

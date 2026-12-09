# Informe de evaluación intensiva — bloque parcial

Generado: 2026-12-08T19:59:05.947134+00:00

**La fase no está completada.** El lote se detuvo ante el límite diario real de Groq.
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

- Preguntas terminadas: **79 / 280**, todas de desarrollo.
- Pendientes: **201**; IDs completos en [métricas](metricas_baseline.json) y motivos en [matriz](matriz_cobertura.json).
- Llamadas con usage registrado: 90; tokens totales reportados: 201,133.
- Punto de interrupción: **Q0029**, 2026-12-08T19:57:15.497041+00:00; motivo: cuota_diaria.
- HTTP 429 TPD real; reintento indicado por servidor conservado en el checkpoint privado. No se reinicia automáticamente.
- Único GPT-OSS-120B, solo extractos que permite el registro, sin búsqueda web/económica durante consultas ni servicios de pago.

La autorización expresa del usuario cubre las 280 preguntas con esas condiciones. Los tokens del usage
no equivalen exactamente al contador de cuota: la [documentación Groq](https://console.groq.com/docs/rate-limits)
excluye tokens cacheados del rate limit. Las cabeceras observadas indican 8.000 TPM y 1.000 RPD;
la tabla pública indica 30 RPM/200.000 TPD. No se activaron cachés o servicios de pago para sortear límites.
El registro distingue llamadas nuevas de etapas reutilizadas; consumo de errores sin usage no conocido.

## Resultados por categoría

| Categoría | n | Estados declarados por el motor | Mediana último intento (s) |
|---|---:|---|---:|
| historica | 8 | parcial: 4, insuficiente: 3, suficiente: 1 | 3.6719 |
| cuantitativa | 14 | suficiente: 14 | 1.0817 |
| calculo | 14 | suficiente: 14 | 0.9556 |
| fuera_ambito | 8 | fuera_ambito: 8 | 0.8198 |
| ambigua | 8 | ambigua: 8 | 0.7271 |
| insuficiente | 7 | insuficiente: 1, fuera_ambito: 3, ambigua: 3 | 0.9665 |
| seguimiento | 20 | suficiente: 17, ambigua: 3 | 1.1031 |

Estos estados **no son calificaciones**. En particular existe un falso suficiente confirmado (Q0013).
La muestra ejecutada está dominada por PIB/población, cálculos y seguimientos; no representa todos los indicadores.
Las mixtas, premisas falsas y la partición final siguen pendientes de ejecución.

## Comprobaciones automáticas y revisión

- 384/384 celdas retornadas contrastadas con originales, unidad y procedencia (repeticiones entre consultas incluidas).
- 6/6 extractos de referencias usados coinciden literalmente con su fragmento local.
- Oráculos de cálculo: 15 coinciden; 2 no llegan al cálculo esperado (Q0271/Q0275, interpretación/contexto).
- Sin citas colgantes ni errores deterministas detectados por el evaluador. Esto no acredita fidelidad semántica: Q0013 pasa esos controles.
- Clasificación: ocho controles de fuera de ámbito y ocho ambiguos coinciden con su anotación; seis de siete controles de insuficiencia discrepan. Revisar taxonomía y etiquetas antes de computar accuracy.
- Revisión humana independiente completada: **0**. El mismo GPT no se contabiliza como evaluador independiente.

La recuperación local sin Groq compara **32 preguntas × 3 métodos = 96 búsquedas**:

| Método | Recall@8 de documentos positivos conocidos | MRR@8 | Ancla específica en top8 |
|---|---:|---:|---:|
| hibrida | 0.5000 | 0.3219 | 0.1250 |
| lexica | 0.1562 | 0.1094 | 0.0625 |
| semantica | 0.4688 | 0.3188 | 0.1250 |

Son positivos conocidos no exhaustivos de desarrollo; métricas de documento, no respuesta completa.
En las ocho históricas del lote real, la primera búsqueda del motor obtiene Recall conocido/MRR 0,25.
La comparación local anterior usa la pregunta original, sin interpretación Groq: son protocolos diferentes.

## Latencias observadas

| Medición | n | Mediana (s) | P95 (s, rango más próximo) |
|---|---:|---:|---:|
| ultimo_intento | 77 | 1.0469 | 3.6823 |
| pared_con_esperas | 79 | 3.1930 | 63.8540 |
| llamada_remota | 90 | 0.9865 | 1.3898 |

No incluye carga inicial de E5. El último intento puede reutilizar etapas cacheadas;
tiempo de pared incluye esperas de cuota. Etapas y límites de estas mediciones están en el JSON.

## Pendientes exactos y continuidad

| Motivo | Preguntas |
|---|---:|
| ejecutable_pendiente | 74 |
| referencia_documental_pendiente | 56 |
| sin_dato_en_fuente_referencia | 3 |
| revision_semantica_pendiente | 8 |
| final_reservado | 60 |

Los IDs completos están desglosados por estos motivos en la matriz; no se atribuyen todos a cuota.
Hay 153 referencias preparadas de desarrollo: 79 ejecutadas y 74 listas pendientes.
Faltan referencias suficientes para 67 casos de desarrollo: 56 documentales/mixtos,
ocho premisas con revisión semántica y tres sin dato en su fuente canónica (sin demostrar ausencia global).
Los 60 finales están reservados; preparar referencias antes de ejecutarlos sin ajustar con sus respuestas.
El primer siguiente del checkpoint es Q0029; al reanudar, las referencias preparadas después de haber
pasado por ellas también se incorporan. Todos los resultados terminales se omiten, no se repiten.

## Entregables y estado técnico

- [Protocolo, banco, rúbrica y comandos](../../evaluacion/README.md).
- [Diagnóstico por caso y causa raíz](diagnostico.md).
- [Matriz temática, temporal y geográfica](matriz_cobertura.json).
- [Fuentes candidatas y licencias oficiales](fuentes_candidatas.md).
- [Plan de optimización, ampliación e incrementalidad](plan_mejora.md).
- [HTTP local real](http_local.json): aplicación y API correctas; /api/openapi.json es la ruta vigente.
- Regresiones: **156 pruebas Python** correctas (12,380 s), **10 pruebas JavaScript** correctas (225 ms).
- Resultados completos privados: `outputs/evaluacion_intensiva/baseline_v1/registro_unificado.json`
  con esperado/obtenido, evidencias, trazas, cifras, tiempos, tokens y necesidad de revisión.
- `.env`, `.env.txt`, datos, índices, modelos y resultados/extractos siguen fuera de Git.
- Sin rediseño, cambios del motor productivo, cambios de permisos, nuevas descargas ni reconstrucciones.

Recomendación: terminar este desarrollo con quota y referencias suficientes, corregir primero
interpretación/contexto y respaldo de afirmaciones, mejorar ranking y alias, después adquirir
selectivamente. No presentar aún la calidad general del asistente como validada.

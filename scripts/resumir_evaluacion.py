"""Informe publicable desde agregados; nunca copia respuestas ni extractos."""
from datetime import datetime, timezone
import json
from memoria_economica.evaluacion.referencias import RAIZ


def main():
    folder=RAIZ/'docs/evaluacion'
    metrics=json.loads((folder/'metricas_baseline.json').read_text(encoding='utf-8'))
    matrix=json.loads((folder/'matriz_cobertura.json').read_text(encoding='utf-8'))
    continuation=json.loads((RAIZ/'outputs/evaluacion_intensiva/baseline_v1/continuacion.json').read_text(encoding='utf-8'))
    lines=['# Informe de evaluación intensiva — bloque parcial', '',
        'Generado: '+datetime.now(timezone.utc).isoformat(), '',
        '**La fase no está completada.** El lote se detuvo ante el límite diario real de Groq.',
        'No se afirma una puntuación global, evaluación humana completa ni rendimiento final.', '',
        '## Alcance y materiales', '',
        'Se releyeron las cuatro páginas del enunciado, toda la metodología y todos los archivos del ZIP.',
        'El ejemplo usa datos simulados y no sirve como referencia histórica. Se conserva la prioridad del',
        'enunciado: historia económica desde 1900, un LLM, recuperación local y cálculos trazables;',
        'distinción de evidencia parcial/insuficiente, citas, cinco formatos y defensa con preguntas improvisadas.',
        'GitHub y demostración práctica requieren calidad generalizable, no cinco respuestas preparadas.', '',
        'SQLite íntegro y sin errores de claves foráneas. Ninguna edición incompleta activa.',
        '78.411 vectores/384 dimensiones coinciden con caché e IDs, sin diferencias ni duplicados.',
        'No se reconstruyeron recursos ni generaron embeddings nuevos de corpus. Registro: [integridad](integridad.json).', '',
        'Banco congelado: 280 preguntas, 220 desarrollo y 60 finales independientes por grupos.',
        'Referencia original contrastada antes de ejecutar; las anotaciones documentales son asistidas,',
        'positivas conocidas no exhaustivas. Las respuestas finales no se usan para ajustar.', '',
        '## Ejecución y cuotas', '',
        f"- Preguntas terminadas: **{metrics['ejecutadas']} / 280**, todas de desarrollo.",
        f"- Pendientes: **{len(metrics['pendientes'])}**; IDs completos en [métricas](metricas_baseline.json) y motivos en [matriz](matriz_cobertura.json).",
        f"- Llamadas con usage registrado: {metrics['llamadas_reales_registradas']}; tokens totales reportados: {metrics['tokens_reales_registrados']:,}.",
        f"- Punto de interrupción: **{continuation['siguiente']}**, {continuation['fecha_utc']}; motivo: {continuation['motivo']}.",
        '- HTTP 429 TPD real; reintento indicado por servidor conservado en el checkpoint privado. No se reinicia automáticamente.',
        '- Único GPT-OSS-120B, solo extractos que permite el registro, sin búsqueda web/económica durante consultas ni servicios de pago.', '',
        'La autorización expresa del usuario cubre las 280 preguntas con esas condiciones. Los tokens del usage',
        'no equivalen exactamente al contador de cuota: la [documentación Groq](https://console.groq.com/docs/rate-limits)',
        'excluye tokens cacheados del rate limit. Las cabeceras observadas indican 8.000 TPM y 1.000 RPD;',
        'la tabla pública indica 30 RPM/200.000 TPD. No se activaron cachés o servicios de pago para sortear límites.',
        'El registro distingue llamadas nuevas de etapas reutilizadas; consumo de errores sin usage no conocido.', '',
        '## Resultados por categoría', '',
        '| Categoría | n | Estados declarados por el motor | Mediana último intento (s) |',
        '|---|---:|---|---:|']
    for category, row in metrics['por_categoria'].items():
        states=', '.join(f'{key}: {value}' for key,value in row['estados'].items())
        latency=row['latencia_mediana_ultimo_intento']
        lines.append(f"| {category} | {row['n']} | {states} | {latency:.4f} |")
    lines += ['', 'Estos estados **no son calificaciones**. En particular existe un falso suficiente confirmado (Q0013).',
        'La muestra ejecutada está dominada por PIB/población, cálculos y seguimientos; no representa todos los indicadores.',
        'Las mixtas, premisas falsas y la partición final siguen pendientes de ejecución.', '',
        '## Comprobaciones automáticas y revisión', '',
        f"- {metrics['celdas_correctas']}/{metrics['celdas_contrastadas']} celdas retornadas contrastadas con originales, unidad y procedencia (repeticiones entre consultas incluidas).",
        f"- {metrics['extractos_literales_correctos']}/{metrics['extractos_contrastados']} extractos de referencias usados coinciden literalmente con su fragmento local.",
        f"- Oráculos de cálculo: {metrics['calculos_con_oraculo']['coinciden']} coinciden; {metrics['calculos_con_oraculo']['sin_coincidencia_o_sin_calculo']} no llegan al cálculo esperado (Q0271/Q0275, interpretación/contexto).",
        '- Sin citas colgantes ni errores deterministas detectados por el evaluador. Esto no acredita fidelidad semántica: Q0013 pasa esos controles.',
        '- Clasificación: ocho controles de fuera de ámbito y ocho ambiguos coinciden con su anotación; seis de siete controles de insuficiencia discrepan. Revisar taxonomía y etiquetas antes de computar accuracy.',
        '- Revisión humana independiente completada: **0**. El mismo GPT no se contabiliza como evaluador independiente.', '',
        'La recuperación local sin Groq compara **32 preguntas × 3 métodos = 96 búsquedas**:', '',
        '| Método | Recall@8 de documentos positivos conocidos | MRR@8 | Ancla específica en top8 |',
        '|---|---:|---:|---:|']
    retrieval=json.loads((folder/'recuperacion_local.json').read_text(encoding='utf-8'))
    for method,row in retrieval['metodos'].items():
        lines.append(f"| {method} | {row['recall_at_8_conocidos']:.4f} | {row['mrr_at_8_conocidos']:.4f} | {row['ancla_hit_at_8']:.4f} |")
    lines += ['', 'Son positivos conocidos no exhaustivos de desarrollo; métricas de documento, no respuesta completa.',
        'En las ocho históricas del lote real, la primera búsqueda del motor obtiene Recall conocido/MRR 0,25.',
        'La comparación local anterior usa la pregunta original, sin interpretación Groq: son protocolos diferentes.', '',
        '## Latencias observadas', '',
        '| Medición | n | Mediana (s) | P95 (s, rango más próximo) |',
        '|---|---:|---:|---:|']
    for name in ('ultimo_intento','pared_con_esperas','llamada_remota'):
        row=metrics['latencias_segundos'][name]
        lines.append(f"| {name} | {row['n']} | {row['mediana']:.4f} | {row['p95_rango_mas_proximo']:.4f} |")
    lines += ['', 'No incluye carga inicial de E5. El último intento puede reutilizar etapas cacheadas;',
        'tiempo de pared incluye esperas de cuota. Etapas y límites de estas mediciones están en el JSON.', '',
        '## Pendientes exactos y continuidad', '',
        '| Motivo | Preguntas |', '|---|---:|']
    for reason,ids in matrix['pendientes_por_motivo'].items():lines.append(f'| {reason} | {len(ids)} |')
    lines += ['', 'Los IDs completos están desglosados por estos motivos en la matriz; no se atribuyen todos a cuota.',
        'Hay 153 referencias preparadas de desarrollo: 79 ejecutadas y 74 listas pendientes.',
        'Faltan referencias suficientes para 67 casos de desarrollo: 56 documentales/mixtos,',
        'ocho premisas con revisión semántica y tres sin dato en su fuente canónica (sin demostrar ausencia global).',
        'Los 60 finales están reservados; preparar referencias antes de ejecutarlos sin ajustar con sus respuestas.',
        'El primer siguiente del checkpoint es Q0029; al reanudar, las referencias preparadas después de haber',
        'pasado por ellas también se incorporan. Todos los resultados terminales se omiten, no se repiten.', '',
        '## Entregables y estado técnico', '',
        '- [Protocolo, banco, rúbrica y comandos](../../evaluacion/README.md).',
        '- [Diagnóstico por caso y causa raíz](diagnostico.md).',
        '- [Matriz temática, temporal y geográfica](matriz_cobertura.json).',
        '- [Fuentes candidatas y licencias oficiales](fuentes_candidatas.md).',
        '- [Plan de optimización, ampliación e incrementalidad](plan_mejora.md).',
        '- [HTTP local real](http_local.json): aplicación y API correctas; /api/openapi.json es la ruta vigente.',
        '- Regresiones: **156 pruebas Python** correctas (12,380 s), **10 pruebas JavaScript** correctas (225 ms).',
        '- Resultados completos privados: `outputs/evaluacion_intensiva/baseline_v1/registro_unificado.json`',
        '  con esperado/obtenido, evidencias, trazas, cifras, tiempos, tokens y necesidad de revisión.',
        '- `.env`, `.env.txt`, datos, índices, modelos y resultados/extractos siguen fuera de Git.',
        '- Sin rediseño, cambios del motor productivo, cambios de permisos, nuevas descargas ni reconstrucciones.', '',
        'Recomendación: terminar este desarrollo con quota y referencias suficientes, corregir primero',
        'interpretación/contexto y respaldo de afirmaciones, mejorar ranking y alias, después adquirir',
        'selectivamente. No presentar aún la calidad general del asistente como validada.', '']
    (folder/'informe.md').write_text('\n'.join(lines),encoding='utf-8')
    print('Informe parcial generado desde agregados; sin respuestas ni extractos.')


if __name__=='__main__':main()

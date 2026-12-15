"""Informe offline de respuestas ya registradas; no vuelve a llamar al modelo."""
import json
from pathlib import Path
from statistics import mean
from memoria_economica.rag.recuperacion.unidades_explicativas import RAIZ, guardar, leer

OUT = RAIZ / 'outputs/fase12'
DOC = RAIZ / 'docs/fase12'


def main():
    annotations = leer(DOC / 'juicios.json')
    paths = sorted((OUT / 'respuestas').glob('*.json'))
    if len(paths) != 12:
        raise ValueError('Informe final requiere las doce respuestas; no repetir inferencias faltantes automáticamente.')
    text = ['# Fase 12 — respuestas completas',
            'Prueba pareada con recuperación automática previamente guardada. No hay contextos manuales ni respuestas de referencia introducidas en los datos. '
            'Juicios humanos exploratorios, no certificación estadística. Las cifras de estado del motor no son calificaciones de exactitud. '
            'Las fuentes originales se mantienen locales; aquí se publican respuestas generadas y localizadores.']
    summary = []; groups = {}
    for path in paths:
        d = leer(path); response = d['respuesta']; metrics = response['metricas']; key = path.stem
        context = leer(OUT / 'recuperacion' / path.name)
        rawpath = OUT / 'brutas' / path.name
        raw = leer(rawpath) if rawpath.exists() else {}
        if 'texto' in raw:
            original = raw['texto']
        else:
            original = '\n\n'.join(x['texto'] + ' [' + x['evidencia_id'] + ']' for x in raw.get('borrador', {}).get('afirmaciones', [])) or '(Sin afirmaciones propuestas.)'
        grade = annotations[key]
        text += [f'## {key}: {grade["resultado"]}', d['caso']['pregunta'],
                 f"Recuperación medida: {context['segundos']:.2f} s. Generación/pipeline con contexto guardado: {d['segundos_sin_recuperacion']:.2f} s. "
                 'No es una latencia extremo a extremo; no incluye la preparación en frío.',
                 '### Antes de validación del motor',
                 ('Texto natural recibido de Ollama.' if 'texto' in raw else 'Borrador normalizado por el cliente estable; no es una captura literal del JSON de red previo a ese cliente.'), original, '### Respuesta final del experimento', response['respuesta'],
                 '### Revisión', grade['motivo'],
                 'Rechazos: `' + json.dumps(metrics.get('rechazos_deterministas', []), ensure_ascii=False) + '`',
                 '### Fuentes recuperadas']
        sources = []
        for e in context['evidencias']:
            ref = e['referencia']
            source = {k: ref.get(k) for k in ('titulo', 'url', 'documento_id', 'archivo_sha256', 'fecha_publicacion', 'pagina_inicio', 'linea_inicio', 'offset_canonico_inicio', 'offset_canonico_fin', 'licencia')}
            source['id'] = e['evidencia_id']; sources.append(source)
            text += [f"- {source['id']}: [{source['titulo']}]({source['url']}); bloque {source['linea_inicio']}; documento {source['documento_id']}; offsets {source['offset_canonico_inicio']}–{source['offset_canonico_fin']}; SHA-256 {source['archivo_sha256']}; {source['licencia']}."]
        row = {'id': key, 'pregunta': d['caso']['pregunta'], **grade,
               'recuperacion_segundos': context['segundos'], 'pipeline_con_contexto_guardado_segundos': d['segundos_sin_recuperacion'],
               'tokens': metrics.get('tokens_total'), 'generacion': metrics.get('generacion'),
               'calculos': response.get('calculos'), 'fuentes': sources}
        summary.append(row); groups.setdefault(d['modo'], []).append(row)
    (DOC / 'respuestas_completas.md').write_text('\n\n'.join(text) + '\n', encoding='utf-8')
    aggregates = {}
    for mode, rows in groups.items():
        aggregates[mode] = {'n': len(rows), 'resultados': {k: sum(r['resultado'] == k for r in rows) for k in ('correcta', 'parcial', 'incorrecta', 'abstencion')},
                            'tokens': sum(r['tokens'] or 0 for r in rows),
                            'media_pipeline_contexto_guardado_segundos': mean(r['pipeline_con_contexto_guardado_segundos'] for r in rows),
                            'media_recuperacion_segundos': mean(r['recuperacion_segundos'] for r in rows)}
    guardar(DOC / 'resultados.json', {'advertencia': 'Seis parejas exploratorias. No equivale al rendimiento en preguntas desconocidas ni al banco final.', 'agregados': aggregates, 'respuestas': summary})
    print(json.dumps(aggregates, ensure_ascii=False))


if __name__ == '__main__':
    main()

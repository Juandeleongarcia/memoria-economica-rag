"""Informe de trazas ya guardadas: sin inferencia, red ni modificación del corpus."""
import json
from pathlib import Path
from memoria_economica.llm.fundamentado import interpretar_pasajes
from memoria_economica.rag.motor.esquemas import Borrador
from memoria_economica.rag.motor.validacion import validar

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/fase11'
DOC = ROOT / 'docs/fase11'


def load(p):
    return json.loads(p.read_text(encoding='utf-8'))


def text_claims(claims):
    return '\n\n'.join(x['texto'] + ' [' + x['evidencia_id'] + ']' for x in claims) or '(Sin afirmaciones publicables.)'


def main():
    lines = ['# Fase 11 — respuestas completas y trazabilidad',
             'Resultados observados, no respuestas de referencia ni contenido para ingesta. '
             'Los ensayos manuales son diagnósticos; no miden recuperación automática. '
             'La validación de diagnóstico comparte reglas con el servicio, pero no reproduce todas las guardias adicionales de MotorLocal. '
             'Una afirmación aceptada por reglas no equivale a una afirmación históricamente correcta.']
    for p in sorted((OUT / 'diagnostico').glob('*.json')):
        d = load(p)
        if d.get('no_ejecutada'):
            lines += [f'## {p.stem}', d['motivo']]
            continue
        if 'original' not in d:
            continue
        raw = d['original']
        original = raw.get('texto') if 'texto' in raw else text_claims(raw['afirmaciones']['afirmaciones'])
        lines += [f'## Manual: {p.stem}', d['pregunta'],
                  f"Tiempo: {d['segundos']:.2f} s.", '### Original', original or '(Sin respuesta final.)',
                  '### Tras reglas del diagnóstico', text_claims(d['validas']),
                  'Rechazos: `' + json.dumps(d['rechazos'], ensure_ascii=False) + '`']
        for e in d['contexto']:
            r = e['referencia']
            lines += [f"- {e['evidencia_id']}: {r['titulo']} — {r.get('url', '')}; fragmento {e.get('fragmento_id')}; SHA-256 {r.get('archivo_sha256')}"]
    for name in ['pasajes/diagnostico.json', 'alternativa.json']:
        d = load(OUT / name)
        raw = d.get('original') or text_claims(d['borrador']['afirmaciones'])
        lines += [f'## Manual: {name}', d['pregunta'],
                  f"Tiempo: {d.get('segundos', d.get('metricas', {}).get('segundos', 0)):.2f} s.",
                  '### Original', raw, '### Tras reglas originales', text_claims(d['validas']),
                  'Rechazos: `' + json.dumps(d['rechazos'], ensure_ascii=False) + '`']
    grades = {
        'A1': ('parcial', 'Evidencias pertinentes, pero redundantes: repite el mismo pasaje y explica poco la relación institucional.'),
        'A2': ('parcial', 'No recupera los instrumentos de Dawes; no resuelve la comparación solicitada.'),
        'A3': ('incorrecta', 'Amplía indebidamente el año explícito; mezcla versiones de datos y el impacto sanitario con el económico.'),
        'B1': ('incorrecta', 'Confunde los objetivos de creación de Bretton Woods con su crisis posterior, bajo Kennedy y Johnson.'),
        'B2': ('parcial', 'Contraste general pertinente; falta explicar instrumentos e instituciones de cooperación de posguerra.'),
        'B3': ('incorrecta', 'Cálculo determinista correcto, pero la narración confunde paro total con duración del desempleo y atribuye al Banco Mundial un pasaje del Banco de España.'),
    }
    stats = []
    offline = []
    for folder in [OUT, OUT / 'alternativa_automatica']:
        for p in sorted((folder / 'automaticas').glob('*.json')):
            d = load(p); r = d['respuesta']; grade, error = grades[p.stem]
            lines += [f'## Automática: {p.stem} — {grade}', d['pregunta'],
                      f"Tiempo completo registrado: {d['segundos']:.2f} s. {error}",
                      '### Antes de validación', d['original']['texto'],
                      '### Respuesta publicada durante el experimento', r['respuesta']]
            refs = []
            for e in r.get('referencias', []):
                ref = e.get('referencia', {})
                refs.append({'id': e.get('evidencia_id'), 'titulo': ref.get('titulo'), 'url': ref.get('url'), 'fragmento_id': e.get('fragmento_id')})
            lines += ['Fuentes: `' + json.dumps(refs, ensure_ascii=False) + '`']
            m = r['metricas']; g = m.get('generacion', {})
            stats.append({'id': p.stem, 'pregunta': d['pregunta'], 'juicio_manual': grade,
                          'error': error, 'segundos': d['segundos'], 'tokens': m.get('tokens_total'),
                          'recuperacion_segundos': m.get('recuperacion_segundos'), 'generacion': g,
                          'referencias': refs})
            if p.stem.startswith('B'):
                raw = d['original']
                claims, missing, rejected = interpretar_pasajes(raw['texto'], raw['fuentes'])
                b = Borrador.model_validate({'afirmaciones': claims, 'aspectos_sin_evidencia': missing})
                ev = load(folder / 'contextos_automaticos' / p.name)['evidencias']
                accepted, reasons = validar(b, ev, por_oraciones=True)
                offline.append({'id': p.stem, 'tipo': 'revalidacion_offline_no_nueva_inferencia',
                                'validas': [a.model_dump() for _, a in accepted], 'rechazos': reasons, 'formato': rejected})
    DOC.mkdir(parents=True, exist_ok=True)
    (DOC / 'respuestas_completas.md').write_text('\n\n'.join(lines) + '\n', encoding='utf-8')
    (DOC / 'resultados.json').write_text(json.dumps({'criterio': 'Correcta solo si contesta todas las partes esenciales sin errores materiales; juicio manual exploratorio, no evaluación final.',
        'muestra': stats, 'correctas': 0, 'parciales': 3, 'incorrectas': 3,
        'advertencia': 'Dos configuraciones y preguntas distintas: no usar estos seis casos como comparación A/B ni como estimación poblacional.'}, ensure_ascii=False, indent=2), encoding='utf-8')
    (OUT / 'revalidacion_offline.json').write_text(json.dumps(offline, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Informe generado desde trazas; ninguna inferencia ni llamada de red.')


if __name__ == '__main__':
    main()

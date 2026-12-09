"""Calidad provisional: contratos numéricos estrictos y revisión asistida expresa.

No usa estados del motor como aciertos semánticos ni pide al LLM calificar.
"""
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from memoria_economica.evaluacion.referencias import RAIZ, banco, guardar, sha

CLASES=('correcta','parcial','incorrecta','abstencion_justificada','abstencion_injustificada','fallo_tecnico','no_evaluada')


def criterio_numerico(case, gold, result, checks):
    response=result['respuesta']
    if gold.get('tipo')!='numerica' or response['estado']!='suficiente':return False
    expected={str(o['observacion_id']) for o in gold.get('observaciones',[])}
    actual={str(o.get('observacion_id')) for o in response.get('evidencias_cuantitativas',[])}
    if not expected or actual!=expected:return False
    if checks['errores_deterministas'] or checks['celdas_contrastadas']!=checks['celdas_correctas']:return False
    if checks['celdas_contrastadas']!=len(response.get('evidencias_cuantitativas',[])):return False
    if gold.get('calculo_esperado') is not None and checks.get('calculo_contra_oraculo') is not True:return False
    if gold.get('calculo_esperado') is None and response.get('calculos'):return False
    question=case['pregunta'].casefold()
    if 'tabla' in question and not response.get('tablas'):return False
    if ('gráfico' in question or 'grafico' in question) and not response.get('graficos'):return False
    # Un oráculo para un único territorio no valida una comparación multipaís.
    if len(case.get('territorios',[]))!=1:return False
    return True


def main():
    run=RAIZ/'outputs/evaluacion_intensiva/baseline_v1'
    report=json.loads((run/'informe_automatico.json').read_text(encoding='utf-8'))
    checks={r['id']:r for r in report['resultados']}
    cases={c['id']:c for c in banco('desarrollo')+banco('final')}
    annotations=json.loads((RAIZ/'evaluacion/revisiones_asistidas.json').read_text(encoding='utf-8'))
    annotations={a['id']:a for a in annotations['casos']}
    rows=[]
    for qid,check in checks.items():
        path=run/'resultados'/(qid+'.json');result=json.loads(path.read_text(encoding='utf-8'))
        gold=json.loads((run.parent/'referencias'/(qid+'.json')).read_text(encoding='utf-8'))
        row={'id':qid,'tipo':cases[qid]['tipo'],'clase':'no_evaluada','metodo':'pendiente',
             'revision_humana':'pendiente','motivo':'Sin clasificación de calidad suficiente; el estado del motor no se usa como etiqueta.'}
        if result['respuesta']['estado']=='error_tecnico':
            row.update(clase='fallo_tecnico',metodo='contrato_error_tecnico',
                motivo='Solicitud terminó con error técnico registrado; no es una respuesta económica incorrecta ni abstención por falta de corpus.')
        elif qid in annotations:
            a=annotations[qid]
            if sha(path)!=a['resultado_sha256']:raise ValueError('Resultado revisado cambiado: no aplicar anotación antigua.')
            row.update(clase=a['clase'],metodo='revision_asistida_no_ciega_no_humana',motivo=a['motivo'],causa=a['causa'])
        elif criterio_numerico(cases[qid],gold,result,check):
            row.update(clase='correcta',metodo='contrato_numerico_determinista',
                motivo='Conjunto exacto de observaciones originales, unidad/procedencia contrastadas, cálculo independiente si solicitado y salidas pedidas presentes. No acredita semántica general.')
        if row['clase'] not in CLASES:raise ValueError('Clase no prevista')
        rows.append(row)
    total=len(rows);counts=Counter(r['clase'] for r in rows);evaluated=total-counts['no_evaluada'];groups=defaultdict(list)
    for row in rows:groups[row['tipo']].append(row)
    stats={'fecha_utc':datetime.now(timezone.utc).isoformat(),'revision':'baseline_v1','ejecutadas':total,
        'calificadas_provisionalmente':evaluated,'revision_humana_completada':0,
        'clases':{c:{'n':counts[c],'porcentaje_sobre_ejecutadas':100*counts[c]/total if total else None,
            'porcentaje_sobre_calificadas':100*counts[c]/evaluated if evaluated and c!='no_evaluada' else None} for c in CLASES},
        'metodos':dict(Counter(r['metodo'] for r in rows)),
        'por_categoria':{k:{'n':len(rs),'clases':dict(Counter(x['clase'] for x in rs))} for k,rs in groups.items()},
        'limites':['Calificación provisional, no certificación humana independiente ni accuracy del banco completo.',
            'Reglas numéricas conservadoras; los casos no acreditados no se convierten en errores.',
            'Revisión asistida posterior no ciega; referencias de las preguntas siguen siendo anteriores a su ejecución.',
            'Clase abstención se reserva al rechazo total por insuficiencia; ambigüedad incorrecta se clasifica como interpretación incorrecta cuando está contrastada.'],
        'resultados':rows}
    guardar(RAIZ/'docs/evaluacion/calidad_provisional.json',stats)
    print(json.dumps({k:v for k,v in stats.items() if k not in ('resultados','limites')},ensure_ascii=False))


if __name__=='__main__':main()

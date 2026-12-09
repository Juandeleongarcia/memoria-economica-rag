"""Comprobaciones deterministas y diagnóstico, sin usar el LLM como juez."""
from collections import Counter,defaultdict
from decimal import Decimal
import json
import re
import sqlite3
from statistics import median
from math import ceil
from .referencias import RAIZ,banco,guardar,Originales

SALIDA=RAIZ/'outputs/evaluacion_intensiva'

def relevancia(ids,positivos,k=8):
    """Recall sobre positivos conocidos, no exhaustividad del corpus."""
    if not positivos:return None
    relevant=set(map(str,positivos));ranking=list(map(str,ids))[:k]
    positions=[i for i,x in enumerate(ranking,1) if x in relevant]
    return {'recall_positivos_conocidos':len(set(ranking)&relevant)/len(relevant),
            'reciprocal_rank':1/min(positions) if positions else 0.,'k':k}

def calificar_control(esperado,estado):
    if esperado not in ('fuera_ambito','ambigua','insuficiente'):return None
    return esperado==estado


def distribucion(valores):
    xs=sorted(v for v in valores if v is not None)
    return {'n':len(xs),'mediana':median(xs) if xs else None,
            'p95_rango_mas_proximo':xs[ceil(.95*len(xs))-1] if xs else None,
            'minimo':min(xs) if xs else None,'maximo':max(xs) if xs else None}

def informe(revision='baseline_v1'):
    cases={c['id']:c for c in banco('desarrollo')+banco('final')}
    run=SALIDA/revision;paths=sorted((run/'resultados').glob('*.json'));results=[json.loads(p.read_text(encoding='utf-8')) for p in paths]
    db=sqlite3.connect((RAIZ/'data/processed/memoria_economica.sqlite3').as_uri()+'?mode=ro',uri=True);db.row_factory=sqlite3.Row
    rows={};numeric=[]
    for r in results:
        for o in r['respuesta'].get('evidencias_cuantitativas',[]):
            if o.get('valor_decimal') is None or 'observacion_id' not in o:continue
            numeric.append(o);oid=str(o['observacion_id'])
            if oid not in rows:
                row=db.execute('''SELECT o.*,s.territorio_id,s.indicador_id,s.fuente_id,u.etiqueta as unidad,a.ruta_local,a.formato,a.sha256 AS archivo_sha256 FROM observaciones_vigentes o JOIN series s USING(serie_id) JOIN unidades u USING(unidad_id) JOIN archivos a USING(archivo_id) WHERE o.observacion_id=?''',(int(oid),)).fetchone()
                if row:rows[oid]=dict(row)
    originals=Originales();originals.precargar(list(rows.values()))
    summary=[];unified=[];confusion=Counter();aggregates=defaultdict(list);positive_metrics=[]
    for result in results:
        case=cases[result['id']];r=result['respuesta'];gpath=SALIDA/'referencias'/(case['id']+'.json');gold=json.loads(gpath.read_text(encoding='utf-8'))
        check={'id':case['id'],'tipo':case['tipo'],'dificultad':case['dificultad'],'particion':case['particion'],
            'estado':r['estado'],'errores_deterministas':[],'diagnostico':[],'revision_humana_requerida':True,
            'fidelidad_semantica':'no puntuada automáticamente','completitud_semantica':'no puntuada automáticamente',
            'latencia_ultimo_intento':r.get('metricas',{}).get('total_segundos'),'latencia_pared_con_esperas':result['latencia_pared_con_esperas'],
            'interpretacion':r.get('metricas',{}).get('parametros'),'etapas_segundos':{s:r.get('metricas',{}).get(s+'_segundos') for s in ('interpretacion','consulta_calculo','recuperacion','generacion','validacion')},
            'rechazos_deterministas':r.get('metricas',{}).get('rechazos_deterministas',[]),
            'juicio_mismo_llm':{'independiente':False,'detalle':r.get('metricas',{}).get('juicios')},
            'fuentes_usadas':sorted({e.get('referencia',e).get('fuente_id','') for e in r.get('referencias',[])})}
        if gold['tipo']=='contrato':
            correct=calificar_control(gold['esperado'],r['estado']);check['clasificacion_contra_anotacion']=correct;confusion[(gold['esperado'],r['estado'])]+=1
            if not correct:check['diagnostico'].append('interpretacion_o_alcance_a_revisar')
        checks=[]
        for o in r.get('evidencias_cuantitativas',[]):
            if o.get('valor_decimal') is None or 'observacion_id' not in o:continue
            row=rows.get(str(o['observacion_id']));valid=bool(row and originals.comprobar(row))
            for key in ('valor_decimal','unidad','periodo_original','territorio_id','fuente_id'):
                if row and key in o and str(o[key])!=str(row[key]):valid=False
            checks.append(valid)
        check['celdas_contrastadas']=len(checks);check['celdas_correctas']=sum(checks)
        if checks and not all(checks):check['errores_deterministas'].append('valor_unidad_territorio_periodo_o_procedencia')
        if gold['tipo'] in ('numerica','mixta') and gold.get('observaciones'):
            expected={str(o['observacion_id']) for o in gold['observaciones']};actual={str(o.get('observacion_id')) for o in r.get('evidencias_cuantitativas',[])}
            check['cobertura_observaciones_referencia']=len(expected&actual)/len(expected) if expected else None
            check['calculo_contra_oraculo']=None
            if gold.get('calculo_esperado') is not None:
                calcs=r.get('calculos',[]);expected_value=Decimal(gold['calculo_esperado'])
                check['calculo_contra_oraculo']=any(abs(Decimal(c['resultado_decimal'])-expected_value)<=Decimal('1e-18') for c in calcs if c.get('resultado_decimal') is not None)
                if calcs and not check['calculo_contra_oraculo']:check['diagnostico'].append('calculo_o_interpretacion_diferente_revisar_parametros_y_extremos')
            if not actual and expected:
                check['diagnostico'].append('existe_evidencia_original_en_fuente_referencia')
                check['diagnostico'].append('ambiguedad_de_seleccion' if r['estado']=='ambigua' else 'abstencion_con_datos_disponibles' if r['estado']=='insuficiente' else 'fallo_tecnico_o_clasificacion')
        literal=[];reference_ids={e['evidencia_id'] for e in r.get('referencias',[])}
        for citation in re.findall(r'\[((?:D|O|C)\d+)\]',r['respuesta']):
            if citation not in reference_ids:check['errores_deterministas'].append('cita_sin_referencia')
        for e in r.get('referencias',[]):
            if e.get('texto') and e.get('fragmento_id'):
                original=db.execute('SELECT texto FROM fragmentos_vigentes WHERE fragmento_id=?',(int(e['fragmento_id']),)).fetchone()
                literal.append(bool(original and e['texto'] in original['texto']))
        check['extractos_literales_contrastados']=len(literal);check['extractos_literales_correctos']=sum(literal)
        if literal and not all(literal):check['errores_deterministas'].append('extracto_no_literal')
        document_gold=gold.get('documental',gold)
        if document_gold.get('qrels_documentos_positivos_conocidos'):
            searches=result.get('recuperaciones',[])
            if searches:
                first=searches[0]['resultados'];m=relevancia([e['documento_id'] for e in first],document_gold['qrels_documentos_positivos_conocidos'])
                check['recuperacion_documentos_positivos_conocidos']=m;positive_metrics.append(m)
                anchors=set(document_gold['fragmentos_con_ancla']);check['ancla_en_top8']=bool(anchors&{e['fragmento_id'] for e in first}) if anchors else None
                if not m['recall_positivos_conocidos']:check['diagnostico'].append('documento_positivo_no_recuperado_en_top8_local')
                elif check['ancla_en_top8'] is False:check['diagnostico'].append('documento_recuperado_pero_no_fragmento_con_ancla')
            if r['estado']=='insuficiente':check['diagnostico'].append('referencia_documental_disponible_abstencion_a_revisar')
        check['resultado_automatico']='fallo_determinista' if check['errores_deterministas'] else 'sin_fallos_deterministas_detectados_no_certifica_calidad'
        summary.append(check);aggregates[case['tipo']].append(check)
        unified.append({'id':case['id'],'pregunta':case['pregunta'],'tipo':case['tipo'],'dificultad':case['dificultad'],
            'respuesta_obtenida':r['respuesta'],'respuesta_esperada':gold.get('respuesta_esperada',gold.get('esperado')),
            'referencia_previa':gold,'fuentes_recuperadas':result.get('recuperaciones',[]),'fuentes_utilizadas':r.get('referencias',[]),
            'comprobaciones':check,'metricas_motor':r.get('metricas',{}),'llamadas_nuevas_ultimo_intento':result.get('llamadas_reales',[])})
        guardar(run/'juicios_automaticos'/(case['id']+'.json'),check)
    report={'revision':revision,'total_banco':280,'desarrollo':220,'final':60,'ejecutadas':len(summary),
        'pendientes':[c for c in cases if c not in {r['id'] for r in summary}],
        'estados':dict(Counter(r['estado'] for r in summary)),
        'por_categoria':{k:{'n':len(rs),'estados':dict(Counter(x['estado'] for x in rs)),'fallos_deterministas':sum(bool(x['errores_deterministas']) for x in rs),
            'latencia_mediana_ultimo_intento':median(x['latencia_ultimo_intento'] for x in rs if x['latencia_ultimo_intento'] is not None) if any(x['latencia_ultimo_intento'] is not None for x in rs) else None} for k,rs in aggregates.items()},
        'clasificacion_contra_anotaciones_previas':[{'esperado':a,'obtenido':b,'n':n} for (a,b),n in sorted(confusion.items())],
        'celdas_contrastadas':sum(x['celdas_contrastadas'] for x in summary),'celdas_correctas':sum(x['celdas_correctas'] for x in summary),
        'extractos_contrastados':sum(x['extractos_literales_contrastados'] for x in summary),'extractos_literales_correctos':sum(x['extractos_literales_correctos'] for x in summary),
        'recuperacion_positivos_conocidos':{'n':len(positive_metrics),'recall_at_8':sum(x['recall_positivos_conocidos'] for x in positive_metrics)/len(positive_metrics) if positive_metrics else None,'mrr_at_8':sum(x['reciprocal_rank'] for x in positive_metrics)/len(positive_metrics) if positive_metrics else None,
          'limite':'Documentos positivos conocidos de desarrollo, anotados desde fuentes originales; etiquetas no exhaustivas. No mide fidelidad ni completitud.'},
        'revision_humana':'pendiente; no se atribuye al usuario ninguna revisión ni al mismo LLM independencia',
        'resultados':summary}
    calls=[]
    if (run/'llamadas.jsonl').exists():calls=[json.loads(line) for line in (run/'llamadas.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    report['llamadas_reales_registradas']=len(calls);report['tokens_reales_registrados']=sum(c['tokens_total'] for c in calls)
    report['calculos_con_oraculo']={'n':sum(x.get('calculo_contra_oraculo') is not None for x in summary),
        'coinciden':sum(x.get('calculo_contra_oraculo') is True for x in summary),
        'sin_coincidencia_o_sin_calculo':sum(x.get('calculo_contra_oraculo') is False for x in summary),
        'nota':'La ausencia o diferencia de cálculo exige revisar interpretación y parámetros; no demuestra fallo del algoritmo.'}
    report['latencias_segundos']={'ultimo_intento':distribucion(x['latencia_ultimo_intento'] for x in summary),
        'pared_con_esperas':distribucion(x['latencia_pared_con_esperas'] for x in summary),
        'llamada_remota':distribucion(c.get('latencia_segundos') for c in calls),
        'etapas_ultimo_intento':{stage:distribucion(x['etapas_segundos'][stage] for x in summary)
            for stage in ('interpretacion','consulta_calculo','recuperacion','generacion','validacion')},
        'limite':'No incluye arranque de E5. El último intento puede reutilizar etapas cacheadas; pared incluye esperas de cuota. Carga de desarrollo con tareas locales concurrentes, no benchmark exclusivo.'}
    report['evaluacion_independiente_humana_completada']=0
    report['limite_tokens']='Usage de llamadas exitosas/rechazadas con usage: no cuenta dos veces caché ni estima tokens de errores sin usage.'
    guardar(run/'informe_automatico.json',report)
    guardar(run/'registro_unificado.json',unified)
    # Publicar únicamente agregados; nunca respuestas, fragmentos o conversaciones.
    guardar(RAIZ/'docs/evaluacion/metricas_baseline.json',{k:v for k,v in report.items() if k not in ('resultados',)})
    db.close();print(json.dumps({k:v for k,v in report.items() if k not in ('resultados','pendientes')},ensure_ascii=False,indent=2))

if __name__=='__main__':informe()

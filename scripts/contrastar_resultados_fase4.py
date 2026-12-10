"""Contraste independiente de originales, citas y cálculos; no juez semántico."""
import json,re
from collections import Counter,defaultdict
from decimal import Decimal
from memoria_economica.evaluacion.referencias import RAIZ,guardar,Originales,calcular,sha
from memoria_economica.evaluacion.metricas import distribucion
from memoria_economica.rag.almacenamiento.base import conectar

def resultados():
    latest={};executions=[]
    for folder in ['v2/aceptacion','correccion_numerica','cierre','reparaciones']:
        for path in (RAIZ/'outputs/fase4'/folder).glob('*.json'):
            if not re.fullmatch('[PV][0-9]+',path.stem):continue
            j=json.loads(path.read_text(encoding='utf-8'));j['archivo_resultado']=path.relative_to(RAIZ).as_posix();latest[j['id']]=j;executions.append(j)
    return latest,executions

def main():
    latest,runs=resultados()
    if len(latest)!=21:raise ValueError('Esperar al cierre de los 21 casos distintos')
    original_rows={};docchecks=[];calcs=[]
    with conectar(solo_lectura=True) as db:
        for qid,case in latest.items():
            response=case['respuesta']
            for o in response['evidencias_cuantitativas']:
                row=db.execute('SELECT o.*,a.ruta_local,a.formato,a.sha256 AS archivo_sha256 FROM observaciones_vigentes o JOIN archivos a USING(archivo_id) WHERE o.observacion_id=?',(int(o['observacion_id']),)).fetchone()
                if not row or Decimal(row['valor_decimal'])!=Decimal(o['valor_decimal']):raise ValueError('Observación publicada no coincide con SQLite')
                original_rows[int(o['observacion_id'])]=dict(row)
            for e in response['referencias']:
                if 'texto' not in e:continue
                row=db.execute('SELECT texto FROM fragmentos_vigentes WHERE fragmento_id=?',(int(e['fragmento_id']),)).fetchone()
                ok=bool(row and row[0][e['offset_extracto_inicio']:e['offset_extracto_fin']]==e['texto'])
                docchecks.append({'caso':qid,'fragmento_id':str(e['fragmento_id']),'literalidad':ok,'titulo':e['referencia']['titulo'],'pagina_inicio':e['referencia'].get('pagina_inicio'),'pagina_fin':e['referencia'].get('pagina_fin')})
            for calc in response['calculos']:
                refs=calc['referencias'];op=calc['operacion'];years=int(refs[-1]['periodo_original'][:4])-int(refs[0]['periodo_original'][:4])
                oracle=calcular([r['valor_decimal'] for r in refs],op,years)
                ok=abs(Decimal(oracle)-Decimal(calc['resultado_decimal']))<Decimal('1e-35')
                calcs.append({'caso':qid,'operacion':op,'resultado_decimal':calc['resultado_decimal'],'oraculo_decimal':oracle,'correcto':ok})
    formats=defaultdict(list)
    for row in original_rows.values():formats[row['formato']].append(row)
    comparisons=[];classic=Originales();classic.precargar([r for fmt,rows in formats.items() if fmt in ('CSV','XLSX') for r in rows])
    for fmt,rows in formats.items():
        loaded={}
        for r in rows:
            if fmt in ('CSV','XLSX'):ok=classic.comprobar(r)
            elif fmt=='JSON':
                path=RAIZ/r['ruta_local']
                if str(path) not in loaded:loaded[str(path)]=(json.loads(path.read_text(encoding='utf-8-sig'),parse_float=Decimal),sha(path))
                data,h=loaded[str(path)];offset=json.loads(r['localizador_json'])['offset_json_stat'];values=data['value']
                value=values.get(str(offset)) if isinstance(values,dict) else values[offset]
                ok=value is not None and Decimal(str(value))==Decimal(r['valor_decimal']) and h==r['archivo_sha256']
            else:raise ValueError('Formato no contrastado: '+fmt)
            comparisons.append({'observacion_id':str(r['observacion_id']),'formato':fmt,'correcto':ok})
    report={'fecha':'2026-12-10','casos_distintos':len(latest),'ejecuciones_conservadas':len(runs),'llamadas_llm_reales':sum(r['respuesta']['metricas']['numero_llamadas'] for r in runs),
        'observaciones_distintas_contrastadas':len(comparisons),'observaciones_correctas':sum(r['correcto'] for r in comparisons),'formatos_contrastados':dict(Counter(r['formato'] for r in comparisons)),
        'citas_comprobadas':docchecks,'calculos':calcs,'fallos':sum(not r['correcto'] for r in comparisons)+sum(not r['literalidad'] for r in docchecks)+sum(not r['correcto'] for r in calcs),
        'casos':[{k:j[k] for k in ('id','categoria','archivo_resultado')}|{'estado_motor':j['respuesta']['estado'],'metricas':j['respuesta']['metricas']} for j in latest.values()],
        'tokens_todas_ejecuciones':sum(j['respuesta']['metricas'].get('tokens_total',0) for j in runs),
        'latencia_ultimas_con_llm':distribucion(j['respuesta']['metricas']['total_segundos'] for j in latest.values() if j['respuesta']['metricas']['numero_llamadas']),
        'latencia_ultimas_sin_llm':distribucion(j['respuesta']['metricas']['total_segundos'] for j in latest.values() if not j['respuesta']['metricas']['numero_llamadas']),
        'simulacion_cinco_original':[{'id':j['id'],'segundos':j['respuesta']['metricas']['total_segundos']} for j in runs if j.get('simulacion_cinco')],
        'limite':'Literalidad y cifras verificadas NO acreditan pertinencia, causalidad ni completitud semántica. Las ejecuciones corregidas no borran fallos anteriores. Primeros cinco medidos antes de los controles temporales finales, sin repetición artificial del simulacro.'}
    guardar(RAIZ/'docs/fase4/contraste.json',report)
    if report['fallos']:raise ValueError('Fallo en contraste independiente')
    print(json.dumps({k:v for k,v in report.items() if k not in ('casos','citas_comprobadas')},ensure_ascii=False))

if __name__=='__main__':main()

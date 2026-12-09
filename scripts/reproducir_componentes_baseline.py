"""Reproduce planes registrados con correcciones locales; NO es una nueva respuesta LLM."""
import json
from collections import Counter
from decimal import Decimal
from memoria_economica.evaluacion.referencias import RAIZ,banco,guardar,sha
from memoria_economica.rag.almacenamiento.consultas import Consultas,EvidenciaInsuficiente,SeleccionAmbigua
from memoria_economica.rag.almacenamiento.calculos import SeriesIncompatibles
from memoria_economica.rag.motor.esquemas import Plan
from memoria_economica.rag.motor.interpretacion import ajustar_plan
from memoria_economica.rag.motor.catalogo import Catalogo
from memoria_economica.rag.motor.cuantitativo import Cuantitativo


def main():
    root=RAIZ/'outputs/evaluacion_intensiva';previous={};records=[];diagnosis=[]
    q=Consultas();catalog=Catalogo(q);numeric=Cuantitativo(q,catalog)
    try:
        for case in sorted(banco('desarrollo'),key=lambda c:(c['grupo'],c.get('turno',0))):
            path=root/'baseline_v1/resultados'/(case['id']+'.json')
            if not path.exists():continue
            old=json.loads(path.read_text(encoding='utf-8'));r=old['respuesta'];params=r.get('metricas',{}).get('parametros');changes=[]
            reference=json.loads((root/'referencias'/(case['id']+'.json')).read_text(encoding='utf-8'))
            before=previous.get(case['grupo']);plan=None
            if params:plan,changes=ajustar_plan(Plan.model_validate(params),case['pregunta'],before)
            causes=[]
            if changes:causes.append('interpretacion_contrato')
            if r['estado']=='error_tecnico':causes.append('formato_o_servicio')
            dg=reference.get('documental',reference)
            positives=set(map(str,dg.get('qrels_documentos_positivos_conocidos',[])));anchors=set(map(str,dg.get('fragmentos_con_ancla',[])))
            found={str(f['documento_id']) for s in old.get('recuperaciones',[]) for f in s['resultados']}
            passages={str(f['fragmento_id']) for s in old.get('recuperaciones',[]) for f in s['resultados']}
            if positives and old.get('recuperaciones'):
                if not positives&found:causes.append('documento_positivo_no_recuperado')
                elif not anchors&passages:causes.append('documento_sin_pasaje_ancla')
                else:causes.append('seleccion_generacion_o_validacion_por_revisar')
            diagnosis.append({'id':case['id'],'baseline_sha256':sha(path),'tipo':case['tipo'],'estado':r['estado'],'causas_observables':causes,'ajustes':changes,
                'limite':'Positivos conocidos no exhaustivos; no demuestra ausencia global ni aprobación semántica.'})
            if plan and reference.get('tipo')=='numerica':
                record={'id':case['id'],'ajustes':changes,'estado_baseline':r['estado'],'resultado':'no_ejecutado'}
                try:
                    if plan.intencion=='ambigua' or plan.aclaracion:raise EvidenciaInsuficiente('Persisten parámetros ambiguos')
                    result=numeric.ejecutar(plan)
                    expected={str(o['observacion_id']):str(o['valor_decimal']) for o in reference.get('observaciones',[])}
                    actual={str(o['observacion_id']):str(o['valor_decimal']) for o in result['observaciones'] if 'observacion_id' in o}
                    record.update(resultado='ejecutado',observaciones_esperadas=len(expected),observaciones_obtenidas=len(actual),observaciones_coinciden=bool(expected) and actual==expected,
                        calulos=[{'resultado_decimal':c['resultado_decimal'],'unidad':c['unidad']} for c in result['calculos']])
                    target=reference.get('calculo_esperado')
                    record['calculo_coincide']=any(abs(Decimal(c['resultado_decimal'])-Decimal(target))<=Decimal('1e-18') for c in result['calculos']) if target is not None else None
                    if not result['faltantes']:previous[case['grupo']]={'parametros_anteriores':plan.model_dump()}
                except (EvidenciaInsuficiente,SeleccionAmbigua,SeriesIncompatibles) as e:
                    record.update(resultado=type(e).__name__)
                records.append(record)
            elif params and r['estado'] in ('suficiente','parcial'):previous[case['grupo']]={'parametros_anteriores':params}
    finally:catalog.cerrar();q.__exit__()
    guardar(RAIZ/'outputs/optimizacion/diagnostico_128.json',diagnosis)
    report={'modo':'Reproducción de componentes locales a partir de planes LLM antiguos, no nueva evaluación extremo a extremo.',
        'resultados_baseline_inspeccionados':len(diagnosis),'llamadas_groq':0,'planes_numericos':len(records),
        'contratos_observaciones_coinciden':sum(r.get('observaciones_coinciden',False) for r in records),
        'calculos_con_oraculo':sum(r.get('calculo_coincide') is not None for r in records),'calculos_coinciden':sum(r.get('calculo_coincide') is True for r in records),
        'causas_observables':dict(Counter(c for d in diagnosis for c in d['causas_observables'])),
        'resultados':records}
    guardar(RAIZ/'docs/optimizacion/componentes_locales.json',report)
    print(json.dumps({k:v for k,v in report.items() if k!='resultados'},ensure_ascii=False))


if __name__=='__main__':main()

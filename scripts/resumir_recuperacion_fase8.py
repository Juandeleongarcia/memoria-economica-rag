"""Métricas comparables sobre positivos conocidos; no llama a modelos ni reordena."""
import json
import statistics
from collections import defaultdict
from memoria_economica.evaluacion.referencias import RAIZ,guardar
from memoria_economica.rag.recuperacion.buscador import Recuperador
from memoria_economica.rag.recuperacion.lexico import normalizar
from evaluar_recuperacion_fase8 import OUT,leer

def main():
    annotations=leer(RAIZ/'evaluacion/anotaciones_documentales_desarrollo.json');anchors={}
    for row in annotations:
        for qid in row['preguntas']:anchors[qid]=[row['ancla']]
    anchors['D1']=['reparations'];anchors['D2']=['The initial factor was the First World War','central banks implemented countercyclical policies']
    rows=[];missing=[]
    modes=['estable','bilingue_global','bilingue_jerarquica']
    if (OUT/'recuperacion/conceptual_jerarquica').exists():modes.append('conceptual_jerarquica')
    if (OUT/'recuperacion/contexto_conceptual').exists():modes.append('contexto_conceptual')
    with Recuperador() as r:
        for case in leer(OUT/'muestra.json'):
            for mode in modes:
                path=OUT/'recuperacion'/mode/(case['id']+'.json')
                if not path.exists():missing.append(str(path.relative_to(RAIZ)));continue
                x=leer(path);ids=x['ranking'][:20];gold=set(case['fragmentos_positivos']);f=r._filas(list(dict.fromkeys(ids+list(gold))))
                relevant=anchors.get(case['id'].rsplit('_',1)[0],[])
                present=sum(any(e['fragmento_id'] in gold and normalizar(a) in normalizar(e['texto']) for e in x['evidencias']) for a in relevant)
                contextual=sum(any(normalizar(a) in normalizar(f[fid]['texto']) for fid in gold if fid in f) for a in relevant)
                metric={'id':case['id'],'estrategia':mode,'segundos':x['segundos'],'anclas_disponibles_en_gold':contextual,
                        'anclas_en_contexto':present,'anclas_totales':len(relevant),
                        'cobertura_anclas':present/len(relevant) if relevant else None,
                        'mrr20':next((1/(i+1) for i,fid in enumerate(ids) if fid in gold),0)}
                for k in (5,10,20):
                    metric['recall_pasajes_'+str(k)]=len(gold&set(ids[:k]))/len(gold)
                    founddocs={f[fid]['documento_id'] for fid in ids[:k] if fid in f}
                    metric['recall_documentos_en_'+str(k)+'_fragmentos']=len(founddocs&set(case['documentos_positivos']))/len(case['documentos_positivos'])
                stages=x['etapas'];loss={}
                if mode!='estable':
                    for branch in stages['ramas']:loss[branch['rama']]=sorted(gold&set(branch['ids']))
                    for key in ('fusion','antes_reranking','despues_reranking'):loss[key]=sorted(gold&set(stages[key]))
                    loss['top20']=sorted(gold&set(ids));loss['contexto']=sorted(gold&{e['fragmento_id'] for e in x['evidencias']})
                metric['traza_positivos']=loss;rows.append(metric)
    summary={}
    for mode in modes:
        selected=[x for x in rows if x['estrategia']==mode]
        if not selected:continue
        keys=['recall_pasajes_'+str(k) for k in (5,10,20)]+['recall_documentos_en_'+str(k)+'_fragmentos' for k in (5,10,20)]+['mrr20','cobertura_anclas']
        summary[mode]={'n':len(selected),**{key:statistics.mean(x[key] for x in selected if x[key] is not None) for key in keys},
            'mediana_segundos':statistics.median(x['segundos'] for x in selected),'maximo_segundos':max(x['segundos'] for x in selected)}
    guardar(OUT/'resumen_recuperacion.json',{'resumen':summary,'resultados':rows,'pendientes':missing,
        'limites':'Recall macro sobre positivos conocidos no exhaustivos; MRR@20 igual en las tres estrategias; recall documental medido en top-k fragmentos. Ancla literal no certifica semántica ni completitud. Tiempos con cachés compartidas, no benchmark aislado.'})
    print(json.dumps(summary,ensure_ascii=False,indent=2));print('Pendientes:',len(missing))

if __name__=='__main__':main()

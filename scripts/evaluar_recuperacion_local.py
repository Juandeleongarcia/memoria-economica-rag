"""Comparación semántica/léxica/híbrida, qrels de desarrollo; cero Groq."""
from collections import defaultdict
import json
from memoria_economica.evaluacion.referencias import RAIZ,banco,guardar
from memoria_economica.evaluacion.metricas import relevancia
from memoria_economica.rag.recuperacion.buscador import Recuperador,Filtros
from memoria_economica.rag.motor.permisos import PoliticaPermisos

def main():
    cases={c['id']:c for c in banco('desarrollo')}
    qrels=json.loads((RAIZ/'evaluacion/qrels_desarrollo.json').read_text(encoding='utf-8'))['preguntas']
    out=RAIZ/'outputs/evaluacion_intensiva/recuperacion';out.mkdir(parents=True,exist_ok=True)
    policy=PoliticaPermisos();excluidos=tuple(d['documento_id'] for d in policy.documentos.values() if not d['recuperacion_textual'])
    with Recuperador() as retriever:
        for qid,labels in qrels.items():
            for method in ('semantica','lexica','hibrida'):
                path=out/(qid+'_'+method+'.json')
                if path.exists():continue
                r=retriever.buscar(cases[qid]['pregunta'],method,top_k=8,filtros=Filtros(documentos_excluidos=excluidos))
                ids=[str(x['documento_id']) for x in r['resultados']]
                record={'id':qid,'metodo':method,'consulta':'original del banco, sin interpretación Groq',
                    'metricas':relevancia(ids,labels['qrels_documentos_positivos_conocidos']),
                    'ancla_en_top8':bool(set(labels['fragmentos_con_ancla'])&{str(x['fragmento_id']) for x in r['resultados']}),
                    'tiempos_ms':r['tiempos_ms'],'resultados':[{'documento_id':str(x['documento_id']),'fragmento_id':str(x['fragmento_id']),'rangos':x['rangos']} for x in r['resultados']]}
                guardar(path,record);print(qid,method,record['metricas'],flush=True)
    rows=[json.loads(p.read_text(encoding='utf-8')) for p in out.glob('*.json')];groups=defaultdict(list)
    for r in rows:groups[r['metodo']].append(r)
    guardar(RAIZ/'docs/evaluacion/recuperacion_local.json',{'preguntas_con_positivos_conocidos':len(qrels),'llamadas_groq':0,
        'alcance':'Solo desarrollo; relevancia asistida desde originales y no exhaustiva. Métricas a nivel de documento; ancla de un aspecto no equivale a completitud.',
        'metodos':{method:{'n':len(rs),'recall_at_8_conocidos':sum(x['metricas']['recall_positivos_conocidos'] for x in rs)/len(rs),
            'mrr_at_8_conocidos':sum(x['metricas']['reciprocal_rank'] for x in rs)/len(rs),'ancla_hit_at_8':sum(x['ancla_en_top8'] for x in rs)/len(rs)} for method,rs in groups.items()}})

if __name__=='__main__':main()

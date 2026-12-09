"""Ablaciones reales, mismo corpus y qrels de desarrollo; no utiliza Groq."""
import json
import argparse
from collections import defaultdict
from memoria_economica.evaluacion.referencias import RAIZ,banco,guardar,sha
from memoria_economica.evaluacion.metricas import relevancia,distribucion
from memoria_economica.rag.recuperacion.buscador import Recuperador,Filtros
from memoria_economica.rag.recuperacion.avanzada import RecuperacionAvanzada
from memoria_economica.rag.motor.permisos import PoliticaPermisos


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--fase',choices=('inicial','metadatos'),default='inicial');args=parser.parse_args()
    cases={c['id']:c for c in banco('desarrollo')};path=RAIZ/'evaluacion/qrels_desarrollo.json'
    labels=json.loads(path.read_text(encoding='utf-8'))['preguntas'];out=RAIZ/('outputs/optimizacion/recuperacion_v2' if args.fase=='inicial' else 'outputs/optimizacion/recuperacion_v3_metadatos');out.mkdir(parents=True,exist_ok=True)
    p=PoliticaPermisos();excluded=tuple(d['documento_id'] for d in p.documentos.values() if not d['recuperacion_textual'])
    strategies={'amplia_bilingue':{'activo':True,'candidatos':160,'reranker':False,'metadatos':False,'vecinos':False},
        'multietapa':{'activo':True,'candidatos':160,'reranker':False,'metadatos':True,'vecinos':True},
        'reranking_local':{'activo':True,'candidatos':160,'reranker':True,'max_rerank':64,'metadatos':True,'vecinos':True}}
    if args.fase=='metadatos':
        common={'activo':True,'candidatos':160,'metadatos':True,'vecinos':True,'max_rerank':64}
        strategies={'metadatos_sin_reranker':common|{'reranker':False},
            'rerank_pregunta':common|{'reranker':True},
            'rerank_expandida':common|{'reranker':True,'rerank_query':'expandida'},
            'rerank_diversidad':common|{'reranker':True,'rerank_query':'expandida','max_por_documento':1}}
    with Recuperador() as retriever:
        variants={k:RecuperacionAvanzada(retriever,c) for k,c in strategies.items()}
        for qid,gold in labels.items():
            for name,variant in variants.items():
                target=out/(qid+'_'+name+'.json')
                if target.exists():continue
                r=variant.buscar(cases[qid]['pregunta'],top_k=8,filtros=Filtros(documentos_excluidos=excluded));fs=r['resultados']
                record={'id':qid,'variante':name,'qrels_sha256':sha(path),'metricas':relevancia([str(f['documento_id']) for f in fs],gold['qrels_documentos_positivos_conocidos']),
                    'ancla_en_top8':bool(set(gold['fragmentos_con_ancla'])&{str(f['fragmento_id']) for f in fs}),
                    'tiempos_ms':r['tiempos_ms'],'diagnostico':r['diagnostico'],
                    'resultados':[{'documento_id':str(f['documento_id']),'fragmento_id':str(f['fragmento_id']),'score_reranker':f.get('score_reranker')} for f in fs]}
                guardar(target,record);print(qid,name,record['metricas'],record['ancla_en_top8'],r['tiempos_ms']['total_ms'],flush=True)
    groups=defaultdict(list)
    for file in out.glob('*.json'):
        r=json.loads(file.read_text(encoding='utf-8'));groups[r['variante']].append(r)
    guardar(RAIZ/('docs/optimizacion_recuperacion.json' if args.fase=='inicial' else 'docs/optimizacion_recuperacion_metadatos.json'),{'qrels_sha256':sha(path),'preguntas':len(labels),'corpus':'Mismo corpus previo a ampliación, 78.411 fragmentos','llamadas_groq':0,
        'variantes':{k:{'n':len(rs),'recall_at8_conocidos':sum(r['metricas']['recall_positivos_conocidos'] for r in rs)/len(rs),'mrr_at8':sum(r['metricas']['reciprocal_rank'] for r in rs)/len(rs),'ancla_hit_at8':sum(r['ancla_en_top8'] for r in rs)/len(rs),'latencia_ms':distribucion(r['tiempos_ms']['total_ms'] for r in rs)} for k,rs in groups.items()},
        'limite':'Desarrollo con positivos conocidos asistidos no exhaustivos; no certifica fidelidad generativa ni generalización. Primera consulta incluye carga local.'})


if __name__=='__main__':main()

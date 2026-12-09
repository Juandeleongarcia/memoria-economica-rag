"""Ablación reducida de desarrollo, sin LLM ni cambios del índice principal."""
import json
from collections import defaultdict
from memoria_economica.evaluacion.referencias import RAIZ,banco,guardar,sha
from memoria_economica.evaluacion.metricas import relevancia,distribucion
from memoria_economica.rag.recuperacion.buscador import Recuperador,Filtros
from memoria_economica.rag.recuperacion.avanzada import RecuperacionAvanzada
from memoria_economica.rag.recuperacion.reranking import Reranker
from memoria_economica.rag.motor.permisos import PoliticaPermisos


def main():
    out=RAIZ/'outputs/fase3/recuperacion';out.mkdir(parents=True,exist_ok=True)
    labels=json.loads((RAIZ/'evaluacion/qrels_desarrollo.json').read_text(encoding='utf-8'))['preguntas']
    ids=list(labels)[::3]  # Muestra sistemática fijada antes de observar resultados.
    cases={c['id']:c for c in banco('desarrollo')}
    config=json.loads((RAIZ/'config/recuperacion_avanzada.json').read_text(encoding='utf-8'))
    manifest={'ids':ids,'qrels_sha256':sha(RAIZ/'evaluacion/qrels_desarrollo.json'),'indice_sha256':sha(RAIZ/'indexes/e5/activo.json'),'config':config,'protocolo':'Mismos casos y corpus; positivos conocidos asistidos, no exhaustivos. Sin partición final.'}
    frozen=out/'manifest.json'
    if frozen.exists() and json.loads(frozen.read_text(encoding='utf-8'))!=manifest:raise ValueError('Experimento cambiado; usar otra revisión')
    guardar(frozen,manifest)
    p=PoliticaPermisos();filtros=Filtros(documentos_excluidos=tuple(d['documento_id'] for d in p.documentos.values() if not d['recuperacion_textual']))
    with Recuperador() as r:
        r.preparar();ranker=Reranker()
        variants={str(n):RecuperacionAvanzada(r,config|{'max_rerank':n,'reranker':bool(n)}) for n in (64,32,16,0)}
        for v in variants.values():v.reranker=ranker
        for qid in ids:
            for name,v in variants.items():
                target=out/(qid+'_'+name+'.json')
                if target.exists():continue
                response=v.buscar(cases[qid]['pregunta'],top_k=8,filtros=filtros);rows=response['resultados'];gold=labels[qid]
                record={'id':qid,'variante':name,'metricas':relevancia([str(x['documento_id']) for x in rows],gold['qrels_documentos_positivos_conocidos']),
                    'ancla':bool(set(gold['fragmentos_con_ancla'])&{str(x['fragmento_id']) for x in rows}),'tiempos':response['tiempos_ms'],'diagnostico':response['diagnostico']}
                guardar(target,record);print(qid,name,record['metricas'],record['ancla'],record['tiempos'],flush=True)
    groups=defaultdict(list)
    for path in out.glob('Q*.json'):
        row=json.loads(path.read_text(encoding='utf-8'));groups[row['variante']].append(row)
    guardar(RAIZ/'docs/fase3/recuperacion.json',{'manifest':manifest,'variantes':{k:{'n':len(v),'recall':sum(r['metricas']['recall_positivos_conocidos'] for r in v)/len(v),'mrr':sum(r['metricas']['reciprocal_rank'] for r in v)/len(v),'anclas':sum(r['ancla'] for r in v),'latencia_ms':distribucion(r['tiempos']['total_ms'] for r in v),'pares_nuevos':sum(r['diagnostico']['reranking'].get('pares_nuevos',0) for r in v)} for k,v in groups.items()},'llamadas_llm':0,'limite':'Latencias con caché previa; no representan inferencias de reranking desconocidas. N pequeño, sin inferir generalización.'})


if __name__=='__main__':main()

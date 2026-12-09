"""Ablación local de desarrollo: pregunta original + glosario bilingüe fijo.

No modifica el RAG. No usa títulos/IDs/anclas de referencia para formar consultas.
No es evaluación final ni prueba de generalización: las hipótesis son posteriores.
"""
import json
from memoria_economica.evaluacion.referencias import RAIZ, banco, guardar
from memoria_economica.evaluacion.metricas import relevancia
from memoria_economica.rag.recuperacion.buscador import Recuperador, Filtros
from memoria_economica.rag.motor.permisos import PoliticaPermisos

GLOSARIO={
 'primera_guerra':'World War I government war finance',
 'entreguerras':'interwar Japan economy banking',
 'gran_depresion':'Great Depression monetary gold standard banking panic deflation international transmission',
 'segunda_guerra':'World War II war financing government debt monetary policy',
 'reconstruccion':'postwar Europe reconstruction trade payments reserves',
 'petroleo':'oil price shock inflation importing economies',
 'globalizacion':'global value chains trade development distribution dependence',
 'asia_1997':'Asian financial crisis currency banking capital flows vulnerabilities',
 'euro':'euro introduction banknotes coins cash currency ECB',
 'crisis_2008':'ECB financial crisis liquidity banking',
}


def main():
    cases={c['id']:c for c in banco('desarrollo')}
    labels=json.loads((RAIZ/'evaluacion/qrels_desarrollo.json').read_text(encoding='utf-8'))['preguntas']
    root=RAIZ/'outputs/evaluacion_intensiva'
    out=root/'expansion_local';out.mkdir(exist_ok=True)
    policy=PoliticaPermisos();excluded=tuple(d['documento_id'] for d in policy.documentos.values() if not d['recuperacion_textual'])
    with Recuperador() as retriever:
        for qid,gold in labels.items():
            case=cases[qid]
            if case['grupo'] not in GLOSARIO:continue
            path=out/(qid+'.json')
            if path.exists():continue
            query=case['pregunta']+' — '+GLOSARIO[case['grupo']]
            result=retriever.buscar(query,'hibrida',top_k=8,filtros=Filtros(documentos_excluidos=excluded))
            rows=result['resultados']
            record={'id':qid,'grupo':case['grupo'],'consulta':query,'metodo':'hibrida',
                'metricas':relevancia([str(r['documento_id']) for r in rows],gold['qrels_documentos_positivos_conocidos']),
                'ancla_en_top8':bool(set(gold['fragmentos_con_ancla'])&{str(r['fragmento_id']) for r in rows}),
                'tiempos_ms':result['tiempos_ms'],'resultados':[{'documento_id':str(r['documento_id']),'fragmento_id':str(r['fragmento_id'])} for r in rows]}
            guardar(path,record);print(qid,record['metricas'],flush=True)
    pairs=[]
    for path in out.glob('*.json'):
        r=json.loads(path.read_text(encoding='utf-8'))
        base=json.loads((root/'recuperacion'/(r['id']+'_hibrida.json')).read_text(encoding='utf-8'))
        pairs.append((base,r))
    def aggregate(index):
        rs=[p[index] for p in pairs]
        return {'recall_conocidos_at8':sum(r['metricas']['recall_positivos_conocidos'] for r in rs)/len(rs),
            'mrr_at8':sum(r['metricas']['reciprocal_rank'] for r in rs)/len(rs),
            'ancla_hit_at8':sum(r['ancla_en_top8'] for r in rs)/len(rs)}
    guardar(RAIZ/'docs/evaluacion/expansion_local.json',{'n_parejas':len(pairs),'llamadas_groq':0,
        'original_hibrida':aggregate(0),'expandida_hibrida':aggregate(1),
        'mejora_documento':sum(b['metricas']['recall_positivos_conocidos']>a['metricas']['recall_positivos_conocidos'] for a,b in pairs),
        'empeora_documento':sum(b['metricas']['recall_positivos_conocidos']<a['metricas']['recall_positivos_conocidos'] for a,b in pairs),
        'limite':'Experimento posterior al diagnóstico, solo desarrollo. Glosario manual conceptual, sin títulos/IDs/anclas de gold en consulta. No modifica producción ni valida respuestas ni generalización.'})


if __name__=='__main__':main()

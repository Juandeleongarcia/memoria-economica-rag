"""Muestra cerrada: ventanas actuales frente a párrafos160; E5 local, índice efímero."""
import json,re,time
from collections import Counter
import numpy as np
import faiss
from memoria_economica.evaluacion.referencias import RAIZ,banco,guardar,sha
from memoria_economica.rag.recuperacion.buscador import Recuperador
from memoria_economica.rag.recuperacion.modelo import ModeloE5,memoria_proceso
from memoria_economica.rag.almacenamiento.estructura_documental import por_parrafos,normalizar_busqueda


def main():
    out=RAIZ/'outputs/fase3/fragmentacion';out.mkdir(parents=True,exist_ok=True)
    annotations=json.loads((RAIZ/'evaluacion/anotaciones_documentales_desarrollo.json').read_text(encoding='utf-8'))[::4][:6]
    golds=json.loads((RAIZ/'evaluacion/qrels_desarrollo.json').read_text(encoding='utf-8'))['preguntas'];cases={c['id']:c for c in banco('desarrollo')}
    samples=[(a,next(q for q in a['preguntas'] if q in golds)) for a in annotations if any(q in golds for q in a['preguntas'])]
    with Recuperador() as r:
        configs=json.loads((RAIZ/'config/tokenizador_e5.json').read_text(encoding='utf-8'));strategies={'actual':[],'parrafos160':[]}
        for a,qid in samples:
            g=golds[qid];did=int(g['documento_id']);doc=r.documentos[did]
            pages=list(r.db.execute('SELECT numero,texto_limpio,metodo_extraccion FROM paginas WHERE documento_id=? AND numero BETWEEN ? AND ? ORDER BY numero',(did,max(1,g['pagina']-1),g['pagina']+1)))
            ids=[p[0] for p in r.db.execute('SELECT fragmento_id FROM fragmentos_vigentes WHERE documento_id=? AND pagina_inicio<=? AND pagina_fin>=?',(did,g['pagina']+1,max(1,g['pagina']-1)))]
            for f in r._filas(ids).values():
                entry=r.db.execute("SELECT json_extract(metadatos_json,'$.entrada_e5') FROM fragmentos WHERE fragmento_id=?",(f['fragmento_id'],)).fetchone()[0]
                strategies['actual'].append({'id':str(f['fragmento_id']),'documento_id':str(did),'texto_original':f['texto'],'entrada_e5':entry,'tokens':f['tokens']})
            for page in pages:
                strategies['parrafos160'].extend(por_parrafos(page['texto_limpio'],did,page['numero'],doc['titulo']))
        strategies['parrafos_sin_titulo']=[p|{'entrada_e5':'passage: '+p['texto_busqueda']} for p in strategies['parrafos160']]
        model=ModeloE5(hilos=8);r.modelo=model;r.preparar();results={}
        queries=model.representar(['query: '+cases[qid]['pregunta'] for _,qid in samples],tipo='consulta')
        for name,rows in strategies.items():
            rows=list({p['id']:p for p in rows}.values());vectors=[];start=time.perf_counter()
            for n in range(0,len(rows),8):
                block=rows[n:n+8];cache=out/(name+'_'+str(n)+'.npz')
                fingerprint=__import__('hashlib').sha256(json.dumps([p['entrada_e5'] for p in block],ensure_ascii=False).encode()).hexdigest()
                if cache.exists():
                    with np.load(cache,allow_pickle=False) as saved:
                        if str(saved['sha'])!=fingerprint:raise ValueError('Muestra modificada; no reutilizar embeddings')
                        vectors.extend(saved['vectores'])
                elif name=='actual':
                    v=np.asarray([r.indice.reconstruct(int(p['id'])) for p in block],dtype='float32');np.savez(cache,vectores=v,sha=fingerprint);vectors.extend(v)
                else:
                    v=model.representar([p['entrada_e5'] for p in block]);np.savez(cache,vectores=v,sha=fingerprint);vectors.extend(v)
            matrix=np.asarray(vectors,dtype='float32');index=faiss.IndexFlatIP(384);index.add(matrix)
            _,positions=index.search(queries,min(8,len(rows)));scores=[]
            for (a,qid),ranking in zip(samples,positions):
                selected=[rows[int(i)] for i in ranking];did=golds[qid]['documento_id'];anchor=normalizar_busqueda(a['ancla']).casefold()
                ranks=[i for i,p in enumerate(selected,1) if p['documento_id']==did]
                scores.append({'id':qid,'documento_hit':bool(ranks),'mrr':1/min(ranks) if ranks else 0,'ancla_hit':any(anchor in normalizar_busqueda(p['texto_original']).casefold() for p in selected),
                    'tokens_top3':sum(p['tokens'] for p in selected[:3])})
            guardar(out/(name+'.json'),rows)
            results[name]={'fragmentos':len(rows),'segundos_inferencia_y_cache':round(time.perf_counter()-start,3),'recuento_tokens':{'min':min(p['tokens'] for p in rows),'max':max(p['tokens'] for p in rows),'media':sum(p['tokens'] for p in rows)/len(rows)},
                'casos':scores,'recall_documento':sum(s['documento_hit'] for s in scores)/len(scores),'mrr':sum(s['mrr'] for s in scores)/len(scores),'anclas':sum(s['ancla_hit'] for s in scores),'tokens_top3_media':sum(s['tokens_top3'] for s in scores)/len(scores)}
            print(name,len(rows),results[name]['recall_documento'],results[name]['anclas'],flush=True)
        guardar(RAIZ/'docs/fase3/fragmentacion.json',{'muestra':[qid for _,qid in samples],'estrategias':results,'modelo':'multilingual-e5-small','otros_modelos_descargados':0,'memoria':memoria_proceso(),'limite':'Muestra enriquecida con páginas de positivos y distractores de las demás obras; no extrapolar al corpus completo. Ancla lexical de un aspecto no garantiza fidelidad o completitud. Índice efímero, ningún vector principal sustituido.'})
        counts=Counter();total=0
        for f in r.db.execute('SELECT texto,tokens FROM fragmentos_vigentes'):
            total+=1;counts['inicio_minuscula']+=bool(re.match(r'^[a-záéíóúñ]',f['texto']));counts['fin_sin_puntuacion']+=not bool(re.search(r'[.!?]\s*$',f['texto']));counts['tokens_mayores448']+=f['tokens']>448;counts['guion_fin_linea']+=bool(re.search(r'\w-\n\w',f['texto']))
        duplicates=r.db.execute('SELECT count(*) FROM (SELECT sha256_texto FROM fragmentos_vigentes GROUP BY sha256_texto HAVING count(*)>1)').fetchone()[0]
        guardar(RAIZ/'docs/fase3/auditoria_preprocesamiento.json',{'extractor_real':'pypdf7.1.1; no PyMuPDF en el pipeline','fragmentos':total,'señales_no_errores_confirmados':dict(counts),'grupos_texto_duplicado':duplicates,'documentos_ocr':r.db.execute('SELECT count(*) FROM documentos WHERE activo=1 AND ocr_necesario=1').fetchone()[0],'paginas_por_estado':[dict(p) for p in r.db.execute('SELECT estado,count(*) as n FROM paginas GROUP BY estado')],'limite':'Señales automáticas para revisión; minúscula, falta de punto o duplicado pueden ser legítimos por solapamiento, títulos o tablas. No se eliminan por estas heurísticas.'})


if __name__=='__main__':main()

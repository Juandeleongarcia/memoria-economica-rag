"""Piloto reanudable E5/Qwen3 Embedding. No importa ni llama al generador.

Los diagnósticos y las etiquetas son evaluación, nunca entradas documentales.
"""
import argparse
import hashlib
import json
import sqlite3
from collections import Counter
from pathlib import Path
from statistics import mean,median
from time import perf_counter
import faiss
import httpx
import numpy as np
import ctypes
from memoria_economica.rag.recuperacion.modelo import memoria_proceso
from memoria_economica.rag.ingesta.adquisicion import RAIZ
from memoria_economica.rag.recuperacion.buscador import Recuperador
from memoria_economica.rag.recuperacion.explicativa import CorpusExplicativo
from memoria_economica.rag.recuperacion.modelo_ollama import ModeloQwenEmbedding

OUT=RAIZ/'outputs/fase18/embeddings_06b';IDX=RAIZ/'indexes/qwen3_embedding06b/experimental_fase18'
CASES=[
 ('D1','¿En qué consistieron las reformas económicas iniciadas en China en 1978?','What were the economic reforms initiated in China in 1978?','China AND reform*'),
 ('D2','¿Por qué Japón tiene una deuda pública tan elevada?','Why is Japan public debt so high?','Japan AND debt'),
 ('D3','¿Cuál fue el impacto económico de la crisis de los misiles entre Estados Unidos y Cuba?','What was the economic impact of the Cuban missile crisis?','Cuba* AND missile*'),
 ('D4','¿Qué diferencias existen entre las crisis de 1929 y 2008?','What are the differences between the crises of 1929 and 2008?','1929 OR 2008'),
 ('D5','¿Qué factores contribuyeron a la Gran Depresión y qué políticas se adoptaron para combatirla?','What factors contributed to the Great Depression and what policies were adopted to combat it?','"Great Depression" AND (polic* OR New OR caused)'),
 ('D6','¿Cómo cambió el sistema monetario internacional tras Bretton Woods?','How did the international monetary system change after Bretton Woods?','"Bretton Woods"')]

def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(p)
def memory(client):
    class Estado(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(k,ctypes.c_ulonglong) for k in ['total','available','page_total','page_available','virtual_total','virtual_available','extended']]
    status=Estado();status.length=ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):raise OSError('No se pudo medir memoria')
    return {'sistema_disponible':status.available,'sistema_usado':status.total-status.available,
            'python_rss':memoria_proceso()['rss_bytes'],'ollama':client.get('/api/ps').json()}

def preparar():
    if (OUT/'muestra.json').exists():print('Muestra existente: no se repite preparación.');return
    start=perf_counter();r=Recuperador();r.preparar();c=CorpusExplicativo(r)
    try:
        allowed={d['documento_id'] for d in c.policy.documentos.values() if d['recuperacion_textual'] and d.get('llm_local_extractos',d['groq_extractos']) and not d.get('saldo_previo_no_certificado')}
        primary={i for i,d in r._mapa_fragmentos.items() if d in allowed};extra={i for i,u in c.rows.items() if u['documento_id'] in allowed}
        cases=[];chosen=[];dids=sorted(allowed&set(r.documentos));marks=','.join('?'*len(dids))
        for key,es,en,expr in CASES:
            branches=[];rankings={};qt={}
            for lang,text in [('es',es),('en',en)]:
                t=perf_counter();vec=r.modelo.consulta(text);qt[lang]=perf_counter()-t;pairs=[]
                for index,eligible in [(r.indice,primary),(c.index,extra)]:
                    scores,ids=index.search(vec,index.ntotal)
                    pairs.extend((float(score),int(i)) for score,i in zip(scores[0],ids[0]) if int(i) in eligible)
                rankings[lang]=[i for score,i in sorted(pairs,reverse=True)]
            lexical=[x[0] for x in r.db.execute('SELECT f.fragmento_id FROM fragmentos_fts JOIN fragmentos_vigentes f ON f.fragmento_id=fragmentos_fts.rowid WHERE fragmentos_fts MATCH ? AND f.documento_id IN ('+marks+') ORDER BY bm25(fragmentos_fts) LIMIT 8',(expr,*dids))]
            lexical+=[x[0] for x in c.db.execute('SELECT rowid FROM lexical WHERE lexical MATCH ? ORDER BY bm25(lexical) LIMIT 8',(expr,)) if x[0] in extra]
            seed=list(dict.fromkeys(rankings['es'][:4]+lexical[:4]+[i for i in lexical if i in extra][:2]))
            chosen+=seed
            cases.append({'id':key,'pregunta':es,'ingles':en,'e5_global_top20':rankings['es'][:20],
                          '_rankings':rankings,'lexical':lexical,'semillas':seed,'tiempos_e5_consulta':qt})
        chosen=list(dict.fromkeys(chosen))
        # Distractores sistemáticos, sin inspeccionar resultados de Qwen.
        pool=sorted(primary|extra,key=lambda i:sha(str(i)))
        for i in pool:
            if len(chosen)>=64:break
            if i not in chosen:chosen.append(i)
        rows=r._filas(chosen);values=[];vectors=[]
        for i in chosen:
            row=rows[i]
            if i in extra:entry=c.rows[i]['representacion'];vec=c.index.reconstruct(i)
            else:
                entry=r.db.execute("SELECT json_extract(metadatos_json,'$.entrada_e5') FROM fragmentos_vigentes WHERE fragmento_id=?",(i,)).fetchone()[0]
                vec=r.indice.reconstruct(i)
            if not entry.startswith('passage: '):raise ValueError('Entrada E5 incompatible')
            values.append({'id':i,'documento_id':row['documento_id'],'texto':row['texto'],'entrada_e5':entry,
                           'entrada_qwen':entry[len('passage: '):],'referencia':row['referencia'],'seccion':row.get('seccion'),
                           'tokens_e5':len(r.modelo.tokenizador.encode(entry,verbose=False))})
            vectors.append(vec)
        for case in cases:
            rankings=case.pop('_rankings');case['rangos_globales_e5']={lang:{str(i):ids.index(i)+1 for i in chosen} for lang,ids in rankings.items()}
        np.save(OUT/'e5.npy',np.array(vectors,dtype='float32'))
        save(OUT/'muestra.json',{'criterio':'Mismos pasajes para ambos modelos; semillas E5/FTS + distractores por hash. Selección favorece E5; piloto diagnóstico no aleatorio ni ciego.',
            'casos':cases,'pasajes':values,'preparacion_segundos':perf_counter()-start,'documentos':len({x['documento_id'] for x in values})})
        # Consultas E5 se conservan; no repetir al medir Qwen.
        np.savez(OUT/'consultas_e5.npz',**{case['id']:r.modelo.consulta(case['pregunta']) for case in cases})
        preview=[]
        for case in cases:
            preview.append({'id':case['id'],'pregunta':case['pregunta'],'candidatos':[{'id':i,'titulo':rows[i]['referencia']['titulo'],'texto':rows[i]['texto']} for i in case['semillas'][:6]]})
        save(OUT/'revision_previa.json',preview)
        print('Muestra',len(values),'pasajes,',len({x['documento_id'] for x in values}),'documentos. Vectores E5 reutilizados.',flush=True)
    finally:c.cerrar();r.close()

def vectorizar(corpus=False,max_lotes=None):
    path=OUT/'corpus_autorizado.jsonl' if corpus else OUT/'muestra.json'
    rows=[json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()] if corpus else load(path)['pasajes']
    rights=[RAIZ/'config/permisos_contexto.json',RAIZ/'data/processed/historico_fase9/permisos.json']
    fingerprints=[hashlib.sha256(p.read_bytes()).hexdigest() for p in rights]
    if corpus:
        from memoria_economica.rag.recuperacion.explicativa import PoliticaExplicativa
        p=PoliticaExplicativa();allowed={d['documento_id'] for d in p.documentos.values() if d['recuperacion_textual'] and d.get('llm_local_extractos',d['groq_extractos']) and not d.get('saldo_previo_no_certificado')}
        if any(r['documento_id'] not in allowed for r in rows):raise ValueError('Los permisos ya no autorizan toda la cola; revisar antes de continuar.')
        if hashlib.sha256(path.read_bytes()).hexdigest()!=load(OUT/'plan_corpus.json')['sha256_trabajos']:raise ValueError('Cola modificada')
    IDX.mkdir(parents=True,exist_ok=True);model=ModeloQwenEmbedding(config=load(RAIZ/'config/modelo_qwen_embedding_06b.json'));model.comprobar();conf=model.config
    cache=sqlite3.connect(IDX/'cache.sqlite3');cache.execute('CREATE TABLE IF NOT EXISTS embeddings(clave TEXT PRIMARY KEY,vector BLOB NOT NULL,sha TEXT NOT NULL,metricas TEXT NOT NULL)')
    missing=[];missing_keys=set();vectors=set();metrics=[]
    for row in rows:
        key=sha(conf['digest']+'\0'+conf['protocolo']+'\0'+row['entrada_qwen']);row['_key']=key
        old=cache.execute('SELECT vector,sha FROM embeddings WHERE clave=?',(key,)).fetchone()
        if old:
            if hashlib.sha256(old[0]).hexdigest()!=old[1]:raise ValueError('Caché alterada; no se borra ni reutiliza silenciosamente.')
            v=np.frombuffer(old[0],dtype='float32')
            if v.shape!=(conf['dimension'],) or not np.isfinite(v).all() or not np.isclose(np.linalg.norm(v),1,atol=2e-5):raise ValueError('Vector cacheado incompatible')
            vectors.add(key)
        elif key not in missing_keys:missing.append(row);missing_keys.add(key)
    logpath=OUT/('lotes_corpus.json' if corpus else 'lotes_muestra.json');metrics=load(logpath) if logpath.exists() else []
    with httpx.Client(base_url='http://127.0.0.1:11434',trust_env=False,timeout=10) as client:
        for batch_no,start in enumerate(range(0,len(missing),4)):
            if max_lotes is not None and batch_no>=max_lotes:break
            if [hashlib.sha256(p.read_bytes()).hexdigest() for p in rights]!=fingerprints:raise ValueError('Permisos modificados durante el trabajo; checkpoint conservado.')
            batch=missing[start:start+4];before=memory(client);values=model.representar([r['entrada_qwen'] for r in batch]);after=memory(client)
            m=model.ultima_metrica|{'antes':before,'despues':after}
            for row,vec in zip(batch,values):
                data=vec.tobytes();cache.execute('INSERT INTO embeddings VALUES(?,?,?,?)',(row['_key'],data,hashlib.sha256(data).hexdigest(),json.dumps(m)))
                vectors.add(row['_key'])
            cache.commit();metrics.append(m);save(logpath,metrics)
            print('Guardados',len(vectors),'/',len({r['_key'] for r in rows}),'último lote s',round(m['segundos'],2),flush=True)
    model.comprobar();model.cerrar()
    if any(r['_key'] not in vectors for r in rows):cache.close();print('Checkpoint incompleto, reanudable.');return
    index=faiss.IndexIDMap2(faiss.IndexFlatIP(conf['dimension']))
    for start in range(0,len(rows),256):
        batch=rows[start:start+256]
        values=np.array([np.frombuffer(cache.execute('SELECT vector FROM embeddings WHERE clave=?',(r['_key'],)).fetchone()[0],dtype='float32') for r in batch])
        index.add_with_ids(values,np.array([r['id'] for r in batch],dtype='int64'))
    cache.close()
    target=IDX/('corpus.faiss' if corpus else 'muestra.faiss');tmp=target.with_suffix('.tmp');faiss.serialize_index(index).tofile(tmp);tmp.replace(target)
    save(target.with_suffix('.json'),{'modelo':conf,'vectores':len(rows),'dimension':conf['dimension'],'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'activo_produccion':False})

def medir():
    sample=load(OUT/'muestra.json');annotations=load(OUT/'soportes_conocidos.json');index=faiss.deserialize_index(np.frombuffer((IDX/'muestra.faiss').read_bytes(),dtype='uint8'))
    if hashlib.sha256((OUT/'soportes_conocidos.json').read_bytes()).hexdigest()!=load(OUT/'etiquetado.json')['soportes_sha256']:raise ValueError('Etiquetas modificadas tras congelación')
    base=faiss.IndexIDMap2(faiss.IndexFlatIP(384));base.add_with_ids(np.load(OUT/'e5.npy'),np.array([r['id'] for r in sample['pasajes']],dtype='int64'))
    result=[];qmodel=ModeloQwenEmbedding(config=load(RAIZ/'config/modelo_qwen_embedding_06b.json'));qmodel.comprobar();oldq=np.load(OUT/'consultas_e5.npz')
    for case in sample['casos']:
        key=case['id'];path=OUT/'consultas_qwen'/(key+'.json')
        if path.exists():cached=load(path);q=np.array(cached['vector'],dtype='float32');metric=cached['metricas']
        else:q=qmodel.consulta(case['pregunta']);metric=qmodel.ultima_metrica;save(path,{'vector':q.tolist(),'metricas':metric})
        row={'id':key,'pregunta':case['pregunta'],'soportes':annotations[key], 'qwen_consulta':metric,'e5_consulta':case['tiempos_e5_consulta']['es']}
        gold=set(annotations[key]['ids'])
        for name,idx,v in [('e5',base,oldq[key]),('qwen',index,q)]:
            _,ids=idx.search(v,idx.ntotal);ranking=[int(i) for i in ids[0]]
            ranks=[ranking.index(i)+1 for i in gold if i in ranking]
            row[name]={'top10':ranking[:10],'rangos_soportes':ranks,'rr':1/min(ranks) if ranks else 0,
                       'recall5':sum(p<=5 for p in ranks)/len(gold) if gold else None,'recall10':sum(p<=10 for p in ranks)/len(gold) if gold else None}
        result.append(row)
    qmodel.cerrar();valid=[r for r in result if r['soportes']['ids']]
    summary={name:{'recall5_soportes_conocidos':mean(r[name]['recall5'] for r in valid),'recall10_soportes_conocidos':mean(r[name]['recall10'] for r in valid),'mrr':mean(r[name]['rr'] for r in valid)} for name in ['e5','qwen']}
    summary.update(casos_con_soporte=len(valid),casos_sin_soporte_demostrado=len(result)-len(valid),qwen_consulta_mediana_s=median(r['qwen_consulta']['segundos'] for r in result),e5_consulta_mediana_s=median(r['e5_consulta'] for r in result))
    batches=load(OUT/'lotes_muestra.json');seconds=sum(b['segundos'] for b in batches);n=sum(b['textos'] for b in batches)
    summary.update(qwen_documentos_segundos=seconds,qwen_pasajes_por_segundo=n/seconds,proyeccion_57925_horas=57925*seconds/n/3600,
                   ram_disponible_min=min(b['despues']['sistema_disponible'] for b in batches))
    warm=[b for b in batches if b['carga_segundos']<1]
    steady=batches[-8:]
    summary.update(proyeccion_caliente_57925_horas=57925*(sum(b['segundos'] for b in warm)/sum(b['textos'] for b in warm)/3600 if warm else 0),
                   proyeccion_ultimos8_lotes_57925_horas=57925*sum(b['segundos'] for b in steady)/sum(b['textos'] for b in steady)/3600,
                   nota_proyeccion='Extrapolación lineal exploratoria de textos desiguales; no tiempo medido de una carga completa. Incluye efectos de concurrencia y paginación del equipo.')
    save(OUT/'resultados.json',{'resumen':summary,'casos':result,'limite':'Soportes mínimos anotados antes de mirar Qwen; no precisión ni exactitud generativa, ni significación estadística.'})
    print(json.dumps(summary,ensure_ascii=False,indent=2))

def preparar_corpus():
    """Preparar trabajos autorizados; no genera vectores ni cambia el índice activo."""
    from memoria_economica.rag.recuperacion.explicativa import PoliticaExplicativa
    policy=PoliticaExplicativa();allowed={d['documento_id'] for d in policy.documentos.values() if d['recuperacion_textual'] and d.get('llm_local_extractos',d['groq_extractos']) and not d.get('saldo_previo_no_certificado')}
    target=OUT/'corpus_autorizado.jsonl'
    if target.exists():print('Trabajos ya preparados; se conserva el fichero.');return
    db=sqlite3.connect((RAIZ/'data/processed/memoria_economica.sqlite3').as_uri()+'?mode=ro',uri=True)
    ids=sorted(allowed);marks=','.join('?'*len(ids));count=0;docs=set();seen=set();tmp=target.with_suffix('.tmp')
    with tmp.open('w',encoding='utf-8') as out:
        for i,did,entry in db.execute("SELECT fragmento_id,documento_id,json_extract(metadatos_json,'$.entrada_e5') FROM fragmentos_vigentes WHERE documento_id IN ("+marks+") ORDER BY fragmento_id",ids):
            if not entry.startswith('passage: '):raise ValueError('Entrada incompatible')
            out.write(json.dumps({'id':i,'documento_id':did,'entrada_qwen':entry[len('passage: '):]},ensure_ascii=False)+'\n');count+=1;docs.add(did);seen.add(i)
        extra=sqlite3.connect((RAIZ/'data/processed/historico_fase9/unidades.sqlite3').as_uri()+'?mode=ro',uri=True)
        for (raw,) in extra.execute('SELECT obj FROM unidades ORDER BY id'):
            u=json.loads(raw)
            if u['documento_id'] not in allowed:continue
            if u['fragmento_id'] in seen:raise ValueError('Colisión de identificadores')
            out.write(json.dumps({'id':u['fragmento_id'],'documento_id':u['documento_id'],'entrada_qwen':u['representacion'][len('passage: '):]},ensure_ascii=False)+'\n');count+=1;docs.add(u['documento_id'])
        extra.close()
    db.close();tmp.replace(target)
    save(OUT/'plan_corpus.json',{'trabajos':count,'documentos_versiones':len(docs),'observaciones_economicas_vectorizadas':0,
        'modelo':load(RAIZ/'config/modelo_qwen_embedding_06b.json'),'sha256_trabajos':hashlib.sha256(target.read_bytes()).hexdigest(),
        'estado':'solo preparado, no vectorizado ni activo','comando':'python -B scripts/comparar_embeddings_06b.py vectorizar --corpus --max-lotes 10',
        'precaucion':'Revisar permisos y vigencia de las fuentes antes de reanudar días después. No activar un índice incompleto.'})
    print('Preparados',count,'fragmentos/unidades de',len(docs),'versiones; cero observaciones económicas y cero embeddings nuevos.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('fase',choices=['preparar','vectorizar','medir','preparar-corpus']);p.add_argument('--corpus',action='store_true');p.add_argument('--max-lotes',type=int);a=p.parse_args();OUT.mkdir(parents=True,exist_ok=True)
    if a.fase=='preparar':preparar()
    elif a.fase=='vectorizar':vectorizar(a.corpus,a.max_lotes)
    elif a.fase=='preparar-corpus':preparar_corpus()
    else:medir()

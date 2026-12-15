"""Calibración entre índices usando rangos; reutiliza las trazas A–E existentes."""
from types import SimpleNamespace
from time import perf_counter
import json
import sqlite3
import faiss
import numpy as np
from diagnosticar_fase13 import OUT, DOC, fusion, contexto, normalizar, permiso, conocido
from memoria_economica.rag.recuperacion.modelo import ModeloE5
from memoria_economica.rag.recuperacion.explicativa import RAIZ, DIR, IDX, PoliticaExplicativa, guardar, leer
from memoria_economica.rag.recuperacion.reranking import Reranker
from memoria_economica.rag.motor.pasajes import seleccionar


def main():
    model = ModeloE5(hilos=8); reranker = Reranker(); known = conocido()
    corpus = SimpleNamespace(policy=PoliticaExplicativa())
    rows = {u['fragmento_id']: u for u in (json.loads(s) for s in (DIR/'unidades.jsonl').read_text(encoding='utf-8').splitlines())}
    index = faiss.deserialize_index(np.frombuffer((IDX/'indice.faiss').read_bytes(),dtype='uint8'))
    summary = []
    for path in sorted((OUT/'diagnostico').glob('*.json')):
        d=leer(path);case=d['caso'];q=case['pregunta'];pool={u['fragmento_id']:u for u in d['filas']};t=perf_counter()
        scores,ids=index.search(model.consulta(q),index.ntotal)
        extra=[int(i) for i in ids[0] if permiso(corpus,rows[int(i)])][:100]
        primary=[i for i in d['rankings']['A'] if i not in rows]
        pool.update({i:rows[i] for i in extra})
        F=fusion([primary,extra]);G=fusion([F,d['rankings']['B']])
        H,_=reranker.puntuar(q,[pool[i].copy() for i in G[:64]])
        rankings={'F_semantica_federada':F,'G_hibrida_federada':G,'H_reranker_federado':[u['fragmento_id'] for u in H]}
        info={};contexts={}
        for stage,ranking in rankings.items():
            full=[pool[i] for i in ranking]
            positions=[next((j+1 for j,u in enumerate(full) if normalizar(a['texto']) in normalizar(u['texto'])),None) for a in known[case['id']]]
            info[stage]={'posiciones':positions,'contextos':{}}
            for n in (2,4):
                for budget in (500,900,1200):
                    name=f'{stage}_{n}_{budget}';ev=contexto(q,full,corpus,model.tokenizador,count=n,budget=budget)
                    info[stage]['contextos'][name]=[any(normalizar(a['texto']) in normalizar(e['texto']) for e in ev) for a in known[case['id']]]
                    guardar(OUT/'contextos'/(case['id']+'_'+name+'.json'),{'caso':case,'evidencias':ev})
        guardar(OUT/'federada'/(case['id']+'.json'),{'caso':case,'rankings':rankings,'filas':list(pool.values()),'resumen':info,'segundos':perf_counter()-t})
        summary.append({'id':case['id'],'metodos':info})
        print(case['id'],{k:v['posiciones'] for k,v in info.items() if isinstance(v,dict)},flush=True)
    guardar(DOC/'calibracion_indices.json',{'metodos':'F: RRF por índice semántico; G: F+B; H: G rerankeado. Mismos vectores, todos los documentos autorizados.','casos':summary})


if __name__=='__main__':main()

"""Validación exhaustiva del índice activo, caché y correspondencias documentales."""
from __future__ import annotations
import hashlib
import json
import sqlite3
import time
import numpy as np
import faiss
from memoria_economica.rag.almacenamiento.base import conectar,BASE_PREDETERMINADA
from memoria_economica.rag.recuperacion.indice import (DIRECTORIO,leer_activo,cargar_faiss,snapshot,abrir_cache,
    vector_guardado,comprobar_vigencia,json_atomico,ruta_interna)
from memoria_economica.rag.recuperacion.modelo import configuracion_modelo,memoria_proceso
from memoria_economica.rag.ingesta.adquisicion import RAIZ,ahora


def main():
    inicio=time.perf_counter();conf,clave=configuracion_modelo();t=time.perf_counter();meta,carpeta=leer_activo();hash_ms=(time.perf_counter()-t)*1000;actual,snap=snapshot()
    fallos=[]
    if any(actual[k]!=meta[k] for k in actual):fallos.append('snapshot_desactualizado')
    db=conectar(solo_lectura=True);comprobar_vigencia(db,meta,clave)
    t=time.perf_counter();indice=cargar_faiss(carpeta/'indice.faiss');carga_ms=(time.perf_counter()-t)*1000;ids=faiss.vector_to_array(indice.id_map)
    esperado=sqlite3.connect(snap);filas=list(esperado.execute('SELECT fragmento_id,entrada_sha,sha_texto FROM fragmentos ORDER BY fragmento_id'));esperado.close()
    if indice.d!=384 or len(ids)!=len(filas) or len(set(map(int,ids)))!=len(ids):fallos.append('dimension_recuento_duplicados')
    if not np.array_equal(ids,np.array([r[0] for r in filas],dtype='int64')):fallos.append('ids_sqlite_faiss')
    mapeos={r[0]:r[1] for r in db.execute('SELECT faiss_id,sha256_texto FROM fragmentos_vectores WHERE indice_id=?',(meta['indice_id'],))}
    if mapeos!={r[0]:r[2] for r in filas}:fallos.append('mapeos_sqlite')
    fk=[]
    for tabla in ('indices_vectoriales','fragmentos_vectores'):fk.extend(tuple(r) for r in db.execute('PRAGMA foreign_key_check('+tabla+')'))
    if fk:fallos.append('claves_foraneas')
    c=abrir_cache(DIRECTORIO/clave/'embeddings.sqlite3');invalidos=[];distintos=[];norma_min=2.0;norma_max=0.0
    base=faiss.downcast_index(indice.index)
    for i in range(0,len(filas),1024):
        bloque=filas[i:i+1024];vectores=base.reconstruct_n(i,len(bloque))
        for (cid,entrada_sha,_),v in zip(bloque,vectores,strict=True):
            try:
                fila=c.execute('SELECT * FROM embeddings WHERE entrada_sha=?',(entrada_sha,)).fetchone()
                if fila is None:raise ValueError('Falta caché')
                original=vector_guardado(fila)
                if not np.array_equal(original,v):distintos.append(cid)
                norma=float(np.linalg.norm(v));norma_min=min(norma_min,norma);norma_max=max(norma_max,norma)
            except ValueError:invalidos.append(cid)
        print('vectores_contrastados',i+len(bloque),flush=True)
    if invalidos:fallos.append('vectores_invalidos')
    if distintos:fallos.append('vector_faiss_distinto_cache')
    # La recarga ya pasó por archivo persistente; contrastar búsqueda exacta con NumPy en muestra uniforme.
    faiss.omp_set_num_threads(8);muestra=np.linspace(0,len(ids)-1,min(16,len(ids)),dtype=int);vectores=base.reconstruct_n(0,len(ids))
    pruebas_busqueda=[]
    for pos in muestra:
        v=vectores[pos:pos+1];score,resultado=indice.search(v,5);scores=vectores@v[0];maximo=float(scores.max())
        top_numpy=np.sort(np.partition(scores,-min(5,len(scores)))[-min(5,len(scores)):])[::-1]
        correcto=bool(np.allclose(score[0,:len(top_numpy)],top_numpy,atol=2e-5,rtol=0))
        pruebas_busqueda.append({'fragmento_consulta':int(ids[pos]),'correcto':correcto,'similitud_maxima':float(score[0,0])})
    if not all(r['correcto'] for r in pruebas_busqueda):fallos.append('busqueda_exacta')
    consumidor=db.execute('SELECT ultimo_cambio_id,metadatos_json FROM consumidores_indices WHERE consumidor=?',('e5-'+clave,)).fetchone()
    if not consumidor or consumidor[0]!=meta['ultimo_cambio_id'] or json.loads(consumidor[1])['indice_id']!=meta['indice_id']:fallos.append('cursor_consumidor')
    runs=[dict(r) for r in c.execute('SELECT id,inicio_utc,fin_utc,estado,generados,segundos,configuracion_json,memoria_json FROM ejecuciones')]
    for r in runs:r['configuracion']=json.loads(r.pop('configuracion_json'));r['memoria']=json.loads(r.pop('memoria_json'))
    positivos=[r for r in runs if r['generados']>0];segundos_generacion=sum(r['segundos'] for r in positivos)
    reporte={'fecha_utc':ahora(),'correcto':not fallos,'fallos':fallos,'modelo':conf['modelo'],'revision':conf['revision'],
        'configuracion_sha256':clave,'indice_id':meta['indice_id'],'tipo_indice':meta['tipo_indice'],'dimension':indice.d,
        'fragmentos_activos':len(filas),'vectores':indice.ntotal,'entradas_unicas_objetivo':len({r[1] for r in filas}),
        'vectores_invalidos':invalidos,'vectores_distintos_de_cache':distintos,'fragmentos_excluidos':0,'rango_normas_l2':[norma_min,norma_max] if len(ids) else None,
        'fragmentos_sin_indexar':len(set(r[0] for r in filas)-set(map(int,ids))),'vectores_huerfanos':len(set(map(int,ids))-set(r[0] for r in filas)),
        'errores_fk_tablas_vectoriales':fk,'pruebas_busqueda_exacta':pruebas_busqueda,'ejecuciones_generacion':runs,
        'generados_persistidos_total':sum(r['generados'] for r in runs),'segundos_generacion_total':segundos_generacion,
        'velocidad_media_produccion_s':sum(r['generados'] for r in positivos)/segundos_generacion if segundos_generacion else None,
        'tiempo_generacion_alcance':'Tiempo de pared de ejecuciones con entradas nuevas: incluye preparación, carga y checkpoints; no mide CPU-time ni permite atribuir pausas o diferencias térmicas.',
        'carga_indice_ms':round(carga_ms,3),'verificacion_archivos_ms':round(hash_ms,3),
        'bytes':{'indice':meta['bytes_indice'],'cache_sqlite':(DIRECTORIO/clave/'embeddings.sqlite3').stat().st_size,
        'snapshot':snap.stat().st_size,'pesos_safetensors':next(f['bytes'] for f in conf['archivos'] if f['archivo']=='model.safetensors')},
        'segundos_validacion':round(time.perf_counter()-inicio,3),'memoria_validador':memoria_proceso(),
        'limite':'Validación técnica exhaustiva de vectores e IDs; no certifica relevancia ni suficiencia factual de cada consulta.'}
    c.close();db.close();json_atomico(RAIZ/'docs/validacion_indice.json',reporte)
    print(json.dumps({k:v for k,v in reporte.items() if k not in ('ejecuciones_generacion','pruebas_busqueda_exacta')},ensure_ascii=False,indent=2))
    raise SystemExit(0 if not fallos else 1)


if __name__=='__main__':main()

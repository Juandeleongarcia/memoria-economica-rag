"""Embeddings reanudables y generaciones FAISS inmutables con activación segura."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
import uuid
from pathlib import Path

import faiss
import numpy as np

from ..almacenamiento.base import BASE_PREDETERMINADA, bloqueo_escritura, conectar, transaccion
from ..almacenamiento.tipos import canonico, entero_estable
from ..ingesta.adquisicion import RAIZ, ahora, huella
from .modelo import ModeloE5, configuracion_modelo, sha_entrada, validar_vector, memoria_proceso

DIRECTORIO=RAIZ/'indexes/e5'


class IndiceDesactualizado(RuntimeError):
    pass


def guardar_faiss(indice,ruta):
    # La IO nativa de FAISS en Windows no admite todas las rutas Unicode.
    # Python abre la ruta y los callbacks conservan streaming sin duplicar el índice.
    with Path(ruta).open('wb') as f:
        faiss.write_index(indice,faiss.PyCallbackIOWriter(f.write));f.flush();os.fsync(f.fileno())


def cargar_faiss(ruta):
    with Path(ruta).open('rb') as f:return faiss.read_index(faiss.PyCallbackIOReader(f.read))


def json_atomico(ruta,objeto):
    ruta=Path(ruta);ruta.parent.mkdir(parents=True,exist_ok=True)
    temporal=ruta.with_name(ruta.name+'.tmp-'+uuid.uuid4().hex)
    with temporal.open('w',encoding='utf-8',newline='\n') as f:
        f.write(json.dumps(objeto,ensure_ascii=False,indent=2)+'\n');f.flush();os.fsync(f.fileno())
    temporal.replace(ruta)


def ruta_interna(raiz,relativa):
    p=(Path(raiz)/relativa).resolve()
    if not p.is_relative_to(Path(raiz).resolve()):raise ValueError('Ruta de índice externa')
    return p


def snapshot(base=BASE_PREDETERMINADA,directorio=DIRECTORIO):
    """Copia documental consistente; no mantiene una transacción de 5 GiB durante la inferencia."""
    directorio=Path(directorio);destino=directorio/'snapshots';destino.mkdir(parents=True,exist_ok=True)
    temporal=destino/(uuid.uuid4().hex+'.sqlite3.tmp')
    origen=conectar(base,solo_lectura=True);origen.execute('BEGIN')
    copia=sqlite3.connect(temporal)
    copia.execute('CREATE TABLE fragmentos(fragmento_id INTEGER PRIMARY KEY, entrada_sha TEXT NOT NULL, entrada TEXT NOT NULL, tokens INTEGER NOT NULL, sha_texto TEXT NOT NULL, configuracion TEXT NOT NULL)')
    copia.execute('CREATE INDEX por_entrada ON fragmentos(entrada_sha)')
    cursor=origen.execute('SELECT COALESCE(MAX(cambio_id),0) FROM cambios_fragmentos').fetchone()[0]
    h=hashlib.sha256(canonico({'cursor':cursor}).encode());n=0;bloque=[]
    try:
        for r in origen.execute("SELECT fragmento_id,json_extract(metadatos_json,'$.entrada_e5'),tokens,sha256_texto,configuracion_fragmentador FROM fragmentos_vigentes ORDER BY fragmento_id"):
            cid,texto,tokens,sha,conf=r
            if not texto or not texto.startswith('passage: ') or not 1<=tokens<=448:raise ValueError('Fragmento activo sin entrada E5 válida')
            entrada_sha=sha_entrada(texto)
            h.update((canonico([cid,entrada_sha,tokens,sha,conf])+'\n').encode());n+=1
            bloque.append((cid,entrada_sha,texto,tokens,sha,conf))
            if len(bloque)>=1000:copia.executemany('INSERT INTO fragmentos VALUES(?,?,?,?,?,?)',bloque);bloque=[]
        copia.executemany('INSERT INTO fragmentos VALUES(?,?,?,?,?,?)',bloque)
        meta={'snapshot_sha256':h.hexdigest(),'ultimo_cambio_id':cursor,'fragmentos':n}
        copia.execute('CREATE TABLE metadatos(json TEXT NOT NULL)');copia.execute('INSERT INTO metadatos VALUES(?)',(canonico(meta),))
        copia.commit()
    finally:origen.close();copia.close()
    final=destino/(meta['snapshot_sha256']+'.sqlite3')
    if final.exists():temporal.unlink()
    else:temporal.replace(final)
    return meta,final


def abrir_cache(ruta):
    c=sqlite3.connect(ruta,isolation_level=None);c.row_factory=sqlite3.Row
    c.execute('PRAGMA journal_mode=WAL');c.execute('PRAGMA synchronous=FULL')
    c.executescript('''CREATE TABLE IF NOT EXISTS embeddings(
        entrada_sha TEXT PRIMARY KEY,vector BLOB NOT NULL,sha_vector TEXT NOT NULL,
        tokens INTEGER NOT NULL,creado_utc TEXT NOT NULL) STRICT;
      CREATE TABLE IF NOT EXISTS ejecuciones(
        id TEXT PRIMARY KEY,inicio_utc TEXT NOT NULL,fin_utc TEXT,estado TEXT NOT NULL,
        generados INTEGER NOT NULL DEFAULT 0,segundos REAL NOT NULL DEFAULT 0,
        configuracion_json TEXT NOT NULL,memoria_json TEXT NOT NULL DEFAULT '{}') STRICT;''')
    return c


def vector_guardado(fila):
    datos=bytes(fila['vector'])
    if hashlib.sha256(datos).hexdigest()!=fila['sha_vector']:raise ValueError('SHA de vector inválido')
    return validar_vector(np.frombuffer(datos,dtype='<f4'))


def leer_activo(directorio=DIRECTORIO,verificar_archivo=True):
    directorio=Path(directorio);p=directorio/'activo.json'
    if not p.is_file():raise IndiceDesactualizado('No hay índice activo; ejecutar actualizar_indice.py')
    puntero=json.loads(p.read_text(encoding='utf-8'));carpeta=ruta_interna(directorio,puntero['generacion'])
    manifiesto=carpeta/'manifiesto.json'
    if huella(manifiesto)!=puntero['sha256_manifiesto']:raise ValueError('Manifiesto activo alterado')
    meta=json.loads(manifiesto.read_text(encoding='utf-8'))
    if verificar_archivo and huella(carpeta/'indice.faiss')!=meta['sha256_indice']:raise ValueError('Archivo FAISS alterado')
    return meta,carpeta


def comprobar_vigencia(db,meta,huella_modelo):
    cursor=db.execute('SELECT COALESCE(MAX(cambio_id),0) FROM cambios_fragmentos').fetchone()[0]
    if meta['configuracion_sha256']!=huella_modelo or cursor!=meta['ultimo_cambio_id']:
        raise IndiceDesactualizado('SQLite/modelo e índice no coinciden; actualizar antes de recuperar')
    return True


def registrar(db,meta,carpeta,conf):
    consumidor='e5-'+meta['configuracion_sha256']
    with transaccion(db):
        db.execute('''INSERT INTO indices_vectoriales VALUES(?,?,?,?,?,?,?,?,?)
            ON CONFLICT(indice_id) DO UPDATE SET ruta_local=excluded.ruta_local,configuracion_json=excluded.configuracion_json''',
            (meta['indice_id'],conf['modelo'],conf['revision'],384,1,'IP',meta['sha256_indice'],str(carpeta/'indice.faiss'),canonico(meta)))
        # La identidad de generación garantiza el mismo conjunto; OR IGNORE permite recuperación tras un fallo de publicación.
        snap=sqlite3.connect(meta['_snapshot_local'])
        try:
            db.executemany('INSERT OR IGNORE INTO fragmentos_vectores VALUES(?,?,?,?)',
                ((meta['indice_id'],r[0],r[0],r[1]) for r in snap.execute('SELECT fragmento_id,sha_texto FROM fragmentos ORDER BY fragmento_id')))
        finally:snap.close()
    return consumidor


def actualizar(base=BASE_PREDETERMINADA,directorio=DIRECTORIO,lote=16,hilos=4,
               reconstruir=False,modelo_factory=ModeloE5,limite_lotes=None,fallo_en=None):
    """Nunca regenera entradas válidas. reconstruir rehace FAISS reutilizando la caché."""
    if not 1<=lote<=128:raise ValueError('Lote fuera de rango')
    directorio=Path(directorio).resolve();directorio.mkdir(parents=True,exist_ok=True)
    conf,clave=configuracion_modelo();carpeta_cache=directorio/clave;carpeta_cache.mkdir(exist_ok=True)
    inicio=time.perf_counter();generados=0;invalidos=0;modelo=None;run=uuid.uuid4().hex
    with bloqueo_escritura(directorio/'actualizacion'):
        meta,snap=snapshot(base,directorio)
        activa=None
        if not reconstruir:
            try:activa,carpeta_activa=leer_activo(directorio)
            except IndiceDesactualizado:pass
        if activa and not reconstruir and activa['snapshot_sha256']==meta['snapshot_sha256'] and activa['configuracion_sha256']==clave:
            # Si el proceso murió tras activar archivos pero antes del cursor, reparar solo el cursor.
            with bloqueo_escritura(base):
                db=conectar(base)
                try:
                    comprobar_vigencia(db,activa,clave)
                    esperado=(meta['ultimo_cambio_id'],conf['revision'],canonico({'indice_id':activa['indice_id'],'snapshot_sha256':meta['snapshot_sha256']}))
                    previo=db.execute('SELECT ultimo_cambio_id,revision_modelo,metadatos_json FROM consumidores_indices WHERE consumidor=?',('e5-'+clave,)).fetchone()
                    if previo is None or tuple(previo)!=esperado:
                        with transaccion(db):
                            db.execute('''INSERT INTO consumidores_indices VALUES(?,?,?,?) ON CONFLICT(consumidor) DO UPDATE SET
                                ultimo_cambio_id=excluded.ultimo_cambio_id,revision_modelo=excluded.revision_modelo,metadatos_json=excluded.metadatos_json''',
                                ('e5-'+clave,*esperado))
                finally:db.close()
            return {'estado':'sin_cambios','generados':0,'fragmentos':meta['fragmentos'],'indice_id':activa['indice_id'],'segundos':round(time.perf_counter()-inicio,3)}
        cache=abrir_cache(carpeta_cache/'embeddings.sqlite3')
        cache.execute('ATTACH DATABASE ? AS objetivo',(str(snap),))
        cache.execute("UPDATE ejecuciones SET estado='interrumpida' WHERE estado='en_curso'")
        cache.execute('INSERT INTO ejecuciones(id,inicio_utc,estado,configuracion_json) VALUES(?,?,?,?)',
            (run,ahora(),'en_curso',canonico({'lote':lote,'hilos':hilos,'configuracion_sha256':clave,**meta})))
        try:
            for fila in cache.execute('SELECT e.* FROM embeddings e WHERE EXISTS(SELECT 1 FROM objetivo.fragmentos s WHERE s.entrada_sha=e.entrada_sha)').fetchall():
                try:vector_guardado(fila)
                except ValueError:cache.execute('DELETE FROM embeddings WHERE entrada_sha=?',(fila['entrada_sha'],));invalidos+=1
            faltan=cache.execute('''SELECT COUNT(DISTINCT s.entrada_sha) FROM objetivo.fragmentos s
                LEFT JOIN embeddings e USING(entrada_sha) WHERE e.entrada_sha IS NULL''').fetchone()[0]
            consulta=cache.execute('''SELECT DISTINCT s.entrada_sha,s.entrada,s.tokens FROM objetivo.fragmentos s
                LEFT JOIN embeddings e USING(entrada_sha) WHERE e.entrada_sha IS NULL ORDER BY s.tokens,s.entrada_sha''')
            print(canonico({'etapa':'embeddings','pendientes_unicos':faltan,'invalidos_detectados':invalidos,'fragmentos':meta['fragmentos']}),flush=True)
            inferencia=0.0;modelo_inicio=time.perf_counter();lotes=0;ultimo=inicio
            if faltan:modelo=modelo_factory(hilos=hilos)
            carga=time.perf_counter()-modelo_inicio
            while rows:=consulta.fetchmany(lote):
                t=time.perf_counter();vectores=modelo.representar([r['entrada'] for r in rows],tokens_esperados=[r['tokens'] for r in rows]);inferencia+=time.perf_counter()-t
                with cache:
                    cache.execute('BEGIN IMMEDIATE')
                    for r,v in zip(rows,vectores,strict=True):
                        datos=validar_vector(v).astype('<f4',copy=False).tobytes()
                        cache.execute('INSERT INTO embeddings VALUES(?,?,?,?,?)',(r['entrada_sha'],datos,hashlib.sha256(datos).hexdigest(),r['tokens'],ahora()))
                    generados+=len(rows);lotes+=1
                    cache.execute('UPDATE ejecuciones SET generados=?,segundos=?,memoria_json=? WHERE id=?',(generados,time.perf_counter()-inicio,canonico(memoria_proceso()),run));cache.commit()
                t=time.perf_counter()
                if t-ultimo>=20 or generados==faltan:
                    progreso={'etapa':'embeddings','run':run,'generados':generados,'pendientes':faltan-generados,
                        'segundos':round(t-inicio,2),'inferencia_segundos':round(inferencia,2),'fragmentos_s_inferencia':round(generados/inferencia,3),
                        'eta_segundos_estimada':round((faltan-generados)*inferencia/generados,1),**memoria_proceso()}
                    json_atomico(carpeta_cache/'progreso.json',progreso);print(canonico(progreso),flush=True);ultimo=t
                if limite_lotes is not None and lotes>=limite_lotes:
                    cache.execute("UPDATE ejecuciones SET estado='interrumpida',fin_utc=? WHERE id=?",(ahora(),run))
                    return {'estado':'interrumpido_controlado','generados':generados,'faltan':faltan-generados}
            cache.execute("UPDATE ejecuciones SET estado='embeddings_completos',fin_utc=?,generados=?,segundos=?,memoria_json=? WHERE id=?",(ahora(),generados,time.perf_counter()-inicio,canonico(memoria_proceso()),run))
            # Todos los fragmentos se incorporan, incluso si comparten una entrada numérica cacheada.
            indice=faiss.IndexIDMap2(faiss.IndexFlatIP(384));faiss.omp_set_num_threads(hilos)
            filas=cache.execute('SELECT s.fragmento_id,e.* FROM objetivo.fragmentos s JOIN embeddings e USING(entrada_sha) ORDER BY s.fragmento_id')
            while rows:=filas.fetchmany(1024):
                indice.add_with_ids(np.stack([vector_guardado(r) for r in rows]),np.array([r['fragmento_id'] for r in rows],dtype='int64'))
            ids=faiss.vector_to_array(indice.id_map)
            esperados=np.array([r[0] for r in cache.execute('SELECT fragmento_id FROM objetivo.fragmentos ORDER BY fragmento_id')],dtype='int64')
            if indice.ntotal!=meta['fragmentos'] or not np.array_equal(ids,esperados) or len(np.unique(ids))!=len(ids):raise ValueError('FAISS incompleto o IDs incompatibles')
            gen=directorio/'generaciones'/(meta['snapshot_sha256'][:16]+'-'+run);gen.mkdir(parents=True)
            temporal=gen/'indice.faiss.tmp';guardar_faiss(indice,temporal)
            temporal.replace(gen/'indice.faiss');recargado=cargar_faiss(gen/'indice.faiss')
            if recargado.ntotal!=indice.ntotal or recargado.d!=384 or not np.array_equal(faiss.vector_to_array(recargado.id_map),ids):raise ValueError('Recarga FAISS inválida')
            sha=huella(gen/'indice.faiss');iid=entero_estable('indice-e5',clave,meta['snapshot_sha256'],sha)
            manifiesto={**meta,'indice_id':iid,'configuracion_sha256':clave,'modelo':conf['modelo'],'revision_modelo':conf['revision'],
                'dimension':384,'normalizado':True,'metrica':'coseno mediante IP','tipo_indice':'IndexIDMap2(IndexFlatIP)',
                'sha256_indice':sha,'bytes_indice':(gen/'indice.faiss').stat().st_size,'generado_utc':ahora(),
                'snapshot':snap.relative_to(directorio).as_posix(),'lote':lote,'hilos':hilos,'bibliotecas':versiones()}
            json_atomico(gen/'manifiesto.json',manifiesto)
            if fallo_en=='archivos':raise RuntimeError('Interrupción de prueba antes del registro')
            # No publicar sobre un corpus que cambió durante la inferencia.
            with bloqueo_escritura(base):
                actual,_=snapshot(base,directorio)
                if actual!=meta:raise IndiceDesactualizado('El corpus cambió durante la generación; repetir reutiliza los embeddings confirmados')
                db=conectar(base)
                try:
                    consumidor=registrar(db,{**manifiesto,'_snapshot_local':str(snap)},gen,conf)
                    if fallo_en=='registro':raise RuntimeError('Interrupción de prueba antes de activar')
                    json_atomico(directorio/'activo.json',{'generacion':gen.relative_to(directorio).as_posix(),'sha256_manifiesto':huella(gen/'manifiesto.json')})
                    if fallo_en=='puntero':raise RuntimeError('Interrupción de prueba después de activar')
                    with transaccion(db):
                        db.execute('''INSERT INTO consumidores_indices VALUES(?,?,?,?) ON CONFLICT(consumidor) DO UPDATE SET
                            ultimo_cambio_id=excluded.ultimo_cambio_id,revision_modelo=excluded.revision_modelo,metadatos_json=excluded.metadatos_json''',
                            (consumidor,meta['ultimo_cambio_id'],conf['revision'],canonico({'indice_id':iid,'snapshot_sha256':meta['snapshot_sha256']})))
                finally:db.close()
            resultado={'estado':'completo','run':run,'generados':generados,'invalidos_detectados':invalidos,'fragmentos':indice.ntotal,
                'indice_id':iid,'segundos':round(time.perf_counter()-inicio,3),'inferencia_segundos':round(inferencia,3),
                'carga_modelo_segundos':round(carga,3),'fragmentos_s_inferencia':round(generados/inferencia,3) if inferencia else None,
                'lote':lote,'hilos':hilos,'configuracion_sha256':clave,'dimension':384,**memoria_proceso()}
            json_atomico(carpeta_cache/('resultado-'+run+'.json'),resultado)
            print(canonico(resultado),flush=True);return resultado
        finally:cache.close()


def versiones():
    from importlib.metadata import version
    return {n:version(n) for n in ('torch','sentence-transformers','transformers','numpy','faiss-cpu','tokenizers')}

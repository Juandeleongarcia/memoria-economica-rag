"""Ensayo aislado con textos/citas reales y E5 real; jamás modifica el corpus principal."""
import json
import time
import uuid
from pathlib import Path
from memoria_economica.rag.almacenamiento.base import conectar,inicializar
from memoria_economica.rag.recuperacion.indice import actualizar,leer_activo,cargar_faiss,json_atomico
from memoria_economica.rag.recuperacion.modelo import ModeloE5
from memoria_economica.rag.ingesta.adquisicion import RAIZ,ahora,huella
import faiss


def main():
    inicio=time.perf_counter();raiz=RAIZ/'.cache'/('incremental-real-'+uuid.uuid4().hex);raiz.mkdir()
    base=raiz/'corpus.sqlite3';destino=raiz/'indice';src=conectar(solo_lectura=True);db=conectar(base);inicializar(db)
    seleccion=[dict(r) for r in src.execute('''SELECT f.* FROM fragmentos_vigentes f JOIN documentos d USING(documento_id)
        JOIN archivos a USING(archivo_id) WHERE f.tokens BETWEEN 150 AND 400 AND a.padre_archivo_id IS NULL ORDER BY fragmento_id LIMIT 5''')]
    if len(seleccion)!=5:raise ValueError('Faltan fragmentos reales para el ensayo')
    def copiar(tabla,fila):
        claves=list(fila.keys());db.execute('INSERT OR IGNORE INTO '+tabla+'('+','.join(claves)+') VALUES('+','.join('?'*len(claves))+')',tuple(fila[k] for k in claves))
    for f in seleccion:
        d=src.execute('SELECT * FROM documentos WHERE documento_id=?',(f['documento_id'],)).fetchone()
        copiar('fuentes',src.execute('SELECT * FROM fuentes WHERE fuente_id=?',(d['fuente_id'],)).fetchone())
        copiar('recursos',src.execute('SELECT * FROM recursos WHERE fuente_id=?',(d['fuente_id'],)).fetchone())
        copiar('archivos',src.execute('SELECT * FROM archivos WHERE archivo_id=?',(d['archivo_id'],)).fetchone());copiar('documentos',d)
    def agregar(n):
        f=seleccion[n];copiar('fragmentos',f)
        for r in src.execute('SELECT * FROM fragmentos_paginas WHERE fragmento_id=?',(f['fragmento_id'],)):
            copiar('paginas',src.execute('SELECT * FROM paginas WHERE pagina_id=?',(r['pagina_id'],)).fetchone());copiar('fragmentos_paginas',r)
        evento(n,'alta')
    def evento(n,operacion):
        f=seleccion[n];db.execute('INSERT INTO cambios_fragmentos(fragmento_id,operacion,sha256_texto,configuracion_fragmentador,fecha_utc) VALUES(?,?,?,?,?)',
            (f['fragmento_id'],operacion,f['sha256_texto'],f['configuracion_fragmentador'],ahora()))
    for n in range(3):agregar(n)
    modelo=ModeloE5(hilos=2);pasos=[]
    def ejecutar(nombre,esperados,**kw):
        r=actualizar(base,destino,lote=2,hilos=2,modelo_factory=lambda **_:modelo,**kw)
        if r['generados']!=esperados:raise AssertionError('Se han recalculado entradas innecesarias')
        pasos.append({'paso':nombre,**r});return r
    ejecutar('interrupcion_tras_dos_entradas',2,limite_lotes=1)
    if (destino/'activo.json').exists():raise AssertionError('Se publicó un índice incompleto')
    ejecutar('reanudar_solo_una_pendiente',1)
    agregar(3);ejecutar('alta_nueva',1)
    db.execute('UPDATE fragmentos SET activo=0 WHERE fragmento_id=?',(seleccion[0]['fragmento_id'],));evento(0,'baja')
    agregar(4);ejecutar('sustituir_y_retirar',1)
    db.execute('UPDATE fragmentos SET activo=1 WHERE fragmento_id=?',(seleccion[0]['fragmento_id'],));evento(0,'alta')
    ejecutar('restaurar_reutilizando_vector',0)
    meta,p=leer_activo(destino);antes=(huella(p/'indice.faiss'),(p/'indice.faiss').stat().st_mtime_ns)
    ejecutar('repetir_sin_cambios',0)
    if antes!=(huella(p/'indice.faiss'),(p/'indice.faiss').stat().st_mtime_ns):raise AssertionError('Índice alterado sin cambios')
    ejecutar('reconstruir_desde_cache',0,reconstruir=True)
    meta,p=leer_activo(destino);indice=cargar_faiss(p/'indice.faiss')
    esperados={r[0] for r in db.execute('SELECT fragmento_id FROM fragmentos_vigentes')}
    if set(map(int,faiss.vector_to_array(indice.id_map)))!=esperados:raise AssertionError('IDs finales incompatibles')
    fk=[tuple(r) for r in db.execute('PRAGMA foreign_key_check')]
    if fk:raise AssertionError('Referencias inválidas en el ensayo')
    resultado={'fecha_utc':ahora(),'correcto':True,'modelo_real':modelo.config['modelo'],'revision':modelo.config['revision'],
        'fragmentos_reales_copiados':len(seleccion),'fuentes':[r[0] for r in db.execute('SELECT fuente_id FROM fuentes')],
        'ids_originales':[f['fragmento_id'] for f in seleccion],'embeddings_reales_generados':5,'vectores_finales':indice.ntotal,
        'pasos':pasos,'errores_fk':fk,'segundos':round(time.perf_counter()-inicio,3),
        'alcance':'Copia privada de cinco fragmentos reales con documentos, archivos y páginas originales. No modifica SQLite principal ni publica textos. Encoder E5 real; no mocks.'}
    db.close();src.close();json_atomico(RAIZ/'docs/incremental_real.json',resultado);print('Ensayo incremental real superado',flush=True)


if __name__=='__main__':main()

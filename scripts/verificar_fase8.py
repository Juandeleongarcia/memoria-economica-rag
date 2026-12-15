"""Verifica artefactos y checkpoints sin generar, indexar, descargar ni modificar SQLite."""
import json
import sqlite3
import subprocess
import faiss
import numpy as np
from memoria_economica.evaluacion.referencias import RAIZ, guardar, sha
from memoria_economica.rag.recuperacion.buscador import Recuperador
from memoria_economica.rag.recuperacion.jerarquica import elegibles
from memoria_economica.rag.motor.permisos import PoliticaPermisos

def leer(p):return json.loads(p.read_text(encoding='utf-8-sig'))

def main():
    out=RAIZ/'outputs/fase8';dbpath=RAIZ/'data/processed/memoria_economica.sqlite3'
    db=sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True)
    counts={t:db.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ('documentos','paginas','fragmentos','observaciones')}
    active={t:db.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ('fragmentos_vigentes','observaciones_vigentes')};db.close()
    pointer=leer(RAIZ/'indexes/e5/activo.json');index=RAIZ/'indexes/e5'/pointer['generacion']/'indice.faiss'
    fingerprint=sha(index);assert fingerprint=='01785768c3f6ad20488d8e018d6c67ca0c67933861d419a0be06dee9422b6281'
    # La API C de FAISS no abre rutas Unicode de Windows; mismo método que el cargador.
    idx=faiss.deserialize_index(np.fromfile(index,dtype=np.uint8));assert idx.ntotal==79537
    title=leer(RAIZ/'indexes/jerarquico_fase8/manifest.json');assert sha(RAIZ/'indexes/jerarquico_fase8/titulos.npz')==title['sha256']
    frozen=leer(out/'seleccion.json');assert all(sha(RAIZ/f)==h for f,h in frozen['huellas'].items())
    p=PoliticaPermisos();excerpts=0
    with Recuperador() as r:
        eligible=elegibles(r,p)
        assert all(v['id'] in eligible for v in title['documentos'])
        for path in list((out/'recuperacion').glob('*/*.json'))+list((out/'contextos_generacion').glob('*.json')):
            ev=leer(path)['evidencias'];rows=r._filas([e['fragmento_id'] for e in ev]);seen=set()
            for e in ev:
                row=rows[e['fragmento_id']];a=e['offset_extracto_inicio'];b=e['offset_extracto_fin']
                assert row['texto'][a:b]==e['texto'];assert row['documento_id'] in eligible
                assert e['fragmento_id'] not in seen;seen.add(e['fragmento_id']);excerpts+=1
    protected=['frontend','src/memoria_economica/rag/almacenamiento','src/memoria_economica/rag/motor/cuantitativo.py','src/memoria_economica/rag/motor/servicio.py','config/permisos_contexto.json','config/modelo_e5.json','evaluacion']
    diff=subprocess.check_output(['git','diff','141d958','--name-only','--',*protected],cwd=RAIZ,text=True);assert not diff.strip()
    result={'fecha':'2026-12-15','conteos_sqlite_incluyen_versiones_inactivas':counts,'conteos_vigentes':active,'sqlite_bytes':dbpath.stat().st_size,'indice_sha256':fingerprint,
        'vectores':idx.ntotal,'dimension':idx.d,'titulos_vectorizados_adicionales':len(title['documentos']),
        'documentos_autorizados_recuperacion_local':len(eligible),'extractos_checkpoint_con_literalidad_y_permiso_verificados':excerpts,
        'huellas_configuracion_experimental_conservadas':True,'componentes_protegidos_sin_diff':protected,
        'fuentes_economicas_nuevas':0,'modelos_nuevos':0,'vectores_primarios_recalculados':0,
        'llamadas_generativas_fase8':len(leer(out/'llamadas.json')),'preguntas_finales_utilizadas':0,
        'activo_en_produccion':False,'limite':'Comprobación de estructura, texto literal y permisos vigentes; no certifica respaldo semántico.'}
    guardar(RAIZ/'docs/fase8/preservacion.json',result);print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()

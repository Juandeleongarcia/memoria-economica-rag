"""Contrasta los 128 resultados y todos los vectores anteriores, sin inferencia."""
import json
import faiss
import numpy as np
from memoria_economica.evaluacion.referencias import RAIZ,guardar,sha
from memoria_economica.rag.recuperacion.indice import leer_activo,cargar_faiss,DIRECTORIO


def main():
    frozen=json.loads((RAIZ/'outputs/optimizacion/baseline_128.json').read_text(encoding='utf-8'))
    bad=[qid for qid,h in frozen['resultados'].items() if sha(RAIZ/'outputs/evaluacion_intensiva/baseline_v1/resultados'/(qid+'.json'))!=h]
    old=[p for p in (DIRECTORIO/'generaciones').glob('*/manifiesto.json') if json.loads(p.read_text(encoding='utf-8')).get('sha256_indice')=='b75009a26b5fbbea50eecbffd9e15f600f9611244a8991327e5a6a5f5c8bb67e']
    if not old:raise ValueError('Falta generación anterior verificable')
    path=old[0].parent/'indice.faiss'
    if sha(path)!='b75009a26b5fbbea50eecbffd9e15f600f9611244a8991327e5a6a5f5c8bb67e':raise ValueError('Índice anterior alterado')
    meta,folder=leer_activo();previous=cargar_faiss(path);current=cargar_faiss(folder/'indice.faiss')
    oldids=faiss.vector_to_array(previous.id_map);newids=faiss.vector_to_array(current.id_map)
    positions=np.searchsorted(newids,oldids);present=bool(np.all(positions<len(newids)) and np.array_equal(newids[positions],oldids))
    vectors=faiss.downcast_index(current.index).reconstruct_n(0,current.ntotal)
    oldvectors=faiss.downcast_index(previous.index).reconstruct_n(0,previous.ntotal)
    equal=bool(present and np.array_equal(vectors[positions],oldvectors))
    report={'baseline_resultados':len(frozen['resultados']),'resultados_alterados':bad,'vectores_anteriores':previous.ntotal,
        'ids_anteriores_conservados':present,'vectores_anteriores_identicos_bit_a_bit':equal,'vectores_actuales':current.ntotal,
        'vectores_nuevos':current.ntotal-previous.ntotal,'inferencia':False,
        'finales_ejecutados':sum(1 for p in (RAIZ/'outputs/evaluacion_intensiva').glob('*/resultados/*.json') if json.loads(p.read_text(encoding='utf-8')).get('particion')=='final')}
    guardar(RAIZ/'docs/optimizacion/preservacion.json',report);print(json.dumps(report))
    if bad or not equal or report['finales_ejecutados']:raise SystemExit(1)


if __name__=='__main__':main()

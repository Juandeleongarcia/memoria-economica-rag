"""Comparación bit a bit de todos los vectores anteriores, alineados por ID."""
import json
import faiss
import numpy as np
from memoria_economica.evaluacion.referencias import RAIZ,guardar,sha
from memoria_economica.rag.recuperacion.indice import cargar_faiss

def main():
    root=RAIZ/'indexes/e5';old=root/'generaciones/e1981d157e6534c1-fc44cbc6fe564974b1ef36b06d508d8e/indice.faiss'
    if sha(old)!='c5d780fb63fb4c3bf963cc264c0bd82e418578d3c916e6c88584397a089dd95e':raise ValueError('Baseline alterado')
    pointer=json.loads((root/'activo.json').read_text(encoding='utf-8'));new=root/pointer['generacion']/'indice.faiss'
    if new==old:raise ValueError('No se ha publicado una generación nueva')
    a,b=cargar_faiss(old),cargar_faiss(new);ia,ib=faiss.vector_to_array(a.id_map),faiss.vector_to_array(b.id_map)
    va=faiss.downcast_index(a.index).reconstruct_n(0,a.ntotal);vb=faiss.downcast_index(b.index).reconstruct_n(0,b.ntotal)
    positions={int(fid):i for i,fid in enumerate(ib)}
    missing=[int(fid) for fid in ia if int(fid) not in positions]
    same=not missing and np.array_equal(va,vb[np.array([positions[int(fid)] for fid in ia])])
    report={'baseline_vectores':a.ntotal,'actual_vectores':b.ntotal,'anteriores_ausentes':len(missing),'anteriores_identicos_bit_a_bit':bool(same),
        'ids_nuevos':len(set(map(int,ib))-set(map(int,ia))),'dimension':b.d,'sha256_anterior':sha(old),'sha256_actual':sha(new),
        'norma_l2_min':float(np.linalg.norm(vb,axis=1).min()),'norma_l2_max':float(np.linalg.norm(vb,axis=1).max()),
        'final_banco_sha256':sha(RAIZ/'evaluacion/banco_final.json'),'nota':'No se ejecutan embeddings ni preguntas; alineación por ID, no por posición de inserción.'}
    guardar(RAIZ/'docs/fase4/preservacion.json',report)
    if not same:raise ValueError('No se conservan todos los vectores previos')
    print(json.dumps(report))

if __name__=='__main__':main()

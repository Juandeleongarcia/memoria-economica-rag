"""Benchmark local de lotes/hilos sobre una muestra estratificada real, sin LLM."""
from __future__ import annotations
import json
import time
import numpy as np
from memoria_economica.rag.almacenamiento.base import conectar
from memoria_economica.rag.recuperacion.modelo import ModeloE5,memoria_proceso
from memoria_economica.rag.ingesta.adquisicion import RAIZ,guardar_json,ahora


def main():
    db=conectar(solo_lectura=True)
    filas=list(db.execute('''SELECT f.fragmento_id,f.tokens,d.idioma FROM fragmentos_vigentes f
        JOIN documentos d USING(documento_id) ORDER BY d.idioma,f.tokens,f.fragmento_id'''))
    ids=[]
    for idioma in ('es','en'):
        grupo=[r[0] for r in filas if r[2]==idioma]
        ids.extend(grupo[int(i)] for i in np.linspace(0,len(grupo)-1,48))
    muestras=[db.execute("SELECT json_extract(metadatos_json,'$.entrada_e5'),tokens FROM fragmentos WHERE fragmento_id=?",(i,)).fetchone() for i in ids]
    textos=[r[0] for r in muestras];tokens=[r[1] for r in muestras];db.close()
    t=time.perf_counter();modelo=ModeloE5(hilos=4);carga=time.perf_counter()-t
    modelo.representar(textos[:4],tokens_esperados=tokens[:4]);medidas=[];referencia=None
    for hilos in (2,4,8):
        modelo.torch.set_num_threads(hilos)
        for lote in (8,16,32):
            inicio=time.perf_counter();salidas=[]
            for i in range(0,len(textos),lote):salidas.append(modelo.representar(textos[i:i+lote],tokens_esperados=tokens[i:i+lote]))
            salidas=np.concatenate(salidas);segundos=time.perf_counter()-inicio
            if referencia is None:referencia=salidas
            diferencia=float(np.max(np.abs(salidas-referencia)))
            if not np.allclose(salidas,referencia,atol=2e-5,rtol=1e-4):raise ValueError('Resultados inconsistentes entre configuraciones')
            medida={'hilos':hilos,'lote':lote,'fragmentos':len(textos),'segundos':round(segundos,4),'fragmentos_s':len(textos)/segundos,'max_diferencia_float32':diferencia,**memoria_proceso()}
            medidas.append(medida);print(json.dumps(medida),flush=True)
    elegida=max(medidas,key=lambda r:r['fragmentos_s'])
    informe={'fecha_utc':ahora(),'modelo_revision':modelo.config['revision'],'configuracion_sha256':modelo.huella,
        'carga_modelo_segundos':round(carga,3),'muestra':{'fragmentos':len(ids),'idiomas':['es','en'],'seleccion':'48 cuantiles por idioma, ordenados por tokens e ID','min_tokens':min(tokens),'max_tokens':max(tokens),'ids':ids},
        'mediciones':medidas,'seleccion':elegida,'limite':'Una pasada por configuración con calentamiento inicial; no garantiza estabilidad térmica ni el rendimiento de todo el corpus.'}
    guardar_json(RAIZ/'docs/rendimiento_e5.json',informe)
    guardar_json(RAIZ/'config/recuperacion.json',{'lote_embeddings':elegida['lote'],'hilos_cpu':elegida['hilos'],'top_k':5,'candidatos_por_buscardor':60,'rrf_k':60,'max_por_documento':2,'solapamiento_maximo':0.5})
    print('Benchmark terminado; selección medida guardada.',flush=True)


if __name__=='__main__':main()

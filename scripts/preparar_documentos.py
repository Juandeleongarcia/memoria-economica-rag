"""Preparación opcional de caché documental local; no escribe la base ni índices."""
import json
import time

from memoria_economica.rag.ingesta.adquisicion import RAIZ,huella,ahora,guardar_json
from memoria_economica.rag.almacenamiento.documentos import preparar


def main():
    m=json.loads((RAIZ/'data/manifests/fuentes.json').read_text(encoding='utf-8'));resultados=[];inicio=time.perf_counter()
    for f in m['fuentes']:
        if f['estado']!='descargada' or f['tipo'] not in {'documental','documental_metodologica'}:continue
        t=time.perf_counter()
        try:
            for a in f['archivos']:
                if huella(RAIZ/a['ruta_local'])!=a['sha256']:raise ValueError('Original distinto del manifiesto')
            ps,meta,a,cs,hit=preparar(f)
            r={'id':f['id'],'estado':'preparado','paginas':len(ps),'fragmentos':len(cs),'cache_reutilizada':hit,'segundos':round(time.perf_counter()-t,3)}
        except Exception as e:r={'id':f['id'],'estado':'error','tipo':type(e).__name__}
        resultados.append(r);print(json.dumps(r,ensure_ascii=False),flush=True)
        guardar_json(RAIZ/'data/processed/preparacion_documentos.json',{'fecha_utc':ahora(),'segundos':round(time.perf_counter()-inicio,3),'resultados':resultados})
    return 1 if any(r['estado']=='error' for r in resultados) else 0


if __name__=='__main__':raise SystemExit(main())

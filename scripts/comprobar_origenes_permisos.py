"""HEAD de los 242 originales: comprueba enlaces sin descargar fuentes económicas.

Solo escribe metadatos HTTP en .cache; no sigue autenticación ni usa cookies/claves.
Una respuesta HTTP no equivale a permiso. No reintenta bloqueos ni elude controles.
"""
import json
import ssl
import sys
import time
from concurrent.futures import ThreadPoolExecutor,as_completed
from urllib.parse import urlsplit
import httpx
import truststore
from memoria_economica.rag.almacenamiento.base import conectar
from memoria_economica.rag.ingesta.adquisicion import RAIZ


def main():
    sys.stdout.reconfigure(encoding='utf-8');db=conectar(solo_lectura=True)
    docs=[dict(r) for r in db.execute('SELECT d.fuente_id,f.url_original FROM documentos d JOIN fuentes f USING(fuente_id) WHERE d.activo=1 ORDER BY d.fuente_id')];db.close()
    destino=RAIZ/'.cache/origenes_permisos.json'
    previos=json.loads(destino.read_text(encoding='utf-8')) if destino.exists() else {}
    def comprobar(doc):
        if urlsplit(doc['url_original']).hostname=='fraser.stlouisfed.org':
            return doc['fuente_id'],{'url_original':doc['url_original'],'estado_http':None,
                'fecha':'2026-12-08','metodo':'Sin petición: los términos FRASER excluyen bots; revisión del original local y del titular Board.'}
        # Un trabajador por URL; dos en total, con pausa y límite de tiempo.
        time.sleep(.5)
        try:
            with httpx.Client(verify=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT),trust_env=False,follow_redirects=True,max_redirects=4,timeout=12,headers={'User-Agent':'MemoriaEconomicaRAG-auditoria-academica/1.0'}) as c:
                r=c.head(doc['url_original'])
                return doc['fuente_id'],{'url_original':doc['url_original'],'estado_http':r.status_code,'url_resuelta':str(r.url),'tipo':r.headers.get('content-type'),'fecha':'2026-12-08','metodo':'HEAD sin descargar cuerpo'}
        except httpx.HTTPError as e:
            return doc['fuente_id'],{'url_original':doc['url_original'],'estado_http':None,'error_tipo':type(e).__name__,'fecha':'2026-12-08','metodo':'HEAD sin descargar cuerpo'}
    with ThreadPoolExecutor(max_workers=2) as pool:
        tareas=[pool.submit(comprobar,d) for d in docs if d['fuente_id'] not in previos]
        for t in as_completed(tareas):
            clave,valor=t.result();previos[clave]=valor
            destino.write_text(json.dumps(previos,ensure_ascii=False,indent=2),encoding='utf-8')
            if len(previos)%20==0:print(json.dumps({'origenes_comprobados':len(previos)},ensure_ascii=False),flush=True)
    print(json.dumps({'final':len(previos),'no_descarga_cuerpos':True},ensure_ascii=False),flush=True)


if __name__=='__main__':main()

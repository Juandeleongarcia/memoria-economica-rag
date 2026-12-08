"""Prueba HTTP real: servidor local propio, Groq real e idempotencia; cierre garantizado."""
import json
import socket
import subprocess
import sys
import time
from uuid import uuid4
import httpx
from memoria_economica.rag.ingesta.adquisicion import RAIZ
from memoria_economica.rag.almacenamiento.base import conectar


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    with socket.socket() as reserva:
        reserva.bind(('127.0.0.1',0));puerto=reserva.getsockname()[1]
    proceso=subprocess.Popen([sys.executable,'-m','uvicorn','memoria_economica.backend.app:app','--host','127.0.0.1','--port',str(puerto),'--no-access-log','--log-level','critical'],cwd=RAIZ,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    try:
        with httpx.Client(base_url=f'http://127.0.0.1:{puerto}',timeout=240,trust_env=False) as c:
            for _ in range(150):
                try:
                    if c.get('/api/salud',timeout=1).status_code==200:break
                except httpx.TransportError:pass
                if proceso.poll() is not None:raise RuntimeError('El servidor no pudo iniciar')
                time.sleep(.1)
            else:raise RuntimeError('Servidor sin respuesta')
            t=time.perf_counter();cid=c.post('/api/conversaciones').json()['conversacion_id'];preparacion=time.perf_counter()-t
            payload={'conversacion_id':cid,'solicitud_id':str(uuid4()),'pregunta':'Calcula el CAGR del PIB real por habitante de España entre 1913 y 1950 según Maddison y prepara un gráfico.'}
            r=c.post('/api/preguntas',json=payload);assert r.status_code==200
            datos=r.json()
            assert datos['estado']=='suficiente',datos['estado']
            assert datos['calculos'] and datos['graficos']
            assert isinstance(datos['evidencias_cuantitativas'][0]['observacion_id'],str)
            repetida=c.post('/api/preguntas',json=payload).json()
            assert repetida['consulta_id']==datos['consulta_id'] and repetida['metricas']['idempotencia']
            ruta=f'/api/conversaciones/{cid}/consultas/{datos["consulta_id"]}'
            verificadas=[]
            for nombre in ['referencias','tablas','graficos']:
                respuesta=c.get(ruta+'/'+nombre)
                assert respuesta.status_code==200 and respuesta.json()[nombre]
                verificadas.append(nombre)
            otra=c.post('/api/conversaciones').json()['conversacion_id']
            assert c.get(ruta.replace(cid,otra)+'/referencias').status_code==404
            assert c.post('/api/preguntas',json=payload|{'pregunta':'Otra pregunta'}).status_code==409
            assert c.get('/api/salud',headers={'Origin':'https://ajeno.example'}).status_code==403
            db=conectar(solo_lectura=True)
            for o in datos['evidencias_cuantitativas']:
                assert db.execute('SELECT valor_decimal FROM observaciones_vigentes WHERE observacion_id=?',(o['observacion_id'],)).fetchone()[0]==o['valor_decimal']
            db.close()
            c.delete('/api/conversaciones/'+cid);assert c.get(ruta).status_code==404
            c.delete('/api/conversaciones/'+otra)
            salida={'correcto':True,'preparacion_http_segundos':round(preparacion,3),'endpoints_verificados':verificadas,
                'idempotencia':True,'aislamiento':True,'origen_rechazado':True,'observaciones_contrastadas':len(datos['evidencias_cuantitativas']),
                'metricas':datos['metricas'],'calculo':datos['calculos'][0]['resultado_decimal']}
            (RAIZ/'outputs/api_rag_real.json').write_text(json.dumps(salida,ensure_ascii=False,indent=2),encoding='utf-8')
            print(json.dumps(salida,ensure_ascii=False),flush=True)
    finally:
        proceso.terminate()
        try:proceso.wait(timeout=10)
        except subprocess.TimeoutExpired:proceso.kill();proceso.wait(timeout=10)


if __name__=='__main__':main()

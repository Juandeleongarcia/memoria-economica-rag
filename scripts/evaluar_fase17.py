"""Regresiones HTTP reales y reanudables, sin contextos manuales."""
import json
from pathlib import Path
from time import perf_counter
from uuid import uuid4
import httpx

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'outputs/fase17';DOC=ROOT/'docs/fase17'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def save(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(p)

def main():
    cases=load(DOC/'diseno.json')['preguntas'];priority=['R1','R4','R5','N3','N5','N6']
    cases.sort(key=lambda c:(priority.index(c['id']) if c['id'] in priority else len(priority)))
    with httpx.Client(base_url='http://127.0.0.1:8000',trust_env=False,timeout=240) as c:
        c.post('/api/preparar').raise_for_status();save(OUT/'estado.json',c.get('/api/recursos').json())
        for case in cases:
            key=case['id'];target=OUT/'respuestas'/(key+'.json');ledger=load(OUT/'reservas.json') if (OUT/'reservas.json').exists() else []
            if target.exists() or any(x['id']==key for x in ledger):continue
            cid=c.post('/api/conversaciones').json()['conversacion_id'];payload={'conversacion_id':cid,'solicitud_id':str(uuid4()),'pregunta':case['pregunta']}
            save(OUT/'reservas.json',ledger+[{'id':key,'estado':'reservada','conversacion_id':cid}]);save(OUT/'solicitudes'/(key+'.json'),payload)
            print('Inicio',key,flush=True);start=perf_counter();response=c.post('/api/preguntas',json=payload);elapsed=perf_counter()-start;body=response.json()
            save(target,{'caso':case,'respuesta':body,'http_status':response.status_code,'segundos':elapsed})
            ledger=load(OUT/'reservas.json')
            for entry in ledger:
                if entry['id']==key:entry.update(estado='recibida',llamadas=body.get('metricas',{}).get('numero_llamadas',0),http_status=response.status_code)
            save(OUT/'reservas.json',ledger);print('Fin',key,body.get('estado'),round(elapsed,2),flush=True)

if __name__=='__main__':main()

"""Doce solicitudes máximas por HTTP real; no usa motor ni contextos manuales."""
import argparse
import json
from pathlib import Path
from time import perf_counter
from uuid import uuid4

import httpx

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'outputs/fase16';DOC=ROOT/'docs/fase16'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def save(p,d):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(p)


def main(mode):
    design=load(DOC/'diseno.json');ledgerpath=OUT/'reservas_http.json'
    with httpx.Client(base_url='http://127.0.0.1:8000',trust_env=False,timeout=240) as c:
        c.post('/api/preparar').raise_for_status()
        status=c.get('/api/recursos');status.raise_for_status();state=status.json()
        if bool(state.get('sintesis_adaptativa'))!=(mode=='candidata') or not state.get('registro_evaluacion'):
            raise RuntimeError('El proceso activo no corresponde al modo de evaluación solicitado.')
        save(OUT/('estado_'+mode+'.json'),state)
        for case in design['preguntas']:
            key=case['id']+'_'+mode;target=OUT/'respuestas'/(key+'.json')
            ledger=load(ledgerpath) if ledgerpath.exists() else []
            if target.exists() or any(x['id']==key for x in ledger):continue
            if len(ledger)>=12:raise RuntimeError('Presupuesto agotado; no repetir solicitudes.')
            response=c.post('/api/conversaciones');response.raise_for_status();cid=response.json()['conversacion_id']
            payload={'conversacion_id':cid,'solicitud_id':str(uuid4()),'pregunta':case['pregunta']}
            save(ledgerpath,ledger+[{'id':key,'estado':'reservada_antes_de_POST','conversacion_id':cid}])
            save(OUT/'solicitudes'/(key+'.json'),payload)
            print('Inicio',key,flush=True);start=perf_counter()
            response=c.post('/api/preguntas',json=payload)
            elapsed=perf_counter()-start
            try:body=response.json()
            except ValueError:body={'error':'Respuesta no JSON'}
            save(target,{'caso':case,'modo':mode,'http_status':response.status_code,'respuesta':body,'latencia_http_segundos':elapsed})
            ledger=load(ledgerpath)
            for entry in ledger:
                if entry['id']==key:entry.update(estado='recibida',http_status=response.status_code,llamadas_llm=body.get('metricas',{}).get('numero_llamadas',0))
            save(ledgerpath,ledger)
            print('Fin',key,response.status_code,body.get('estado'),round(elapsed,2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('modo',choices=['activa','candidata']);main(p.parse_args().modo)

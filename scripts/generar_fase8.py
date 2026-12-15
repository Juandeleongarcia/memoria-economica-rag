"""Ocho consultas reales, contexto recuperado en ejecución, checkpoint antes de cada chat."""
import json
from uuid import uuid4
from time import perf_counter
from memoria_economica.evaluacion.referencias import RAIZ,guardar,sha
from memoria_economica.rag.motor.documental_fase8 import MotorDocumental
from memoria_economica.rag.motor.conversaciones import Conversaciones
from memoria_economica.rag.almacenamiento.estructura_documental import proyectar

OUT=RAIZ/'outputs/fase8'
def leer(p):return json.loads(p.read_text(encoding='utf-8-sig'))

def main():
    selection=leer(OUT/'seleccion.json')
    for f,h in selection['huellas'].items():
        if sha(RAIZ/f)!=h:raise RuntimeError('Cambió la configuración congelada: '+f)
    m=MotorDocumental(conversaciones=Conversaciones(OUT/'conversaciones.sqlite3'),preparar=False)
    original=m.contexto.recuperar;current={};cli=m.cliente;warmed=False
    def recuperar(plan,fuentes=()):
        ev,diag=original(plan,fuentes);guardar(OUT/'contextos_generacion'/(current['id']+'.json'),{'evidencias':ev,'diagnostico':diag})
        # Ejemplo real del JSONL contextualizado existente, sin volver a fragmentar.
        folder=OUT/'jsonl';folder.mkdir(exist_ok=True)
        with (folder/(current['id']+'.jsonl')).open('w',encoding='utf-8') as f:
            for e in ev:
                row=m.recuperador._filas([e['fragmento_id']])[e['fragmento_id']]
                meta=m.recuperador.db.execute('SELECT contenido_json FROM metadatos_documentos WHERE documento_id=?',(row['documento_id'],)).fetchone()
                obj=proyectar(row,json.loads(meta[0]) if meta else None)
                obj['extracto_seleccionado']={'texto':e['texto'],'inicio':e['offset_extracto_inicio'],'fin':e['offset_extracto_fin']}
                f.write(json.dumps(obj,ensure_ascii=False)+'\n')
        return ev,diag
    m.contexto.recuperar=recuperar
    ledgerpath=OUT/'llamadas.json'
    def antes(payload,sources):
        ledger=leer(ledgerpath) if ledgerpath.exists() else []
        if len(ledger)>=8 or any(x['id']==current['id'] for x in ledger):raise RuntimeError('No repetir consulta reservada o superar ocho llamadas')
        guardar(OUT/'solicitudes'/(current['id']+'.json'),{'payload':payload,'fuentes':sources})
        guardar(ledgerpath,ledger+[{'id':current['id'],'estado':'reservada','numero':len(ledger)+1}])
    def despues(raw):
        guardar(OUT/'salidas_originales'/(current['id']+'.json'),raw);ledger=leer(ledgerpath)
        for x in ledger:
            if x['id']==current['id']:x['estado']='error' if 'error' in raw else 'recibida'
        guardar(ledgerpath,ledger)
    cli.antes_llamada=antes;cli.despues_llamada=despues
    try:
        for case in leer(OUT/'generativas_plan.json'):
            current['id']=case['id'];path=OUT/'generacion'/(case['id']+'.json')
            if path.exists():print('Conservado',case['id'],flush=True);continue
            if ledgerpath.exists() and any(x['id']==case['id'] for x in leer(ledgerpath)):
                print('Reservada: revisar sin repetir',case['id'],flush=True);continue
            if not warmed:
                t=perf_counter();m.preparar();guardar(OUT/'preparacion_generacion.json',{'segundos':perf_counter()-t});warmed=True
            print('Inicio',case['id'],flush=True);start=perf_counter();cid=m.conversaciones.nueva()['conversacion_id']
            response=m.preguntar(cid,str(uuid4()),case['pregunta']).model_dump(mode='json')
            guardar(path,{'caso':case,'respuesta':response,'salida_original':cli.ultima_salida,'segundos':perf_counter()-start})
            print('Fin',case['id'],response['estado'],round(perf_counter()-start,2),flush=True)
    finally:m.cerrar()

if __name__=='__main__':main()

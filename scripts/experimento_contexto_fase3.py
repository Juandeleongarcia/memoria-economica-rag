"""Cuatro consultas locales pareadas; no finales ni evaluador generativo adicional."""
import json,uuid
from memoria_economica.evaluacion.referencias import RAIZ,banco,guardar,sha
from memoria_economica.rag.motor.local import MotorLocal
from memoria_economica.rag.motor.conversaciones import Conversaciones


def main():
    out=RAIZ/'outputs/fase3/contexto';out.mkdir(parents=True,exist_ok=True)
    cases={c['id']:c for c in banco('desarrollo')};ids=['Q0001','Q0016']
    manifest={'ids':ids,'presupuestos':[1200,2000],'modelo':'qwen3.5:4b','codigo':{p:sha(RAIZ/p) for p in ['src/memoria_economica/llm/ollama.py','src/memoria_economica/rag/motor/pasajes.py']}}
    frozen=out/'manifest.json'
    if frozen.exists() and json.loads(frozen.read_text(encoding='utf-8'))!=manifest:raise ValueError('Configuración modificada: no mezclar resultados')
    guardar(frozen,manifest)
    m=MotorLocal(conversaciones=Conversaciones(out/'conversaciones.sqlite3'))
    try:
        for qid in ids:
            for budget in manifest['presupuestos']:
                path=out/(qid+'_'+str(budget)+'.json')
                if path.exists():continue
                m.cliente.presupuesto_contexto=budget
                cid=m.conversaciones.nueva()['conversacion_id'];response=m.preguntar(cid,str(uuid.uuid4()),cases[qid]['pregunta']).model_dump(mode='json')
                guardar(path,response);print(qid,budget,response['estado'],response['metricas'],flush=True)
    finally:m.cerrar()
    rows=[]
    for path in out.glob('Q*.json'):
        j=json.loads(path.read_text(encoding='utf-8'));rows.append({'ensayo':path.stem,'estado_motor':j['estado'],'metricas':j['metricas'],'referencias':len(j['referencias'])})
    guardar(RAIZ/'docs/fase3/contexto.json',{'manifest':manifest,'resultados':rows,'limite':'Cuatro ejecuciones pareadas, dos preguntas de desarrollo; estados del motor no son calificaciones. Caché de ranking calentada tras la primera. No mide generalización ni garantiza20 s.'})


if __name__=='__main__':main()

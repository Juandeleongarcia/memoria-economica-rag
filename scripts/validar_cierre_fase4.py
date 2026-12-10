"""Dos regresiones históricas afectadas y tres casos cuantitativos; checkpoints privados."""
import json,time,uuid
from memoria_economica.evaluacion.referencias import RAIZ,guardar
from memoria_economica.rag.motor.local import MotorLocal
from memoria_economica.rag.motor.conversaciones import Conversaciones
from memoria_economica.rag.motor.pasajes import seleccionar
from evaluar_fase4 import PUBLICAS,manifiesto,congelar

CASOS=[next(x for x in PUBLICAS if x[0]==qid) for qid in ('P3','P5')]+[
 ('V10','discrepancia_definiciones','Contrasta el PIB real por habitante de España en 2019 según Maddison y Banco Mundial.'),
 ('V12','comparacion_geografica','Según Eurostat, compara el PIB real de España y Francia entre 2019 y 2023.'),
 ('V13','numerica','Indica el PIB nominal por habitante de Francia en 2019 según Banco Mundial.')]

def main():
    out=RAIZ/'outputs/fase4/cierre';manifest=manifiesto()|{'casos':json.loads(json.dumps(CASOS)),'nota':'Solo dos nuevas llamadas generativas para comprobar controles temporales; no repetir los otros resultados. Diferencias de caché impiden atribuir toda diferencia de latencia al código.'}
    congelar(out,manifest);m=MotorLocal(preparar=False,conversaciones=Conversaciones(out/'conversaciones.sqlite3'));current={};rows=[]
    original=m.cliente.generar_local
    def generar(pregunta,evidencias,esquema):
        budget=m.cliente.presupuesto_contexto
        if __import__('re').search(r'(?i)compara|diferencias|causas y consecuencias|por un lado',pregunta):budget=max(budget,m.cliente.config_contexto['presupuesto_multiaspecto_caracteres'])
        ps,meta=seleccionar(pregunta,evidencias,budget)
        guardar(out/(current['id']+'_contexto.json'),{'evidencias':evidencias,'pasajes':ps,'seleccion':meta})
        return original(pregunta,evidencias,esquema)
    m.cliente.generar_local=generar
    try:
        t=time.perf_counter();m.preparar();guardar(out/'preparacion.json',{'segundos':time.perf_counter()-t,'pertenencias_precargadas':len(m.recuperador._mapa_fragmentos)})
        for qid,cat,q in CASOS:
            current['id']=qid;path=out/(qid+'.json')
            if not path.exists():
                cid=m.conversaciones.nueva()['conversacion_id'];r=m.preguntar(cid,str(uuid.uuid4()),q).model_dump(mode='json');guardar(path,{'id':qid,'categoria':cat,'respuesta':r});print(qid,r['estado'],r['metricas'],flush=True)
            j=json.loads(path.read_text(encoding='utf-8'));r=j['respuesta'];rows.append({'id':qid,'categoria':cat,'estado_motor':r['estado'],'metricas':r['metricas'],'referencias':len(r['referencias'])})
    finally:m.cerrar()
    guardar(RAIZ/'docs/fase4/cierre.json',{'manifest':manifest,'resultados':rows,'nota':'Estados operativos, no calificaciones. Regresión dirigida; no reejecuta ni reemplaza el banco previo.'})

if __name__=='__main__':main()

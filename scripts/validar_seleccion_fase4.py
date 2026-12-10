"""Reprueba solo la corrección cuantitativa; una consulta mixta nueva, no repite históricas."""
import json,time,uuid
from memoria_economica.evaluacion.referencias import RAIZ,guardar
from memoria_economica.rag.motor.local import MotorLocal
from memoria_economica.rag.motor.conversaciones import Conversaciones
from evaluar_fase4 import PUBLICAS,manifiesto,congelar

CASOS=[next(x for x in PUBLICAS if x[0]=='P8'),
 ('V9','cagr','Según Eurostat, calcula el CAGR del PIB real de España entre 2019 y 2023.'),
 ('V10','discrepancia_definiciones','Contrasta el PIB real por habitante de España en 2019 según Maddison y Banco Mundial.'),
 ('V11','mixta','Según Eurostat, muestra el PIB real de España entre 2019 y 2023 y explica el contexto de la pandemia.')]

def main():
    out=RAIZ/'outputs/fase4/correccion_numerica';manifest=manifiesto()|{'casos':json.loads(json.dumps(CASOS)),'nota':'Corregir equivalencia territorial de unidades y resolución de fuente explícita. Recuperación/generación v2 intactas; no se repiten llamadas históricas previas.'}
    congelar(out,manifest);m=MotorLocal(preparar=False,conversaciones=Conversaciones(out/'conversaciones.sqlite3'))
    rows=[]
    try:
        t=time.perf_counter();m.preparar();guardar(out/'preparacion.json',{'segundos':time.perf_counter()-t})
        original=m.contexto.recuperar
        def recuperar(plan,*a,**kw):
            result=original(plan,*a,**kw);guardar(out/'contexto_mixto_privado.json',{'plan':plan.model_dump(mode='json'),'evidencias':result[0],'diagnostico':result[1]});return result
        m.contexto.recuperar=recuperar
        for qid,cat,q in CASOS:
            path=out/(qid+'.json')
            if not path.exists():
                cid=m.conversaciones.nueva()['conversacion_id'];r=m.preguntar(cid,str(uuid.uuid4()),q).model_dump(mode='json');guardar(path,{'id':qid,'categoria':cat,'respuesta':r});print(qid,r['estado'],r['metricas'],flush=True)
            j=json.loads(path.read_text(encoding='utf-8'));r=j['respuesta'];rows.append({'id':qid,'categoria':cat,'estado_motor':r['estado'],'metricas':r['metricas'],'referencias':len(r['referencias'])})
    finally:m.cerrar()
    guardar(RAIZ/'docs/fase4/correccion_numerica.json',{'manifest':manifest,'resultados':rows,'nota':'No sustituir ni borrar el fallo P8 previo. No es revisión independiente de exactitud semántica.'})

if __name__=='__main__':main()

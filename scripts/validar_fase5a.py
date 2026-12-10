"""Ocho consultas dirigidas, reanudables, sin banco final ni evaluador generativo."""
import json,re,time,uuid,sqlite3
from pathlib import Path
from memoria_economica.evaluacion.referencias import RAIZ,guardar,sha
from memoria_economica.rag.motor.local import MotorLocal
from memoria_economica.rag.motor.conversaciones import Conversaciones
from memoria_economica.rag.motor.pasajes import seleccionar

CASOS=[('A1','¿Qué consecuencias económicas tuvo la Primera Guerra Mundial para Europa?'),
 ('A2','¿Qué diferencias hubo entre las crisis del petróleo de 1973 y 1979?'),
 ('A3','¿Cómo evolucionó la inflación en España entre 2010 y 2023?'),
 ('A4','¿Qué consecuencias tuvo la crisis financiera de 2008 sobre el desempleo español?'),
 ('A5','Compara el crecimiento del PIB real de España, Alemania y Francia entre 2019 y 2023.'),
 ('G1','¿Qué diferencias existen entre las crisis de 1929 y 2008?'),
 ('G2','¿Qué papel desempeñaron el comercio y la inversión en las reformas económicas de China?'),
 ('G3','¿Cómo evolucionó el desempleo francés entre 2015 y 2023?')]

def main():
    out=RAIZ/'outputs/fase5a/v1';out.mkdir(parents=True,exist_ok=True)
    manifest={'casos':CASOS,'modelo':'qwen3.5:4b','fuentes_nuevas':0,'embeddings_documentales_nuevos':0,
        'indice':sha(RAIZ/'indexes/e5/activo.json'),'codigo':{p.relative_to(RAIZ).as_posix():sha(p) for p in (RAIZ/'src/memoria_economica').rglob('*.py')},
        'config':{p:sha(RAIZ/'config'/p) for p in ['contexto_local.json','recuperacion_avanzada.json','permisos_contexto.json']}}
    manifest=json.loads(json.dumps(manifest));mp=out/'manifest.json'
    if mp.exists() and json.loads(mp.read_text(encoding='utf-8'))!=manifest:raise ValueError('Configuración diferente: no mezclar ejecuciones')
    guardar(mp,manifest)
    bp=out/'antes.json'
    if not bp.exists():
        baseline=[];path=RAIZ/'data/processed/conversaciones.sqlite3';db=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) if path.exists() else None
        for qid,q in CASOS[:5]:
            row=db.execute('SELECT respuesta FROM turnos WHERE pregunta=? ORDER BY creado DESC LIMIT 1',(q,)).fetchone() if db else None
            baseline.append({'id':qid,'pregunta':q,'respuesta_guardada':json.loads(row[0]) if row else None,'origen':'historial exacto' if row else 'Solo descripción del alumno; no se repite baseline'})
        if db:db.close()
        guardar(bp,baseline)
    m=MotorLocal(preparar=False,conversaciones=Conversaciones(out/'conversaciones.sqlite3'));current={};capture=m.contexto.recuperar
    def recuperar(plan,*a,**kw):
        result=capture(plan,*a,**kw);guardar(out/(current['id']+'_recuperacion.json'),{'plan':plan.model_dump(mode='json'),'evidencias':result[0],'diagnostico':result[1]});return result
    m.contexto.recuperar=recuperar
    original=m.cliente.generar_local
    def generar(pregunta,evidencias,esquema):
        budget=m.cliente.presupuesto_contexto
        if re.search(r'(?i)compara|diferencias|causas y consecuencias|por un lado',pregunta):budget=max(budget,m.cliente.config_contexto['presupuesto_multiaspecto_caracteres'])
        passages,selection=seleccionar(pregunta,evidencias,budget);guardar(out/(current['id']+'_contexto.json'),{'pasajes':passages,'seleccion':selection})
        return original(pregunta,evidencias,esquema)
    m.cliente.generar_local=generar
    try:
        start=time.perf_counter();m.preparar();guardar(out/'preparacion.json',{'segundos':time.perf_counter()-start,'no_incluido_en_latencia_consultas':True})
        for qid,q in CASOS:
            current['id']=qid;path=out/(qid+'.json')
            if path.exists():continue
            cid=m.conversaciones.nueva()['conversacion_id'];r=m.preguntar(cid,str(uuid.uuid4()),q).model_dump(mode='json');guardar(path,{'id':qid,'respuesta':r})
            print(qid,r['estado'],r['metricas']['total_segundos'],'llamadas',r['metricas']['numero_llamadas'],'palabras',len(r['respuesta'].split()),flush=True)
    finally:m.cerrar()
    rows=[]
    for qid,q in CASOS:
        path=out/(qid+'.json')
        if not path.exists():continue
        r=json.loads(path.read_text(encoding='utf-8'))['respuesta'];rows.append({'id':qid,'pregunta':q,'estado_motor':r['estado'],'respuesta':r['respuesta'],'metricas':r['metricas'],'referencias':len(r['referencias']),'observaciones':len(r['evidencias_cuantitativas']),'calculos':len(r['calculos']),'limitaciones':r['limitaciones']})
    guardar(RAIZ/'docs/fase5a/resultados.json',{'manifest':manifest,'resultados':rows,'evaluacion':'Estados operativos, no notas; revisión asistida de fidelidad y completitud separada. No se han leído preguntas finales.'})

if __name__=='__main__':main()

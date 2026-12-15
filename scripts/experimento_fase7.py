"""Comparación local reanudable. Piloto 2 modelos × 3 preguntas; validación aparte.

El contexto se recupera automáticamente una vez y se comparte por pregunta para
aislar el generador. Nunca lee selecciones manuales ni el banco final.
"""
import argparse
import json
from time import perf_counter
from uuid import uuid4
from memoria_economica.evaluacion.referencias import RAIZ,guardar,sha
from memoria_economica.rag.recuperacion.buscador import Recuperador
from memoria_economica.rag.motor.fundamentado import ContextoFundamentado,MotorFundamentado
from memoria_economica.rag.motor.conversaciones import Conversaciones
from memoria_economica.llm.fundamentado import ClienteFundamentado
from memoria_economica.rag.motor.permisos import PoliticaPermisos
from memoria_economica.rag.motor.esquemas import Plan

OUT=RAIZ/'outputs/fase7'
PILOTO=[('P1','¿Qué factores contribuyeron a la Gran Depresión y qué políticas se adoptaron para combatirla?'),
        ('P2','¿Cómo cambió el sistema monetario internacional tras Bretton Woods?'),
        ('P3','¿Qué diferencias hubo entre las crisis del petróleo de 1973 y 1979?')]
VALIDACION=[('V1','Compara las crisis de 1929 y 2008: mecanismos financieros y respuestas de política económica.'),
            ('V2','¿Qué consecuencias tuvo la crisis financiera de 2008 sobre el desempleo español?'),
            ('V3','¿Qué vulnerabilidades financieras ayudan a entender la crisis asiática de 1997?'),
            ('V4','¿Qué relación tuvo la cooperación europea de pagos con la recuperación económica?')]
# Fuera del diseño de esta fase. Se ejecutan después de congelar el candidato.
GENERALIZACION=[('G1','¿Cómo afectaron las reparaciones de guerra a las finanzas y las relaciones internacionales europeas durante los años veinte?'),
               ('G2','¿Qué papel tuvieron las reformas y el comercio en la transformación económica de China?')]

def leer(p):return json.loads(p.read_text(encoding='utf-8-sig'))

def protocolo():
    OUT.mkdir(parents=True,exist_ok=True)
    obj={'base':'e0ae7c2','piloto':PILOTO,'validacion':VALIDACION,'generalizacion':GENERALIZACION,
         'max_generaciones_iniciales':12,'modelos':['qwen3.5:4b','qwen2.5:7b-instruct-q4_K_M'],
         'comparabilidad':'Contexto automático idéntico por pregunta y prompt/seed/parámetros iguales; cambia solo modelo. Sin evidencia manual ni reintentos.'}
    p=OUT/'protocolo.json'
    if p.exists():return
    guardar(p,obj)

def preparar():
    protocolo();r=Recuperador();ctx=ContextoFundamentado(r)
    try:
        for cid,q in PILOTO:
            path=OUT/'contextos'/(cid+'.json')
            if path.exists():continue
            evidence,diag=ctx.recuperar(Plan.model_construct(pregunta_resuelta=q))
            guardar(path,{'id':cid,'pregunta':q,'evidencias':evidence,'diagnostico':diag,'unidades':ctx.ultimo_pool})
            print(cid,len(evidence),[(e['evidencia_id'],e['referencia']['titulo'],e['referencia']['pagina_inicio']) for e in evidence],flush=True)
    finally:r.close()

def generar(modelo,etapa):
    protocolo();r=Recuperador();policy=PoliticaPermisos();config=leer(RAIZ/'config/historico_fundamentado.json');config['modelo']=modelo
    cli=ClienteFundamentado(r,policy,config);convos=Conversaciones(OUT/'conversaciones.sqlite3')
    m=MotorFundamentado(cliente=cli,recuperador=r,conversaciones=convos,preparar=False)
    m.contexto.politica=policy
    original_recuperar=m.contexto.recuperar
    code='q35' if modelo.startswith('qwen3.5') else 'q25'
    cases=PILOTO if etapa=='piloto' else VALIDACION+GENERALIZACION
    if etapa!='piloto':
        frozen=leer(OUT/'seleccion.json')
        if modelo!=frozen['modelo']:raise ValueError('Validar solo el modelo seleccionado')
        if any(sha(RAIZ/f)!=h for f,h in frozen['huellas'].items()):raise ValueError('Configuración alterada después de congelar')
    warmed=False
    try:
        for cid,question in cases:
            job=code+'_'+cid;path=OUT/'resultados'/(job+'.json')
            if path.exists():print('Conservado',job,flush=True);continue
            ledgerpath=OUT/'llamadas.json';ledger=leer(ledgerpath) if ledgerpath.exists() else []
            if any(x['job']==job for x in ledger):print('Reservado, no repetir',job,flush=True);continue
            if len(ledger)>=12:raise RuntimeError('Tope inicial de doce generaciones')
            contextpath=OUT/'contextos'/(cid+'.json')
            if not contextpath.exists():
                evidence,diag=original_recuperar(Plan.model_construct(pregunta_resuelta=question))
                guardar(contextpath,{'id':cid,'pregunta':question,'evidencias':evidence,'diagnostico':diag,'unidades':m.contexto.ultimo_pool})
            cached=leer(contextpath);m.contexto.recuperar=lambda plan,fuentes=(),c=cached:(c['evidencias'],c['diagnostico'])
            def antes(payload,sources):
                fresh=leer(ledgerpath) if ledgerpath.exists() else []
                if len(fresh)>=12 or any(x['job']==job for x in fresh):raise RuntimeError('Intento ya reservado o presupuesto agotado')
                guardar(OUT/'solicitudes'/(job+'.json'),{'payload':payload,'fuentes':sources,'sha_contexto':sha(contextpath)})
                guardar(ledgerpath,fresh+[{'job':job,'estado':'reservada','numero':len(fresh)+1}])
            def despues(raw):
                guardar(OUT/'salidas_originales'/(job+'.json'),raw)
                fresh=leer(ledgerpath)
                for item in fresh:
                    if item['job']==job:item['estado']='error' if 'error' in raw else 'recibida'
                guardar(ledgerpath,fresh)
            cli.antes_llamada=antes;cli.despues_llamada=despues
            if not warmed:cli.comprobar(precargar=True);warmed=True
            print('Inicio',job,flush=True);start=perf_counter();conversation=convos.nueva()['conversacion_id']
            try:result=m.preguntar(conversation,str(uuid4()),question).model_dump(mode='json');error=None
            except Exception as e:result=None;error=type(e).__name__
            record={'job':job,'pregunta':question,'modelo':modelo,'etapa':etapa,'resultado':result,'error':error,
                    'salida_original':cli.ultima_salida,'segundos':perf_counter()-start,'sha_contexto':sha(contextpath)}
            guardar(path,record);print('Fin',job,result['estado'] if result else error,round(record['segundos'],2),flush=True)
    finally:r.close();m.q.__exit__();m.catalogo.cerrar();cli.cerrar();convos.cerrar()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('accion',choices=['preparar','piloto35','piloto25','validar25','validar35']);a=p.parse_args()
    if a.accion=='preparar':preparar()
    else:generar('qwen3.5:4b' if a.accion.endswith('35') else 'qwen2.5:7b-instruct-q4_K_M','piloto' if a.accion.startswith('piloto') else 'validacion')

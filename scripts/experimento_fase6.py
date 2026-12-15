"""Experimento privado reanudable, máximo 12 chats, nunca banco final.

Las evidencias manuales se inyectan aquí exclusivamente en el brazo C.
No modifica el corpus, los índices ni las evaluaciones anteriores.
"""
import argparse
import json
from time import perf_counter
from uuid import uuid4
import httpx
from memoria_economica.evaluacion.referencias import RAIZ,guardar,sha
from memoria_economica.rag.recuperacion.buscador import Recuperador
from memoria_economica.rag.motor.conversaciones import Conversaciones
from memoria_economica.rag.motor.simple import MotorSimple,ContextoSimple,validar_contexto_local
from memoria_economica.rag.motor.local import MotorLocal
from memoria_economica.llm.ollama import ClienteOllama
from memoria_economica.llm.historico_simple import ClienteHistoricoSimple,inferir_stream

OUT=RAIZ/'outputs/fase6'

def leer(p):return json.loads(p.read_text(encoding='utf-8'))

class Registro:
    def __init__(self,job):self.job=job;self.path=OUT/'llamadas.json';self.raw=None
    def antes(self,payload,fuentes):
        ledger=leer(self.path) if self.path.exists() else []
        if any(x['job']==self.job for x in ledger):raise RuntimeError('Intento ya reservado: no repetir automáticamente')
        if len(ledger)>=12:raise RuntimeError('Presupuesto global de doce generaciones agotado')
        record={'job':self.job,'numero':len(ledger)+1,'payload':payload,'fuentes':fuentes}
        guardar(OUT/'solicitudes'/(self.job+'.json'),record)
        guardar(self.path,ledger+[{'job':self.job,'numero':len(ledger)+1,'estado':'reservada'}])
    def despues(self,record):
        self.raw=record;guardar(OUT/'salidas_originales'/(self.job+'.json'),record)
        ledger=leer(self.path)
        for r in ledger:
            if r['job']==self.job:r['estado']='error' if 'error' in record else 'recibida'
        guardar(self.path,ledger)

class MedirActual:
    """Mismo prompt/JSON de A; streaming solo para medir primer token y guardar raw."""
    def __init__(self,http,registro,r,p):self.http=http;self.reg=registro;self.r=r;self.p=p
    def get(self,*a,**k):return self.http.get(*a,**k)
    def post(self,url,**kwargs):
        if url!='/api/chat':return self.http.post(url,**kwargs)
        payload=kwargs['json']|{'stream':True}
        docs=json.loads(payload['messages'][1]['content'])['documentos'];sources={}
        # A ya reserva sus extractos en Contexto. Registrar los pasajes exactos
        # realmente enviados, sin sustituir sus etiquetas o reglas de selección.
        for d in docs:
            for pid,text in d['pasajes'].items():sources[pid]={'titulo':d['titulo'],'texto':text}
        self.reg.antes(payload,sources)
        try:raw,metrics,done=inferir_stream(self.http,payload)
        except Exception:
            self.reg.despues({'error':'inferencia_no_completada'});raise
        self.reg.despues({'texto':raw,'metricas':metrics,'fuentes':sources})
        return httpx.Response(200,json=done|{'message':{'role':'assistant','content':raw}},request=httpx.Request('POST','http://127.0.0.1:11434/api/chat'))
    def close(self):self.http.close()

def generar(brazo):
    protocol=leer(OUT/'protocolo_v1.json');cases=protocol['casos'];r=Recuperador()
    conversations=Conversaciones(OUT/'conversaciones.sqlite3')
    if brazo=='C':jobs=[(c,mode) for c in cases[:2] for mode in ('json','natural')]
    elif brazo=='A':jobs=[(c,'json') for c in cases[:2]]
    else:
        if not (OUT/'seleccion_congelada.json').exists():raise RuntimeError('Falta congelar la selección B')
        frozen=leer(OUT/'seleccion_congelada.json')
        if frozen['config']!=leer(RAIZ/'config/historico_simple.json'):raise RuntimeError('Configuración B alterada tras congelación')
        jobs=[(c,'natural') for c in cases]
    warm=False
    try:
        for case,mode in jobs:
            job=f"{brazo}_{case['id']}_{mode}";path=OUT/'resultados'/(job+'.json')
            if path.exists():print('Conservado',job,flush=True);continue
            if (OUT/'llamadas.json').exists() and any(x['job']==job for x in leer(OUT/'llamadas.json')):
                print('Reservado previamente; requiere revisión sin repetir',job,flush=True);continue
            reg=Registro(job);cli=ClienteOllama() if brazo=='A' else ClienteHistoricoSimple(r,None,modo=mode)
            cls=MotorLocal if brazo=='A' else MotorSimple
            m=cls(cliente=cli,recuperador=r,conversaciones=conversations,preparar=False)
            captured={}
            if brazo=='A':cli.http=MedirActual(cli.http,reg,r,m.contexto.politica)
            else:cli.politica=m.contexto.politica;cli.antes_llamada=reg.antes;cli.despues_llamada=reg.despues
            original=m.contexto.recuperar
            def recuperar(plan,fuentes=()):
                if brazo=='C':
                    rows=leer(OUT/'manual_v1'/(case['id']+'.json'))['evidencias'];m.contexto.locales=[]
                    validar_contexto_local([{'id':e['evidencia_id'],'texto':e['texto']} for e in rows],r,m.contexto.politica)
                    result=(rows,{'seleccion_manual_solo_diagnostica':True})
                else:result=original(plan,fuentes)
                captured['evidencias']=result[0];captured['diagnostico']=result[1]
                guardar(OUT/'contextos_finales'/(job+'.json'),captured)
                return result
            m.contexto.recuperar=recuperar
            if not warm:cli.comprobar(precargar=True);warm=True
            cid=conversations.nueva()['conversacion_id'];start=perf_counter();print('Inicio',job,flush=True)
            try:result=m.preguntar(cid,str(uuid4()),case['pregunta']).model_dump(mode='json');error=None
            except Exception as e:result=None;error=type(e).__name__
            record={'job':job,'caso':case,'brazo':brazo,'formato':mode,'resultado':result,'error':error,
                'segundos_pared':perf_counter()-start,'salida_original':reg.raw,'contexto':captured}
            guardar(path,record)
            print('Fin',job,'estado',result['estado'] if result else error,'s',round(record['segundos_pared'],2),flush=True)
            cli.cerrar()
    finally:r.__exit__(None,None,None);conversations.cerrar()

def ablacion():
    r=Recuperador();ctx=ContextoSimple(r);cases=leer(OUT/'protocolo_v1.json')['casos'][:4]
    try:
        for c in cases:
            path=OUT/'ablacion'/(c['id']+'.json')
            if path.exists():print('Conservado',c['id'],flush=True);continue
            print('Recuperación sin generación',c['id'],flush=True)
            units,timing=ctx.candidatos(c['pregunta']);reranked,cost=ctx.puntuar(c['pregunta'],units)
            variants=[]
            for rr in (False,True):
                for div in (False,True):
                    for budget in (1400,2400):
                        evidence=ctx.seleccionar(reranked if rr else units,presupuesto=budget,diversidad=div)
                        variants.append({'reranking':rr,'diversidad':div,'presupuesto':budget,'evidencias':evidence})
            guardar(path,{'caso':c,'candidatos':units,'reranked':reranked,'recuperacion':timing,'coste_reranking':cost,'variantes':variants})
            print('Guardado',c['id'],len(units),cost,flush=True)
    finally:r.__exit__(None,None,None)

def congelar():
    path=OUT/'seleccion_congelada.json'
    if path.exists():print('Configuración conservada; no se vuelve a ajustar.');return
    config=leer(RAIZ/'config/historico_simple.json')
    files=['src/memoria_economica/llm/historico_simple.py','src/memoria_economica/rag/motor/simple.py',
           'src/memoria_economica/rag/motor/validacion.py','config/permisos_contexto.json','indexes/e5/activo.json']
    guardar(path,{'config':config,'huellas':{f:sha(RAIZ/f) for f in files},
        'motivo':'Solo S1-S4: 2400 caracteres conserva diseño y cierre de Bretton Woods; 1400 pierde el cierre. Reranking aporta comparación laboral en S2 y causas/políticas en S3, pero degrada el desempleo de S4: no es una mejora universal. Diversidad suave no añade soporte claro y puede introducir otros periodos. Se fija reranking sí/diversidad no, sin excepciones por pregunta. H1/H2 no usados para seleccionar.'})
    print('Configuración B congelada antes de sus generaciones.')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('accion',choices=['C','A','B','ablacion','congelar']);args=parser.parse_args()
    if args.accion=='ablacion':ablacion()
    elif args.accion=='congelar':congelar()
    else:generar(args.accion)

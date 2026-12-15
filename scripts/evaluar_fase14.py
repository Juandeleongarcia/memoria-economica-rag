"""Doce generaciones: seis controles guardados y seis formulaciones nuevas."""
import hashlib
from time import perf_counter
from uuid import uuid4

from evaluar_fase13 import recuperar
from memoria_economica.rag.recuperacion.buscador import Recuperador
from memoria_economica.rag.recuperacion.explicativa import RAIZ,CorpusExplicativo,guardar,leer
from memoria_economica.rag.motor.local import MotorLocal
from memoria_economica.rag.motor.simple import validar_contexto_local
from memoria_economica.rag.motor.conversaciones import Conversaciones
from memoria_economica.llm.ollama import ClienteOllama

OUT=RAIZ/'outputs/fase14';DOC=RAIZ/'docs/fase14'
CONFIG={'version':2,'presupuesto_caracteres':3600,'presupuesto_multiaspecto_caracteres':3600,
        'preservar_fragmentos':True,'sintesis_ampliada':False,'criterio':'Conservar las evidencias recuperadas sin segunda compactación temática; dos afirmaciones máximas sin límite de palabras; contexto preservado.'}


def main():
    design=leer(DOC/'diseno.json');retrieval=leer(RAIZ/'docs/fase13/seleccion.json')
    files=['scripts/evaluar_fase14.py','src/memoria_economica/llm/ollama.py',
           'src/memoria_economica/rag/motor/pasajes.py','src/memoria_economica/rag/motor/local.py',
           'src/memoria_economica/rag/recuperacion/cobertura.py','docs/fase14/diseno.json']
    config={'contexto':CONFIG,'recuperacion':retrieval,'huellas':{f:hashlib.sha256((RAIZ/f).read_bytes()).hexdigest() for f in files},
            'modelo':'qwen3.5:4b','think':False,'num_ctx':4096,'num_predict':384,'max_generaciones':12}
    frozen=OUT/'configuracion_mixta.json'
    if frozen.exists() and leer(frozen)!=config:raise RuntimeError('No mezclar configuraciones ni repetir inferencias')
    guardar(frozen,config)
    r=Recuperador();r.preparar();c=CorpusExplicativo(r);cli=ClienteOllama(config_contexto=CONFIG)
    m=MotorLocal(recuperador=r,cliente=cli,conversaciones=Conversaciones(OUT/'conversaciones.sqlite3'),preparar=False)
    current={};ledgerpath=OUT/'reservas.json';old_generate=cli.generar_local;old_post=cli.http.post
    def generate(q,payload,schema):
        validar_contexto_local(payload,r,c.policy,reservar=True)
        result=old_generate(q,payload,schema)
        guardar(OUT/'borradores'/(current['id']+'.json'),result.model_dump())
        return result
    cli.generar_local=generate
    def post(url,*args,**kwargs):
        if url=='/api/chat':
            ledger=leer(ledgerpath) if ledgerpath.exists() else []
            if len(ledger)>=12 or any(x['id']==current['id'] for x in ledger):raise RuntimeError('Presupuesto agotado o reserva previa; no reintentar')
            guardar(ledgerpath,ledger+[{'id':current['id'],'estado':'reservada_antes_de_HTTP_local'}])
            guardar(OUT/'solicitudes'/(current['id']+'.json'),kwargs['json'])
        response=old_post(url,*args,**kwargs)
        if url=='/api/chat' and response.is_success:
            body=response.json();guardar(OUT/'brutas'/(current['id']+'.json'),{'texto_json':body.get('message',{}).get('content'),
                'metricas':{k:body.get(k) for k in ('prompt_eval_count','eval_count','done_reason','total_duration')}})
        return response
    cli.http.post=post
    def recover(plan,fuentes=()):
        if current['id'].startswith('T'):
            saved=leer(RAIZ/'outputs/fase13/evaluacion_contextos'/(current['id']+'_estable.json'))
            ev=saved['evidencias'];diag=saved['diagnostico']|{'reutilizado_sin_nueva_recuperacion':True}
        else:
            ev,diag=recuperar(plan.pregunta_resuelta,r,c,None,retrieval)
        m.contexto.locales=[]
        guardar(OUT/'contextos'/(current['id']+'.json'),{'caso':current['caso'],'evidencias':ev,'diagnostico':diag})
        return ev,diag
    m.contexto.recuperar=recover
    try:
        cli.comprobar(precargar=True)
        pendiente=next(c for c in design['nuevas_formulaciones'] if c['id']=='U6')
        for case in [dict(pendiente,id='R6',reintento_de='U6',motivo='Primera llamada al LLM tras corregir falso positivo de aclaración')]:
            current.update(id=case['id'],caso=case);target=OUT/'respuestas'/(case['id']+'.json')
            if target.exists() or (ledgerpath.exists() and any(x['id']==case['id'] for x in leer(ledgerpath))):continue
            start=perf_counter();cid=m.conversaciones.nueva()['conversacion_id'];print('Inicio',case['id'],flush=True)
            response=m.preguntar(cid,str(uuid4()),case['pregunta']).model_dump(mode='json')
            guardar(target,{'caso':case,'respuesta':response,'segundos':perf_counter()-start,
                            'recuperacion_reutilizada':case['id'].startswith('T'),'configuracion':'conservadora'})
            print('Fin',case['id'],response['estado'],round(perf_counter()-start,2),flush=True)
    finally:
        c.cerrar();m.cerrar()


if __name__=='__main__':main()

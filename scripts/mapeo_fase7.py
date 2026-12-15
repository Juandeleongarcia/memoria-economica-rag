"""Últimas seis llamadas iniciales y validación reducida condicional, reanudables."""
import argparse
import json
from uuid import uuid4
from time import perf_counter
import httpx
from memoria_economica.evaluacion.referencias import RAIZ,guardar,sha
from memoria_economica.rag.recuperacion.buscador import Recuperador
from memoria_economica.rag.motor.fundamentado import ContextoFundamentado,MotorFundamentado
from memoria_economica.rag.motor.esquemas import Plan
from memoria_economica.rag.motor.conversaciones import Conversaciones
from memoria_economica.llm.por_pasaje import ClientePorPasaje
from memoria_economica.rag.motor.permisos import PoliticaPermisos
from experimento_fase7 import PILOTO,GENERALIZACION

OUT=RAIZ/'outputs/fase7';MAP=OUT/'mapeo_r3'
PREGUNTAS=PILOTO[:2]
VALIDACION=[('V1','Compara las crisis de 1929 y 2008: mecanismos financieros y respuestas de política económica.'),*GENERALIZACION]

def leer(p):return json.loads(p.read_text(encoding='utf-8-sig'))

def preparar(validacion=False):
    MAP.mkdir(parents=True,exist_ok=True)
    config=leer(RAIZ/'config/historico_fundamentado.json');r=Recuperador();ctx=ContextoFundamentado(r,config=config)
    try:
        for cid,q in (VALIDACION if validacion else PREGUNTAS):
            path=MAP/'contextos'/(cid+'.json')
            if path.exists():continue
            evidence,diag=ctx.recuperar(Plan.model_construct(pregunta_resuelta=q))
            guardar(path,{'pregunta':q,'evidencias':evidence,'diagnostico':diag,'unidades':ctx.ultimo_pool,'config':config})
            print(cid,[(e['evidencia_id'],len(e['texto']),e['referencia']['titulo']) for e in evidence],flush=True)
    finally:r.close()

def generar(validacion=False):
    if validacion and not (MAP/'seleccion.json').exists():raise RuntimeError('Validación requiere mejora documentada y selección congelada')
    config=leer(RAIZ/'config/historico_fundamentado.json');r=Recuperador();p=PoliticaPermisos();cli=ClientePorPasaje(r,p,config)
    conversations=Conversaciones(MAP/'conversaciones.sqlite3');m=MotorFundamentado(cliente=cli,recuperador=r,conversaciones=conversations,preparar=False)
    if validacion:
        frozen=leer(MAP/'seleccion.json')
        if any(sha(RAIZ/f)!=h for f,h in frozen['huellas'].items()):raise RuntimeError('Código alterado después de congelar')
    ledgerpath=OUT/('llamadas_validacion.json' if validacion else 'llamadas.json');limit=9 if validacion else 12
    warmed=False
    try:
        for cid,q in (VALIDACION if validacion else PREGUNTAS):
            path=MAP/'resultados'/(cid+'.json')
            if path.exists():print('Conservado',cid,flush=True);continue
            context=leer(MAP/'contextos'/(cid+'.json'));m.contexto.recuperar=lambda plan,fuentes=(),c=context:(c['evidencias'],c['diagnostico'])
            current={}
            def antes(payload,sources):
                ledger=leer(ledgerpath) if ledgerpath.exists() else [];job='map_'+cid+'_'+next(iter(sources))
                if len(ledger)>=limit or any(x['job']==job for x in ledger):raise RuntimeError('Límite o parte ya reservada; no repetir')
                current['job']=job;guardar(MAP/'solicitudes'/(job+'.json'),{'payload':payload,'fuentes':sources})
                guardar(ledgerpath,ledger+[{'job':job,'estado':'reservada','numero':len(ledger)+1}])
            def despues(raw):
                guardar(MAP/'salidas_originales'/(current['job']+'.json'),raw);ledger=leer(ledgerpath)
                for x in ledger:
                    if x['job']==current['job']:x['estado']='error' if 'error' in raw else 'recibida'
                guardar(ledgerpath,ledger)
            cli.antes_llamada=antes;cli.despues_llamada=despues
            cli.leer_parte=lambda key:leer(MAP/'partes'/(key+'.json')) if (MAP/'partes'/(key+'.json')).exists() else None
            cli.guardar_parte=lambda key,record:guardar(MAP/'partes'/(key+'.json'),record)
            if not warmed:cli.comprobar(precargar=True);warmed=True
            print('Inicio mapeo',cid,flush=True);start=perf_counter();cidconversation=conversations.nueva()['conversacion_id']
            result=m.preguntar(cidconversation,str(uuid4()),q).model_dump(mode='json')
            guardar(path,{'id':cid,'pregunta':q,'resultado':result,'salida_original':cli.ultima_salida,'segundos':perf_counter()-start,'validacion':validacion})
            print('Fin mapeo',cid,result['estado'],round(perf_counter()-start,2),flush=True)
    finally:r.close();m.q.__exit__();m.catalogo.cerrar();conversations.cerrar();cli.cerrar()

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('accion',choices=['preparar','generar','preparar_validacion','validar']);args=parser.parse_args()
    if args.accion.startswith('preparar'):preparar(args.accion.endswith('validacion'))
    else:generar(args.accion=='validar')

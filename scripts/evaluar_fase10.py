"""Doce llamadas como máximo; C reutiliza B sin llamar otra vez al LLM."""
import sys,json,re
from time import perf_counter
from uuid import uuid4
from memoria_economica.evaluacion.referencias import RAIZ,guardar,sha
from memoria_economica.rag.recuperacion.explicativa import leer
from memoria_economica.rag.recuperacion.hibrida import recuperar
from memoria_economica.rag.motor.hibrido import respuesta_extractiva,conservar_literal
from memoria_economica.rag.motor.local import MotorLocal
from memoria_economica.llm.ollama import ClienteOllama
from memoria_economica.rag.recuperacion.modelo import memoria_proceso
from experimentar_fase9 import crear

OUT=RAIZ/'outputs/fase10'
CASES=[('D1','¿Cómo afectaron las reparaciones de guerra a las finanzas y las relaciones internacionales europeas durante los años veinte?'),
 ('D2','¿Qué factores contribuyeron a la Gran Depresión y qué políticas se adoptaron para combatirla?'),
 ('D3','Compara los mecanismos de reconstrucción económica de Alemania y Japón después de 1945.'),
 ('D4','Según el Banco Mundial, muestra el crecimiento del PIB real de España entre 2019 y 2023 y explica el impacto de la pandemia.'),
 ('N1','¿En qué se diferenciaron la liberalización económica de China y la de Rusia tras el fin de la planificación central?'),
 ('N2','¿Cómo se relacionaron el desarrollo de industrias intensivas en trabajo, las migraciones interiores y la reducción de la pobreza en China?')]

def main():
    OUT.mkdir(exist_ok=True)
    files=['src/memoria_economica/rag/motor/hibrido.py','src/memoria_economica/rag/recuperacion/hibrida.py','scripts/evaluar_fase10.py']
    config={'base':'c51813f','preguntas':CASES,'huellas':{f:sha(RAIZ/f) for f in files},'max_llamadas':12,'modelo':'qwen3.5:4b','thinking':False}
    path=OUT/'congelacion.json'
    if path.exists():
        old=leer(path)
        if old['huellas']!=config['huellas']:raise RuntimeError('No mezclar configuraciones')
    else:guardar(path,config)
    r,c,m,cli=crear();stable=m.contexto.recuperar;current={};ledgerpath=OUT/'llamadas.json';oldclient=ClienteOllama()
    def rec(plan,fuentes=()):
        start=perf_counter();base,d=stable(plan,fuentes)
        if current['mode']=='A':ev,diag=base,d
        else:ev,diag=recuperar(plan.pregunta_resuelta,base,c)
        current['ev']=ev;guardar(OUT/'contextos'/f"{current['key']}.json",{'evidencias':ev,'diagnostico':diag,'segundos':perf_counter()-start});return ev,diag
    def reserve(payload=None,sources=None):
        rows=leer(ledgerpath) if ledgerpath.exists() else []
        if len(rows)>=12 or any(x['id']==current['key'] for x in rows):raise RuntimeError('Límite o repetición')
        guardar(ledgerpath,rows+[{'id':current['key'],'estado':'reservada'}])
    original=oldclient.generar_local
    def oldgen(*args):reserve();return original(*args)
    oldclient.generar_local=oldgen;cli.antes_llamada=reserve
    cli.despues_llamada=lambda raw:guardar(OUT/'brutas'/f"{current['key']}.json",raw)
    m.contexto.recuperar=rec
    try:
        cli.comprobar(precargar=True)
        for identifier,q in CASES:
            for mode in ('A','B'):
                key=identifier+'_'+mode;current.update(key=key,mode=mode,ev=[]);p=OUT/'resultados'/f'{key}.json'
                if p.exists():continue
                if ledgerpath.exists() and any(x['id']==key for x in leer(ledgerpath)):print('Reservada: revisar',key,flush=True);continue
                m.cliente=oldclient if mode=='A' else cli;cid=m.conversaciones.nueva()['conversacion_id'];start=perf_counter();print('Inicio',key,flush=True)
                res=m.preguntar(cid,str(uuid4()),q)
                data={'id':key,'pregunta':q,'respuesta':res.model_dump(mode='json'),'total_segundos':perf_counter()-start,'memoria':memoria_proceso()}
                if mode=='B' and current['ev']:
                    kept=conservar_literal(res.respuesta,current['ev']);extracts=respuesta_extractiva(q,current['ev'],r,c.policy)
                    data['respuesta_C']=(('Explicación con respaldo literal:\n'+kept+'\n\n') if kept else '')+extracts
                    data['referencias_C']=current['ev'];data['limite_C']='Literalidad no certifica pertinencia ni completitud; no se publican paráfrasis cuya fidelidad semántica no se ha podido verificar.'
                guardar(p,data);print('Fin',key,res.estado,round(perf_counter()-start,2),flush=True)
                rows=leer(ledgerpath) if ledgerpath.exists() else []
                for x in rows:
                    if x['id']==key:x['estado']='terminada'
                guardar(ledgerpath,rows)
    finally:oldclient.cerrar();c.cerrar();m.cerrar()

if __name__=='__main__':main()

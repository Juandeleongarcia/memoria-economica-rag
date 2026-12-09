"""Ejecución real persistente, sin respuestas simuladas ni historial del usuario."""
import argparse
from collections import defaultdict,deque
from datetime import datetime,timezone
import json
from pathlib import Path
import time
from uuid import uuid4

from .referencias import RAIZ,banco,guardar,sha

SALIDA=RAIZ/'outputs/evaluacion_intensiva'

def fecha():return datetime.now(timezone.utc).isoformat()

def huella_motor():
    paths=[*sorted((RAIZ/'src/memoria_economica/rag').rglob('*.py')),*sorted((RAIZ/'src/memoria_economica/llm').rglob('*.py'))]
    paths += [RAIZ/'config'/n for n in ('conceptos_motor.json','alias_recuperacion.json','recuperacion.json','permisos_contexto.json','configuracion.toml')]
    paths += [RAIZ/'config'/n for n in ('entidades_revisadas.json','productores_revisados.json','ontologia_economica.json','recuperacion_avanzada.json','reranker.json') if (RAIZ/'config'/n).exists()]
    paths += [RAIZ/'config/referencias_revisadas.json',RAIZ/'indexes/e5/activo.json']
    return {p.relative_to(RAIZ).as_posix():sha(p) for p in paths}

def ordenar(casos):
    """Intercala categorías; los cuatro seguimientos permanecen en orden."""
    colas=defaultdict(deque)
    grupos=defaultdict(list)
    for c in casos:grupos[c['grupo']].append(c)
    for rows in grupos.values():colas[rows[0]['tipo']].append(sorted(rows,key=lambda c:c.get('turno',0)))
    prioridad=['fuera_ambito','ambigua','historica','cuantitativa','mixta','calculo','tabla_grafico','seguimiento','insuficiente','premisa_falsa']
    result=[]
    while any(colas.values()):
        for typ in prioridad:
            if colas[typ]:result.extend(colas[typ].popleft())
    return result

def ejecutar(args):
    from ..llm import ClienteGroq,cargar_configuracion_groq
    from ..llm.errores import ErrorRespuestaGroq
    from ..rag.motor.motor import MotorRAG
    from ..rag.motor.conversaciones import Conversaciones
    cases=ordenar(banco(args.particion));SALIDA.mkdir(parents=True,exist_ok=True)
    if getattr(args,'ids',None):
        if args.particion!='desarrollo':raise ValueError('La comparación seleccionada solo admite desarrollo')
        requested=set(args.ids)
        if requested-{c['id'] for c in cases}:raise ValueError('ID de desarrollo desconocido')
        # Incluir antecedentes de los seguimientos, nunca ejecutar un turno huérfano.
        groups={c['grupo']:max(x.get('turno',0) for x in cases if x['grupo']==c['grupo'] and x['id'] in requested) for c in cases if c['id'] in requested and c['tipo']=='seguimiento'}
        cases=[c for c in cases if c['id'] in requested or (c['grupo'] in groups and c.get('turno',0)<=groups[c['grupo']])]
    run=SALIDA/args.revision;run.mkdir(exist_ok=True)
    frozen=run/'motor_congelado.json';fingerprint=huella_motor()
    if frozen.exists():
        if json.loads(frozen.read_text(encoding='utf-8'))!=fingerprint:raise ValueError('Motor/configuración cambiados: utilizar otra revisión; no mezclar resultados.')
    else:guardar(frozen,fingerprint)
    if args.particion=='final':
        if not args.final_congelado:raise ValueError('La partición final requiere --final-congelado y no puede utilizarse para ajustar.')
        pendientes=[c['id'] for c in banco('desarrollo') if not (run/'resultados'/(c['id']+'.json')).exists()]
        if pendientes:raise ValueError('Desarrollo todavía incompleto; mantener final independiente sin ejecutarlo.')
    if not args.ejecutar:
        print(json.dumps({'modo':'solo_plan','casos':len(cases),'revision':args.revision,'modelo':'openai/gpt-oss-120b'}));return

    class ClienteMedido(ClienteGroq):
        def __init__(self):super().__init__(cargar_configuracion_groq());self.reales=[];self.limites=[]
        def generar(self,*a,**kw):
            try:r=super().generar(*a,**kw)
            except ErrorRespuestaGroq as e:
                if e.metricas:self.reales.append({'fecha_utc':fecha(),**e.metricas,'respuesta_rechazada':True})
                raise
            self.reales.append({'fecha_utc':fecha(),**r.metricas()});return r
        def _traducir_error(self,error):
            # Solo se extrae una categoría; jamás cuerpo, organización, request ni headers privados.
            traducido=super()._traducir_error(error)
            if getattr(error,'status_code',None)==429:
                body=getattr(error,'body',{});body=body.get('error',body) if isinstance(body,dict) else {}
                message=str(body.get('message','')).casefold() if isinstance(body,dict) else ''
                category=next((k for k,phrases in [('tpd',('tokens per day','(tpd)')),('rpd',('requests per day','(rpd)')),('tpm',('tokens per minute','(tpm)')),('rpm',('requests per minute','(rpm)'))] if any(p in message for p in phrases)),'remoto_no_especificado')
                self.limites.append({'fecha_utc':fecha(),'categoria':category,'http_status':429,'reintentar_segundos':getattr(traducido,'reintentar_en_segundos',None)})
            return traducido

    cliente=ClienteMedido();conversaciones=Conversaciones(run/'conversaciones.sqlite3')
    print('Preparando una instancia real aislada; no cambia el historial personal.',flush=True)
    motor=MotorRAG(cliente=cliente,conversaciones=conversaciones)
    from .checkpoints import instalar
    etapa_activa=instalar(motor,run/'etapas')
    traces=[];buscar=motor.recuperador.buscar
    def buscar_medido(*a,**kw):
        r=buscar(*a,**kw)
        traces.append({'consulta':r.get('consulta',a[0] if a else ''),'metodo':r.get('metodo','hibrida'),'tiempos_ms':r.get('tiempos_ms',{}),
            'diagnostico':r.get('diagnostico',{}),'filtros':{k:str(v) for k,v in vars(kw['filtros']).items()} if 'filtros' in kw else {},
            'resultados':[{'documento_id':str(f['documento_id']),'fragmento_id':str(f['fragmento_id']),
                'fuente_id':f['referencia']['fuente_id'],'pagina_inicio':f['referencia'].get('pagina_inicio'),
                'rangos':f.get('rangos'),'puntuacion_rrf':f.get('puntuacion_rrf')} for f in r.get('resultados',[])]})
        return r
    motor.recuperador.buscar=buscar_medido
    completed=0;skips=[];paused=False
    try:
        for case in cases:
            etapa_activa['id']=case['id']
            target=run/'resultados'/(case['id']+'.json')
            if target.exists():continue
            ref=SALIDA/'referencias'/(case['id']+'.json')
            if not ref.exists() or json.loads(ref.read_text(encoding='utf-8')).get('estado')!='preparado':skips.append(case['id']);continue
            oracle=json.loads(ref.read_text(encoding='utf-8'))
            p=run/'solicitudes'/(case['id']+'.json')
            if p.exists():request=json.loads(p.read_text(encoding='utf-8'))
            else:
                group_path=run/'grupos'/(case['grupo']+'.json')
                if group_path.exists():group=json.loads(group_path.read_text(encoding='utf-8'))
                else:
                    group={'conversacion_id':motor.conversaciones.nueva()['conversacion_id']};guardar(group_path,group)
                request={**group,'solicitud_id':str(uuid4()),'pregunta':case['pregunta']};guardar(p,request)
            if not motor.conversaciones.existe(request['conversacion_id']):
                raise ValueError('La conversación de evaluación pendiente ya no está disponible; no repetir automáticamente.')
            attempts=run/'intentos'/case['id'];attempts.mkdir(parents=True,exist_ok=True)
            start=time.perf_counter();waited=0.;attempt=0
            while True:
                attempt+=1;traces.clear();n_calls=len(cliente.reales);n_limits=len(cliente.limites)
                response=motor.preguntar(request['conversacion_id'],request['solicitud_id'],case['pregunta']).model_dump(mode='json')
                trace=list(traces);calls=cliente.reales[n_calls:];limits=cliente.limites[n_limits:]
                result={'id':case['id'],'revision':args.revision,'particion':args.particion,'fecha_utc':fecha(),
                  'pregunta':case['pregunta'],'tipo':case['tipo'],'dificultad':case['dificultad'],'respuesta':response,
                  'referencia_previa_sha256':sha(ref),'recuperaciones':trace,'llamadas_reales':calls,'limites_remotos':limits,
                  'espera_acumulada_segundos':round(waited,3),'latencia_pared_con_esperas':round(time.perf_counter()-start,3),
                  'revision_humana':'pendiente; el mismo LLM no es evaluador independiente'}
                guardar(attempts/(fecha().replace(':','-')+'.json'),result)
                for call in calls:
                    with (run/'llamadas.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps({'id':case['id'],**call},ensure_ascii=False)+'\n');f.flush()
                if response['estado']!='limite_uso':
                    guardar(target,result);completed+=1;print(case['id'],case['tipo'],response['estado'],sum(x['tokens_total'] for x in calls),'tokens nuevos',flush=True);break
                delay=max(1.,float(response.get('reintentar_en_segundos') or 61.))+1
                daily=any(x['categoria'] in ('tpd','rpd') for x in limits)
                guardar(run/'continuacion.json',{'fecha_utc':fecha(),'siguiente':case['id'],'motivo':'cuota_diaria' if daily else 'limite_uso',
                  'espera_solicitada_segundos':delay,'limites':limits,'solicitud_persistida':str(p.relative_to(RAIZ)),
                  'terminadas_esta_ejecucion':completed,'no_repetir_completadas':True})
                if daily or delay>args.max_espera or waited+delay>240:
                    paused=True;print('PAUSA',case['id'],'cuota diaria' if daily else 'espera fuera de ventana; punto persistido',flush=True);break
                print('ESPERA',case['id'],round(delay,1),'s; mismo UUID, sin repetir etapas válidas.',flush=True)
                until=time.monotonic()+delay
                while time.monotonic()<until:time.sleep(min(1,max(0,until-time.monotonic())))
                waited+=delay
            if paused:break
        guardar(run/'estado_ejecucion.json',{'fecha_utc':fecha(),'particion':args.particion,'terminadas_esta_ejecucion':completed,
            'pausa_por_cuota':paused,'referencias_pendientes':skips,'total_resultados':len(list((run/'resultados').glob('*.json'))),
            'completo':all((run/'resultados'/(c['id']+'.json')).exists() for c in cases)})
    finally:motor.cerrar()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--ejecutar',action='store_true');p.add_argument('--revision',default='baseline_v1');p.add_argument('--particion',choices=['desarrollo','final'],default='desarrollo');p.add_argument('--final-congelado',action='store_true');p.add_argument('--max-espera',type=float,default=90);p.add_argument('--ids',nargs='+',help='Comparación reducida de desarrollo con antecedentes necesarios')
    a=p.parse_args()
    if not a.revision.replace('_','').isalnum():raise ValueError('Nombre de revisión no válido')
    ejecutar(a)

if __name__=='__main__':main()

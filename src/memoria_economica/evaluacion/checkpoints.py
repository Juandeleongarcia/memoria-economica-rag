"""Etapas privadas persistentes para evaluación interrumpida; no guarda credenciales.

El motor vuelve a comprobar identidad, permiso, literalidad y hash del payload
antes de reutilizar cada etapa, también tras arrancar otro proceso.
"""
import json
from time import monotonic
from ..llm.cliente import ResultadoGroq
from ..rag.motor.esquemas import Plan,Borrador,Revision
from .referencias import guardar

ESQUEMAS={c.__name__:c for c in (Plan,Borrador,Revision)}


def instalar(motor,directorio):
    original=motor._llamar
    active={'id':None}

    def llamar(etapa,payload,instrucciones,esquema,metricas):
        qid=active['id']
        if qid is None:return original(etapa,payload,instrucciones,esquema,metricas)
        path=directorio/qid/(etapa+'.json')
        pending=motor._pendientes.setdefault(motor._solicitud,{'hora':monotonic(),'etapas':{},'reparada':False})
        if etapa not in pending['etapas'] and path.exists():
            saved=json.loads(path.read_text(encoding='utf-8'))
            if saved['version']!=1 or saved['esquema']!=esquema.__name__:raise ValueError('Checkpoint de etapa incompatible')
            value=ESQUEMAS[saved['esquema']].model_validate(saved['datos'])
            pending['etapas'][etapa]=(saved['huella'],ResultadoGroq(datos=value,texto='',**saved['resultado']))
            pending['reparada']=saved['reparada']
        data=original(etapa,payload,instrucciones,esquema,metricas)
        fingerprint,result=motor._pendientes[motor._solicitud]['etapas'][etapa]
        guardar(path,{'version':1,'huella':fingerprint,'esquema':esquema.__name__,'datos':result.datos.model_dump(),
            'reparada':motor._pendientes[motor._solicitud]['reparada'],
            'resultado':{k:getattr(result,k) for k in ('modelo','segundos','tokens_entrada','tokens_salida','tokens_total','cuotas','tokens_entrada_cache')}})
        return data
    motor._llamar=llamar
    return active

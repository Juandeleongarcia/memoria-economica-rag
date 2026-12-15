"""Ocho consultas adicionales congeladas; no se repiten ni se usa el banco final."""
import json,re
from time import perf_counter
from uuid import uuid4
from experimentar_fase9 import crear,PROMPT
from memoria_economica.evaluacion.referencias import RAIZ,guardar,sha
from memoria_economica.rag.recuperacion.explicativa import leer,DIR

OUT=RAIZ/'outputs/fase9'

def main():
    plan=leer(RAIZ/'config/validacion_fase9.json')
    frozenpath=OUT/'configuracion_validacion.json'
    config={'preguntas_sha256':sha(RAIZ/'config/validacion_fase9.json'),'modelo':'qwen3.5:4b','thinking':False,
        'estrategia':'Corpus explicativo automático B; contexto estable si el intervalo pedido acaba después de la fecha de publicación máxima conocida de la ampliación. La fecha no prueba cobertura temática.',
        'huellas':{f:sha(RAIZ/f) for f in ('scripts/validar_fase9.py','scripts/experimentar_fase9.py','src/memoria_economica/rag/recuperacion/explicativa.py')}}
    if frozenpath.exists():
        if leer(frozenpath)!=config:raise RuntimeError('No mezclar configuraciones')
    else:guardar(frozenpath,config)
    r,c,m,cli=crear();original=m.contexto.recuperar;current={};ledgerpath=OUT/'llamadas_validacion.json'
    maxpub=max(int(d['fecha_publicacion']) for d in leer(DIR/'documentos.json') if d['fecha_publicacion'])
    def recuperar(p,fuentes=()):
        years=list(map(int,re.findall(r'\b(?:19|20)\d{2}\b',p.pregunta_resuelta)))
        start=perf_counter()
        if years and max(years)>maxpub:ev,diag=original(p,fuentes);diag['fallback']='Corpus principal: publicaciones complementarias anteriores al final del intervalo pedido.'
        else:ev,diag=c.buscar(p.pregunta_resuelta)
        guardar(OUT/'contextos_validacion'/f"{current['id']}.json",{'evidencias':ev,'diagnostico':diag,'segundos':perf_counter()-start})
        return ev,diag
    def antes(payload,sources):
        ledger=leer(ledgerpath) if ledgerpath.exists() else []
        if len(ledger)>=8 or any(x['id']==current['id'] for x in ledger):raise RuntimeError('No repetir consulta')
        guardar(OUT/'solicitudes_validacion'/f"{current['id']}.json",payload);guardar(ledgerpath,ledger+[{'id':current['id'],'estado':'reservada'}])
    def despues(raw):
        guardar(OUT/'brutas_validacion'/f"{current['id']}.json",raw);ledger=leer(ledgerpath)
        for x in ledger:
            if x['id']==current['id']:x['estado']='error' if 'error' in raw else 'recibida'
        guardar(ledgerpath,ledger)
    m.contexto.recuperar=recuperar;cli.antes_llamada=antes;cli.despues_llamada=despues
    try:
        cli.comprobar(precargar=True)
        for case in plan['preguntas']:
            current['id']=case['id'];path=OUT/'validacion'/f"{case['id']}.json"
            if path.exists():continue
            if ledgerpath.exists() and any(x['id']==case['id'] for x in leer(ledgerpath)):print('Reservada: revisar',case['id'],flush=True);continue
            cli.ultima_salida=None;cid=m.conversaciones.nueva()['conversacion_id'];start=perf_counter();print('Inicio',case['id'],flush=True)
            res=m.preguntar(cid,str(uuid4()),case['pregunta']).model_dump(mode='json')
            guardar(path,{'caso':case,'respuesta':res,'bruta':cli.ultima_salida,'segundos':perf_counter()-start})
            print('Fin',case['id'],res['estado'],round(perf_counter()-start,2),flush=True)
    finally:c.cerrar();m.cerrar()

if __name__=='__main__':main()

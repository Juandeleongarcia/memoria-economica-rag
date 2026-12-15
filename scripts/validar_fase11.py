"""Tres preguntas nuevas; recuperación automática, máximo seis llamadas por pasaje."""
from uuid import uuid4
from time import perf_counter
from collections import Counter
from memoria_economica.evaluacion.referencias import RAIZ,guardar,sha
from memoria_economica.rag.recuperacion.explicativa import leer
from memoria_economica.llm.por_pasaje import ClientePorPasaje
from experimentar_fase9 import crear
from pasajes_fase11 import PROMPT

OUT=RAIZ/'outputs/fase11'
CASES=[('A1','¿Qué relación hubo entre la reforma agraria y la limitación del poder de los zaibatsu durante la ocupación de Japón?'),
 ('A2','¿Cómo se diferenciaban los instrumentos de ayuda del Plan Marshall y el Plan Dawes?'),
 ('A3','Según el Banco Mundial, compara el crecimiento del PIB real de España y Francia en 2020 y explica cómo afectó la pandemia a ambas economías.')]
def main():
 config={'preguntas':CASES,'prompt':PROMPT,'thinking':False,'max_pasajes':2,'huellas':{f:sha(RAIZ/f) for f in ('scripts/validar_fase11.py','src/memoria_economica/llm/por_pasaje.py','scripts/pasajes_fase11.py')}}
 freeze=OUT/'congelacion_automatica.json'
 if freeze.exists() and leer(freeze)['huellas']!=config['huellas']:raise RuntimeError('No mezclar configuraciones')
 guardar(freeze,config);r,c,m,old=crear();cli=ClientePorPasaje(r,c.policy,{'modelo':'qwen3.5:4b','num_ctx':4096,'num_thread':8});cli.instruccion=PROMPT;m.cliente=cli;original=m.contexto.recuperar;current={};ledgerpath=OUT/'reservas_automaticas.json'
 def rec(plan,fuentes=()):
  base,diag=original(plan,fuentes);extra,d=c.buscar(plan.pregunta_resuelta);ev=base+extra
  pool=[{'fragmento_id':e['evidencia_id'],'texto':e['texto'],'referencia':e['referencia'],'e':e} for e in ev]
  ranked,_=c.reranker.puntuar(plan.pregunta_resuelta,pool);selected=[];books=Counter()
  for row in ranked:
   e=row['e'];ref=e['referencia'];n=len(e['texto'])
   if any(e['texto'] in s['texto'] or s['texto'] in e['texto'] for s in selected):continue
   if books[ref['archivo_sha256']]+n>e['permiso']['max_caracteres_por_consulta']:continue
   selected.append(e);books[ref['archivo_sha256']]+=n
   if len(selected)==2:break
  guardar(OUT/'contextos_automaticos'/f"{current['id']}.json",{'evidencias':selected,'base':diag,'complemento':d});return selected,{'max_pasajes':2,'seleccion':'reranking local de candidatos principales y complementarios'}
 def before(payload,sources):
  ledger=leer(ledgerpath) if ledgerpath.exists() else []
  if len(ledger)>=6:raise RuntimeError('Máximo seis inferencias automáticas')
  current['numero']=len(ledger)+1;guardar(ledgerpath,ledger+[{'pregunta':current['id'],'numero':current['numero'],'estado':'reservada'}])
 cli.antes_llamada=before;cli.despues_llamada=lambda raw:guardar(OUT/'brutas_automaticas'/f"{current['numero']}.json",raw);m.contexto.recuperar=rec
 try:
  cli.comprobar(precargar=True)
  for identifier,q in CASES:
   current['id']=identifier;p=OUT/'automaticas'/f'{identifier}.json'
   if p.exists():continue
   if ledgerpath.exists() and any(x['pregunta']==identifier for x in leer(ledgerpath)):continue
   print('Inicio',identifier,flush=True);cid=m.conversaciones.nueva()['conversacion_id'];start=perf_counter();res=m.preguntar(cid,str(uuid4()),q).model_dump(mode='json');guardar(p,{'pregunta':q,'respuesta':res,'original':cli.ultima_salida,'segundos':perf_counter()-start});print('Fin',identifier,res['estado'],round(perf_counter()-start,2),flush=True)
 finally:old.cerrar();c.cerrar();m.cerrar()
if __name__=='__main__':main()

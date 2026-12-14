"""Evaluación dirigida con checkpoints y presupuesto global de ocho generaciones."""
import argparse
import json
import time
import uuid
from memoria_economica.evaluacion.referencias import RAIZ, banco, guardar, sha
from memoria_economica.rag.motor.local import MotorLocal
from memoria_economica.rag.motor.conversaciones import Conversaciones

PRIORITARIAS = [
 ('T1', '¿Qué consecuencias económicas tuvo la Primera Guerra Mundial para Europa?'),
 ('T2', '¿Qué factores contribuyeron a la Gran Depresión y qué políticas se adoptaron para combatirla?'),
 ('T3', '¿Cómo cambió el sistema monetario internacional tras Bretton Woods?'),
 ('T4', '¿Qué diferencias existen entre las crisis de 1929 y 2008?'),
 ('T5', '¿Qué diferencias hubo entre las crisis del petróleo de 1973 y 1979?'),
 ('T6', '¿Qué papel desempeñaron el comercio y la inversión en las reformas económicas de China?'),
 ('T7', '¿Qué relación se ha documentado entre integración regional y desarrollo industrial africano?'),
 ('T8', '¿Qué consecuencias tuvo la crisis financiera de 2008 sobre el desempleo español?'),
 ('T9', '¿Cómo evolucionó la economía española durante el franquismo?'),
]
ANOTADAS = ['Q0001','Q0007','Q0013','Q0017','Q0030','Q0038','Q0047','Q0058','Q0066','Q0073','Q0081','Q0062','Q0107']
# Se fijan antes del ajuste y no se ejecutan en recuperación de desarrollo.
RESERVADAS_DESARROLLO = ['Q0004', 'Q0068']
CODIGO = ['src/memoria_economica/rag/recuperacion/avanzada.py',
          'src/memoria_economica/rag/motor/contexto.py', 'src/memoria_economica/rag/motor/pasajes.py',
          'src/memoria_economica/rag/motor/local.py', 'src/memoria_economica/llm/ollama.py',
          'src/memoria_economica/rag/motor/esquemas.py','src/memoria_economica/rag/motor/periodos.py',
          'src/memoria_economica/rag/recuperacion/calidad.py',
          'config/contexto_local.json', 'config/recuperacion_avanzada.json', 'config/ontologia_economica.json',
          'config/modelo_e5.json', 'config/permisos_contexto.json', 'indexes/e5/activo.json']


def manifiesto():
    paths = [RAIZ/p for p in CODIGO]
    extra = RAIZ/'src/memoria_economica/rag/recuperacion/cobertura.py'
    if extra.exists(): paths.append(extra)
    return {'modelo': 'qwen3.5:4b', 'base': '8a388fc', 'hashes': {p.relative_to(RAIZ).as_posix():sha(p) for p in paths},
            'no_banco_final': True, 'reservadas_desarrollo': RESERVADAS_DESARROLLO}


def congelar(out, manifest):
    out.mkdir(parents=True, exist_ok=True)
    p = out/'manifest.json'
    if p.exists() and json.loads(p.read_text(encoding='utf-8')) != manifest:
        raise ValueError('Configuración distinta: no mezclar ejecuciones')
    guardar(p, manifest)


def recuperacion(revision):
    from memoria_economica.rag.motor.pasajes import seleccionar
    cases = {q['id']:q for q in banco('desarrollo')}
    golds = json.loads((RAIZ/'evaluacion/qrels_desarrollo.json').read_text(encoding='utf-8'))['preguntas']
    queries = PRIORITARIAS + [(qid,cases[qid]['pregunta']) for qid in ANOTADAS]
    out = RAIZ/'outputs/fase5c'/revision/'recuperacion'
    manifest = manifiesto() | {'casos':[list(x) for x in queries], 'generaciones':0}
    congelar(out, manifest)
    if all((out/(qid+'.json')).exists() for qid,_ in queries):
        print('Recuperación ya completa; resultados conservados.', flush=True); return
    m = MotorLocal(preparar=False, conversaciones=Conversaciones(out/'conversaciones.sqlite3'))
    current = [None]
    original = m.recuperador.buscar_avanzado
    def capturar(*a, **kw):
        result = original(*a, **kw)
        guardar(out/(current[0]+'_ranking.json'), result)
        return result
    m.recuperador.buscar_avanzado = capturar
    try:
        start = time.perf_counter();m.recuperador.preparar()
        guardar(out/'preparacion.json', {'segundos':time.perf_counter()-start})
        for qid, question in queries:
            p = out/(qid+'.json')
            if p.exists():continue
            current[0] = qid
            plan = m.interpretar_local(question)
            start = time.perf_counter()
            evidence, diag = m.contexto.recuperar(plan)
            budget = m.cliente.config_contexto['presupuesto_multiaspecto_caracteres'] if 'diferenc' in question.lower() else m.cliente.presupuesto_contexto
            passages, selection = seleccionar(question,[{'id':e['evidencia_id'],'texto':e['texto'],'titulo':e['referencia']['titulo']} for e in evidence],budget)
            gold = golds.get(qid)
            known = set(gold['fragmentos_con_ancla']) if gold else set()
            retrieved = json.loads((out/(qid+'_ranking.json')).read_text(encoding='utf-8'))['resultados']
            record = {'id':qid,'pregunta':question,'evidencias':evidence,'pasajes':passages,
                'seleccion':selection,'diagnostico':diag,'segundos':time.perf_counter()-start,
                'ancla_ranking16':bool(known & {str(r['fragmento_id']) for r in retrieved}) if known else None,
                'ancla_contexto':bool(known & {str(e['fragmento_id']) for e in evidence}) if known else None}
            guardar(p, record)
            print(qid,'evidencias',len(evidence),'ancla',record['ancla_contexto'],'s',round(record['segundos'],3),flush=True)
    finally:m.cerrar()


def generar(revision,max_casos=8):
    cases = {q['id']:q for q in banco('desarrollo')}
    queries = [x for x in PRIORITARIAS if x[0] in ['T2','T3','T4','T5','T7','T8']]
    queries += [(qid, cases[qid]['pregunta']) for qid in RESERVADAS_DESARROLLO]
    out = RAIZ/'outputs/fase5c'/revision/'generacion'
    congelar(out, manifiesto()|{'casos':[list(x) for x in queries],'max_generaciones_fase':8})
    if all((out/(qid+'.json')).exists() for qid,_ in queries):
        print('Generaciones completas; no se repiten.',flush=True);return
    ledger_path = RAIZ/'outputs/fase5c/intentos_generativos.json'
    ledger = json.loads(ledger_path.read_text(encoding='utf-8')) if ledger_path.exists() else []
    if all((out/(qid+'.json')).exists() or any(x['id']==qid for x in ledger) for qid,_ in queries):
        print('Todos los casos ya tienen resultado o intento reservado; no se carga el modelo ni se repiten.',flush=True);return
    m = MotorLocal(preparar=False, conversaciones=Conversaciones(out/'conversaciones.sqlite3'))
    current = [None]
    try:
        start = time.perf_counter();m.preparar();guardar(out/'precarga.json',{'segundos':time.perf_counter()-start})
        original_retrieve = m.contexto.recuperar
        def capture(plan,*a,**kw):
            result = original_retrieve(plan,*a,**kw)
            guardar(out/(current[0]+'_contexto.json'),{'evidencias':result[0],'diagnostico':result[1]})
            return result
        m.contexto.recuperar = capture
        original_generate = m.cliente.generar_local
        def limitada(*a,**kw):
            if len(ledger)>=8:raise RuntimeError('Ocho generaciones reservadas; no se repiten intentos interrumpidos')
            ledger.append({'id':current[0],'revision':revision,'estado':'iniciada'})
            guardar(ledger_path,ledger)
            result = original_generate(*a,**kw)
            guardar(out/(current[0]+'_borrador.json'),result.model_dump(mode='json'))
            guardar(out/(current[0]+'_pasajes.json'),getattr(m.cliente,'ultimos_pasajes',{}))
            ledger[-1]['estado']='completada';guardar(ledger_path,ledger)
            return result
        m.cliente.generar_local = limitada
        for qid,question in queries[:max_casos]:
            path = out/(qid+'.json')
            if path.exists():continue
            if any(x['id']==qid for x in ledger):
                print(qid,'procesado en otra revisión o intento reservado; se conserva allí, no se repite.',flush=True);continue
            current[0]=qid
            cid=m.conversaciones.nueva()['conversacion_id']
            response=m.preguntar(cid,str(uuid.uuid4()),question).model_dump(mode='json')
            guardar(path,response)
            print(qid,response['estado'],response['metricas']['total_segundos'],flush=True)
    finally:m.cerrar()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fase',choices=['recuperacion','generar'],required=True)
    p.add_argument('--revision',required=True)
    p.add_argument('--max-casos',type=int,choices=range(1,9),default=8)
    a=p.parse_args()
    if a.fase=='recuperacion':recuperacion(a.revision)
    else:generar(a.revision,a.max_casos)

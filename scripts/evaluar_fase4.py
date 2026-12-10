"""Evaluación reducida reanudable, sin banco final, Groq ni juez generativo."""
import argparse,json,time,uuid
from collections import defaultdict
from memoria_economica.evaluacion.referencias import RAIZ,banco,guardar,sha
from memoria_economica.evaluacion.metricas import relevancia,distribucion

PUBLICAS=[
 ('P1','historica','¿Qué factores contribuyeron a la Gran Depresión y qué políticas se adoptaron para combatirla?'),
 ('P2','historica','¿Cómo cambió el sistema monetario internacional tras Bretton Woods?'),
 ('P3','comparacion_historica','¿Qué diferencias existen entre las crisis de 1929 y 2008?'),
 ('P4','numerica','¿Cómo evolucionó el desempleo en España entre 2008 y 2015?'),
 ('P5','historica','¿Qué relación existió entre las crisis del petróleo y la inflación de los años setenta?'),
 ('P6','periodo_indefinido','¿Cómo evolucionó el PIB real de España durante la pandemia y la recuperación posterior?'),
 ('P7','region_indefinida','¿Cómo evolucionó el crecimiento del PIB real mundial entre 2019 y 2023 y cómo se comparó con el de Europa y Asia?'),
 ('P8','comparacion_geografica','¿Cómo evolucionó el PIB real por habitante de España frente al de la zona euro entre 2000 y 2023?'),
 ('V1','numerica','¿Cómo evolucionó el PIB real de Italia entre 2019 y 2023?'),
 ('V2','comparacion_geografica','Compara el crecimiento del PIB real del mundo, Asia oriental y Pacífico y Europa y Asia central entre 2019 y 2023.'),
 ('V3','calculo','Calcula la variación en puntos porcentuales del desempleo de Francia entre 2010 y 2015.'),
 ('V4','mixta','Muestra el PIB real de España entre 2019 y 2023 y explica el contexto de la pandemia.'),
 ('V5','historica','¿Qué cambios económicos impulsó el Plan de Estabilización de 1959 en España?'),
 ('V6','historica','¿Qué papel desempeñaron el comercio y la inversión en las reformas económicas de China?'),
 ('V7','discrepancias','¿Por qué pueden diferir las cifras de comercio internacional entre fuentes estadísticas?'),
 ('V8','insuficiente','¿Qué tasa de desempleo observada tuvo España en 2040?'),
]

def congelar(out,datos):
    out.mkdir(parents=True,exist_ok=True);p=out/'manifest.json'
    if p.exists() and json.loads(p.read_text(encoding='utf-8'))!=datos:raise ValueError('Configuración distinta: usar otra revisión, sin mezclar resultados')
    guardar(p,datos)

def manifiesto():
    return {'modelo':'qwen3.5:4b','indice':sha(RAIZ/'indexes/e5/activo.json'),
        'codigo':{p.relative_to(RAIZ).as_posix():sha(p) for p in (RAIZ/'src/memoria_economica').rglob('*.py')},
        'permisos':sha(RAIZ/'config/permisos_contexto.json'),'config':sha(RAIZ/'config/recuperacion_avanzada.json'),
        'configuraciones':{name:sha(RAIZ/'config'/name) for name in ['recuperacion.json','recuperacion_avanzada.json','ontologia_economica.json','alias_recuperacion.json','conceptos_motor.json','entidades_revisadas.json','contexto_local.json','reranker.json']},
        'final_reservado':'No se carga ni ejecuta; solo desarrollo y aceptación pública.'}

def recuperacion(revision):
    from memoria_economica.rag.recuperacion.buscador import Recuperador,Filtros
    from memoria_economica.rag.motor.permisos import PoliticaPermisos
    from memoria_economica.rag.recuperacion.modelo import memoria_proceso
    out=RAIZ/'outputs/fase4'/revision/'recuperacion'
    labels=json.loads((RAIZ/'evaluacion/qrels_desarrollo.json').read_text(encoding='utf-8'))['preguntas'];ids=list(labels)[::3]
    additions=json.loads((RAIZ/'evaluacion/qrels_fase4_ampliados.json').read_text(encoding='utf-8'))['adiciones']
    cases={c['id']:c for c in banco('desarrollo')};manifest=manifiesto()|{'ids':ids,'qrels_sha256':sha(RAIZ/'evaluacion/qrels_desarrollo.json'),'qrels_ampliados_sha256':sha(RAIZ/'evaluacion/qrels_fase4_ampliados.json'),'k':8}
    congelar(out,manifest);p=PoliticaPermisos();f=Filtros(documentos_excluidos=tuple(d['documento_id'] for d in p.documentos.values() if not d['recuperacion_textual']))
    with Recuperador() as r:
        r.preparar()
        for qid in ids:
            for name in ('semantica','lexica','hibrida','avanzada'):
                path=out/f'{qid}_{name}.json'
                if path.exists():continue
                response=r.buscar_avanzado(cases[qid]['pregunta'],top_k=8,filtros=f) if name=='avanzada' else r.buscar(cases[qid]['pregunta'],metodo=name,top_k=8,filtros=f)
                rows=response['resultados'];gold=labels[qid]
                record={'id':qid,'metodo':name,'metricas':relevancia([str(x['documento_id']) for x in rows],gold['qrels_documentos_positivos_conocidos']),
                    'documento_correcto':any(str(x['documento_id']) in gold['qrels_documentos_positivos_conocidos'] for x in rows),
                    'ancla':bool(set(gold['fragmentos_con_ancla'])&{str(x['fragmento_id']) for x in rows}),
                    'tiempos':response['tiempos_ms'],'memoria':memoria_proceso(),'resultados':rows}
                extra=[x for x in additions if x['pregunta_id']==qid]
                positives=set(gold['qrels_documentos_positivos_conocidos'])|{x['documento_id'] for x in extra}
                anchors=set(gold['fragmentos_con_ancla'])|{x['fragmento_id'] for x in extra}
                record['metricas_ampliadas']=relevancia([str(x['documento_id']) for x in rows],positives)
                record['ancla_ampliada']=bool(anchors&{str(x['fragmento_id']) for x in rows})
                guardar(path,record);print(qid,name,record['metricas'],record['ancla'],flush=True)
    groups=defaultdict(list)
    for path in out.glob('Q*.json'):
        j=json.loads(path.read_text(encoding='utf-8'));groups[j['metodo']].append(j)
    report={'manifest':manifest,'metodos':{k:{'n':len(v),'recall_positivos_conocidos':sum(x['metricas']['recall_positivos_conocidos'] for x in v)/len(v),
        'mrr':sum(x['metricas']['reciprocal_rank'] for x in v)/len(v),'documentos_correctos':sum(x['documento_correcto'] for x in v),'anclas':sum(x['ancla'] for x in v),
        'mrr_ampliado':sum(x['metricas_ampliadas']['reciprocal_rank'] for x in v)/len(v),'recall_ampliado':sum(x['metricas_ampliadas']['recall_positivos_conocidos'] for x in v)/len(v),'anclas_ampliadas':sum(x['ancla_ampliada'] for x in v),
        'latencia_ms':distribucion(x['tiempos']['total_ms'] for x in v)} for k,v in groups.items()},
        'limite':'Mismos trece casos y positivos antiguos no exhaustivos. Nuevas fuentes relevantes no etiquetadas pueden contarse como negativas. Latencias incluyen cachés previas y no equivalen a consulta desconocida fría.'}
    guardar(RAIZ/'docs/fase4'/('recuperacion_'+revision+'.json'),report)

def aceptacion(revision):
    from memoria_economica.rag.motor.local import MotorLocal
    from memoria_economica.rag.motor.conversaciones import Conversaciones
    out=RAIZ/'outputs/fase4'/revision/'aceptacion';manifest=manifiesto()|{'casos':PUBLICAS,'evaluador':'Inspección asistida posterior; estado del motor no es calificación.'}
    # JSON convierte tuplas en listas: representación canónica antes de congelar.
    manifest=json.loads(json.dumps(manifest));congelar(out,manifest)
    m=MotorLocal(preparar=False,conversaciones=Conversaciones(out/'conversaciones.sqlite3'))
    try:
        t=time.perf_counter();m.preparar();guardar(out/'preparacion.json',{'segundos':time.perf_counter()-t,'nota':'Precarga explícita Ollama, E5, FAISS y reranker; posterior a evaluación de recuperación.'})
        sim=m.conversaciones.nueva()['conversacion_id']
        for i,(qid,cat,q) in enumerate(PUBLICAS):
            path=out/(qid+'.json')
            if path.exists():continue
            cid=sim if i<5 else m.conversaciones.nueva()['conversacion_id']
            r=m.preguntar(cid,str(uuid.uuid4()),q).model_dump(mode='json');guardar(path,{'id':qid,'categoria':cat,'respuesta':r,'simulacion_cinco':i<5})
            print(qid,r['estado'],r['metricas'],flush=True)
    finally:m.cerrar()
    rows=[]
    for qid,cat,q in PUBLICAS:
        p=out/(qid+'.json')
        if not p.exists():continue
        j=json.loads(p.read_text(encoding='utf-8'));r=j['respuesta'];rows.append({'id':qid,'categoria':cat,'estado_motor':r['estado'],'metricas':r['metricas'],'referencias':len(r['referencias']),'simulacion_cinco':j['simulacion_cinco']})
    guardar(RAIZ/'docs/fase4'/('aceptacion_'+revision+'.json'),{'manifest':manifest,'resultados':rows,'total_segundos':distribucion(x['metricas']['total_segundos'] for x in rows),'nota':'Estados operativos, no calificaciones. Evaluación de exactitud y respaldo semántico separada, sin juez LLM ni adjudicación humana independiente.'})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--fase',choices=['recuperacion','aceptacion'],required=True);p.add_argument('--revision',default='v1');a=p.parse_args()
    (recuperacion if a.fase=='recuperacion' else aceptacion)(a.revision)

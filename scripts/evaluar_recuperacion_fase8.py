"""24 consultas de desarrollo, tres estrategias, cero generaciones; reanudable."""
import argparse
import json
from time import perf_counter
from memoria_economica.evaluacion.referencias import RAIZ,banco,guardar,sha
from memoria_economica.rag.recuperacion.buscador import Recuperador,Filtros
from memoria_economica.rag.recuperacion.jerarquica import RecuperacionJerarquica,construir_titulos,elegibles,ART
from memoria_economica.rag.motor.contexto import Contexto
from memoria_economica.rag.motor.esquemas import Plan
from memoria_economica.rag.motor.permisos import PoliticaPermisos
from memoria_economica.rag.recuperacion.lexico import normalizar

OUT=RAIZ/'outputs/fase8'
REFORMULACIONES={
 'Q0001':'How did the First World War change government financing?',
 'Q0013':'Explica los mecanismos de financiación del esfuerzo de guerra durante la Segunda Guerra Mundial.',
 'Q0016':'What did fixed but adjustable parities mean under Bretton Woods?',
 'Q0022':'¿Por qué canales afectó el petróleo más caro en 1973 a los países que lo importaban?',
 'Q0029':'How can global value chains support development, and what are their limitations?',
 'Q0031':'Explica las debilidades financieras asociadas a la crisis de Asia de 1997.',
 'Q0073':'Which structural changes helped reduce poverty in China after the reforms?',
 'Q0081':'¿Qué vínculos existen entre integración regional e industrialización en África?',
 'Q0019':'How did monetary and trade constraints affect European postwar reconstruction?',
 'Q0044':'Explica las medidas de respuesta económica en España ante la pandemia.',
 'D1':'Explain how war reparations and inter-Allied debts shaped European financial relations in the 1920s.',
 'D2':'Explica los factores de la depresión de los años treinta y las respuestas de política económica.'}

def leer(p):return json.loads(p.read_text(encoding='utf-8-sig'))

def preparar():
    OUT.mkdir(parents=True,exist_ok=True)
    if (OUT/'muestra.json').exists():return
    qs={q['id']:q for q in banco('desarrollo')};qrels=leer(RAIZ/'evaluacion/qrels_desarrollo.json')['preguntas'];cases=[]
    for qid,paraphrase in REFORMULACIONES.items():
        if qid in qs:
            q=qs[qid]['pregunta'];ref=qrels[qid];fids=list(map(int,ref['fragmentos_con_ancla']));docs=list(map(int,ref['qrels_documentos_positivos_conocidos']))
        elif qid=='D1':
            q='¿Cómo afectaron las reparaciones de guerra a las finanzas y las relaciones internacionales europeas durante los años veinte?'
            known=leer(RAIZ/'outputs/fase7/sondeo_reparaciones_privado.json');fids=[x['fragmento_id'] for x in known if 'The Dawes Plan' in x['titulo']]
            with Recuperador() as r:docs=list({f['documento_id'] for f in r._filas(fids).values()})
        else:
            q='¿Qué factores contribuyeron a la Gran Depresión y qué políticas se adoptaron para combatirla?'
            fids=[2496059144471783891,6550036090083024370,2998713687242698185]
            with Recuperador() as r:docs=list({f['documento_id'] for f in r._filas(fids).values()})
        for suffix,question in [('a',q),('b',paraphrase)]:
            cases.append({'id':qid+'_'+suffix,'pregunta':question,'origen':'desarrollo anotado o evidencia ya contrastada de fase 7',
                'fragmentos_positivos':fids,'documentos_positivos':docs,'exhaustiva':False})
    guardar(OUT/'muestra.json',cases)
    heldout=['Q0038','Q0058','Q0067']
    gen=[{'id':i,'pregunta':qs[i]['pregunta'],'fuera_del_ajuste':True} for i in heldout]
    gen += [{'id':'G4','pregunta':'¿Qué diferencias hubo entre las crisis del petróleo de 1973 y 1979?','fuera_del_ajuste':True},
        {'id':'G5','pregunta':cases[-4]['pregunta'],'fuera_del_ajuste':False},
        {'id':'G6','pregunta':'¿Cómo cambió el sistema monetario internacional tras Bretton Woods?','fuera_del_ajuste':False},
        {'id':'G7','pregunta':cases[-2]['pregunta'],'fuera_del_ajuste':False},
        {'id':'G8','pregunta':'¿Qué papel tuvieron las reformas y el comercio en la transformación económica de China?','fuera_del_ajuste':True}]
    guardar(OUT/'generativas_plan.json',gen)
    guardar(OUT/'protocolo.json',{'base':'141d958','consultas':24,'grupos':12,'golds':'positivos conocidos no exhaustivos; mismo conjunto para original y reformulación, no equivalencia de respuesta completa',
        'estrategias':['estable','bilingue_global','bilingue_jerarquica'],'generativas_planeadas':8,'sin_final60':True,
        'sha_permisos':sha(RAIZ/'config/permisos_contexto.json'),'sha_indice_puntero':sha(RAIZ/'indexes/e5/activo.json')})

def medir(ids,docs,case,r):
    ids=list(dict.fromkeys(map(int,ids)));positives=set(case['fragmentos_positivos']);docgold=set(case['documentos_positivos'])
    metric={}
    for k in (5,10,20):
        metric['recall_pasajes_'+str(k)]=len(positives.intersection(ids[:k]))/len(positives) if positives else None
        metric['recall_documentos_'+str(k)]=len(docgold.intersection(docs[:k]))/len(docgold) if docgold else None
    metric['mrr_pasaje']=next((1/(i+1) for i,x in enumerate(ids) if x in positives),0)
    metric['mrr_documento']=next((1/(i+1) for i,x in enumerate(docs) if x in docgold),0)
    return metric

def ejecutar():
    preparar();r=Recuperador()
    try:
        start=perf_counter();r.preparar()
        if not (ART/'manifest.json').exists():manifest=construir_titulos(r)
        else:manifest=leer(ART/'manifest.json')
        new=RecuperacionJerarquica(r);base=Contexto(r,destino='local');docs=elegibles(r,base.politica)
        guardar(OUT/'preparacion.json',{'segundos':perf_counter()-start,'titulos':len(manifest['documentos']),'vectores_corpus':r.indice.ntotal,'documentos_elegibles':len(docs)})
        sources=tuple(sorted({d['fuente_id'] for d in docs.values()}))
        for case in leer(OUT/'muestra.json'):
            for mode in ('estable','bilingue_global','bilingue_jerarquica'):
                path=OUT/'recuperacion'/mode/(case['id']+'.json')
                if path.exists():continue
                print('Inicio',mode,case['id'],flush=True);start=perf_counter()
                if mode=='estable':
                    result=r.buscar_avanzado(case['pregunta'],top_k=20,filtros=Filtros(fuentes=sources))
                    ordered=result['resultados'];ev,diag=base.recuperar(Plan.model_construct(pregunta_resuelta=case['pregunta']))
                    stages={'ranking':[f['fragmento_id'] for f in ordered],'diagnostico':result['diagnostico']}
                else:
                    ev,diag,ordered,rows=new.buscar(case['pregunta'],jerarquia=mode.endswith('jerarquica'));stages=diag
                fids=[f['fragmento_id'] for f in ordered];docids=list(dict.fromkeys(int(f['documento_id']) for f in ordered))
                metric=medir(fids,docids,case,r);gold=set(case['fragmentos_positivos'])
                metric['contexto_contiene_fragmento_positivo']=bool(gold&{e['fragmento_id'] for e in ev})
                # Comprobar solapamiento textual real, no dar por buena una obra.
                positives=r._filas(list(gold));metric['contexto_texto_positivo']=any(e['fragmento_id'] in positives and e['texto'] in positives[e['fragmento_id']]['texto'] for e in ev)
                guardar(path,{'caso':case,'estrategia':mode,'metricas':metric,'segundos':perf_counter()-start,
                    'ranking':fids,'documentos':docids,'evidencias':ev,'etapas':stages,'diagnostico_contexto':diag})
                print('Fin',mode,case['id'],metric['recall_pasajes_20'],round(perf_counter()-start,2),flush=True)
    finally:r.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('accion',choices=['preparar','ejecutar']);a=p.parse_args()
    if a.accion=='preparar':preparar()
    else:ejecutar()

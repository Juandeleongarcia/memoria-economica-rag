"""Recuperación por facetas y pasajes explicativos: ninguna pregunta preprogramada."""
from collections import Counter,defaultdict
import json
import re
from time import perf_counter
from .simple import ContextoSimple
from .local import MotorLocal
from ..ingesta.adquisicion import RAIZ
from ..recuperacion.avanzada import expandir
from ..recuperacion.buscador import Recuperador,Filtros
from ..recuperacion.cobertura import temas,contiene,calidad_ventana,episodios,perfil
from ..recuperacion.lexico import normalizar
from ..recuperacion.calidad import rol_texto
from .permisos import narrativo_propio,PoliticaPermisos

# Léxico económico reutilizable: traducciones de búsqueda, nunca hechos ni fechas.
LEXICO={'cooperacion':'cooperation','pagos':'payments','recuperacion':'recovery',
        'reservas':'reserves','vulnerabilidad':'vulnerability','vulnerabilidades':'vulnerabilities',
        'desempleo':'unemployment','crecimiento':'growth','industrializacion':'industrialization',
        'reconstruccion':'reconstruction','comercio':'trade','endeudamiento':'indebtedness',
        'capitales':'capital flows','patron oro':'gold standard','inflacion':'inflation'}

def ventanas_explicativas(texto):
    """Intervalos contiguos; abreviaturas y antecedentes permanecen unidos."""
    starts=[0]
    for m in re.finditer(r'[.!?]\s+(?=[A-ZÁÉÍÓÚÜÑ])',texto):
        before=texto[:m.start()+1]
        if re.search(r'(?:\b[A-Z]\.|\b(?:Dr|Mr|Mrs|Prof|St)\.)$',before):continue
        starts.append(m.end())
    result=[]
    for i,a in enumerate(starts):
        while a<len(texto) and texto[a].isspace():a+=1
        ends=[s for s in starts[i+1:]+[len(texto)] if 100<=s-a<=950]
        if not ends:continue
        # Conservar también finales cortos: un final largo puede cruzar una
        # sección o incluir una cita ajena y ocultar una oración útil anterior.
        for b in ends:
            while b>a and texto[b-1].isspace():b-=1
            body=texto[a:b]
            if not body[:1].isupper() or body[-1:] not in '.!?':continue
            if not narrativo_propio(body) or rol_texto(body)!='contenido':continue
            # Un anafórico sin antecedente no es un hecho autónomo.
            if re.match(r'(?i)^(?:este pais|ese pais|esta economia|this country|it |these |this |however|moreover|por el contrario)\b',normalizar(body)):continue
            if len(re.findall(r'(?m)^\s*[\d.,% −–-]+\s*$',body))>=2:continue
            result.append((a,b))
    return list(dict.fromkeys(result))

class ContextoFundamentado(ContextoSimple):
    def __init__(self,r,config=None,politica=None):
        self.fundamentado=config or json.loads((RAIZ/'config/historico_fundamentado.json').read_text(encoding='utf-8'))
        super().__init__(r,config={'reranking':True,'diversidad':False,'presupuesto_caracteres':self.fundamentado['presupuesto_caracteres']},politica=politica)
        self.ontology=json.loads((RAIZ/'config/ontologia_economica.json').read_text(encoding='utf-8'))
        self.ultimo_diagnostico={}

    def recuperar(self,plan,fuentes=()):
        start=perf_counter();self.locales=[];q=plan.pregunta_resuelta;self.politica.recargar()
        sources=tuple(sorted({d['fuente_id'] for d in self.politica.documentos.values() if self.autorizado(d) and d['recuperacion_textual'] and not d.get('saldo_previo_no_certificado')}))
        if not sources:return [],{'motivo':'sin versiones autorizadas'}
        queries,concepts=expandir(q,self.ontology);pool={};scores=defaultdict(float);ranks={}
        translated=[v for k,v in LEXICO.items() if re.search(r'(?<!\w)'+re.escape(k)+r'(?!\w)',normalizar(q))]
        if translated:queries=list(dict.fromkeys([q,q+' — '+' '.join(translated),*queries[1:]]))[:4]
        facets=[]
        if re.search(r'politic|medida|combat|adopt',normalizar(q)):
            topics=[e['terminos'][0] for e in self.ontology['conceptos'] if any(contiene(q,[a]) for a in e['alias'])]
            facets=[' '.join(topics or [q])+' policy response measures adopted implemented']
            queries=list(dict.fromkeys([*queries,*facets]))
        for query in queries:
            for method in ('semantica','lexica'):
                result=self.recuperador.buscar(query,metodo=method,top_k=48,candidatos=96,filtros=Filtros(fuentes=sources),diversidad=False)
                for rank,row in enumerate(result['resultados'],1):
                    fid=row['fragmento_id'];pool.setdefault(fid,row);scores[fid]+=1/(60+rank)
                    ranks.setdefault(fid,[]).append({'consulta':query,'metodo':method,'rango':rank})
        # Cobertura temática en el cuerpo para no confundir contagio con origen.
        def body_score(row):
            return sum(contiene(row['texto'],aliases) for _,aliases in temas(q))
        ordered=sorted(pool.values(),key=lambda row:(-body_score(row),-scores[row['fragmento_id']]))
        # Dos etapas de relevancia: el filtro léxico no decide qué oraciones
        # sobreviven. Así no se pierde el desenlace por repetir menos el tema.
        docpool=[dict(f,score_fusion_avanzada=scores[f['fragmento_id']]) for f in ordered[:64]]
        documents,_=self.puntuar(q,docpool)
        selected_docs={f['fragmento_id']:f for f in documents[:24]}
        for facet in facets:
            for f in self.puntuar(facet,[dict(f) for f in docpool])[0][:8]:selected_docs.setdefault(f['fragmento_id'],f)
        units=[]
        for f in selected_docs.values():
            candidates=[]
            for a,b in ventanas_explicativas(f['texto']):
                text=f['texto'][a:b]
                candidates.append({'fragmento_id':f"{f['fragmento_id']}:{a}:{b}",'original_id':f['fragmento_id'],
                    'documento_id':f['documento_id'],'texto':text,'referencia':f['referencia'],'inicio':a,'fin':b,
                    'score_fusion_avanzada':scores[f['fragmento_id']],'score_literal':calidad_ventana(q,text)})
            units.extend(candidates)
        units,cost=self.puntuar(q,units)
        # Normalizar rangos del cross-encoder antes de sumar cobertura MMR.
        for i,u in enumerate(units):u['prioridad']=1/(1+i/8)
        byid={u['fragmento_id']:u for u in units}
        for facet in facets:
            for i,u in enumerate(self.puntuar(facet,[dict(u) for u in units])[0]):
                original=byid[u['fragmento_id']]
                original['prioridad']=max(original['prioridad'],1/(1+i/8))
                original['faceta_aplicada']=i<8
        selected=[];remaining=list(units);books=Counter();seen=set();size=0;covered=set();aspects=set();events=set()
        while remaining and len(selected)<self.fundamentado['max_extractos']:
            choices=[]
            for u in remaining:
                ref=u['referencia'];d=self.politica.documento(ref['archivo_sha256'],u['documento_id'],ref['fuente_id'])
                if not d or not self.autorizado(d) or not d['recuperacion_textual'] or d.get('saldo_previo_no_certificado'):continue
                if u['original_id'] in seen or size+len(u['texto'])>self.fundamentado['presupuesto_caracteres'] or books[ref['archivo_sha256']]+len(u['texto'])>d['max_caracteres_por_consulta']:continue
                if any(normalizar(u['texto']) in normalizar(s['texto']) or normalizar(s['texto']) in normalizar(u['texto']) for s in selected):continue
                if not self.politica.disponible(d,[*[s['texto'] for s in selected if s['referencia']['archivo_sha256']==ref['archivo_sha256']],u['texto']]):continue
                ts,es,asp=perfil(q,u['texto']);terms=set(normalizar(u['texto']).split())
                overlap=max((len(terms&set(normalizar(s['texto']).split()))/len(terms|set(normalizar(s['texto']).split())) for s in selected),default=0)
                score=u['prioridad']+.45*len(ts-covered)+.55*len(es-events)+.3*len(asp-aspects)-.5*overlap
                if u.get('faceta_aplicada') and not any(s.get('faceta_aplicada') for s in selected):score+=.4
                if re.search(r'politic|medida|combat|adopt',normalizar(q)) and re.search(r'(?i)implemented|adopted|introduced|se adopt|se aplic|implementaron',u['texto']):score+=.4
                choices.append((score,u,ts,es,asp))
            if not choices:break
            missing={y for y,_ in episodios(q)}-events
            complementary=[c for c in choices if c[3]&missing]
            if selected and missing and complementary:choices=complementary
            _,best,ts,es,asp=max(choices,key=lambda c:c[0]);selected.append(best);remaining.remove(best)
            seen.add(best['original_id']);books[best['referencia']['archivo_sha256']]+=len(best['texto']);size+=len(best['texto']);covered|=ts;events|=es;aspects|=asp
        evidence=[{'evidencia_id':'D'+str(u['original_id']),'fragmento_id':u['original_id'],'texto':u['texto'],
             'offset_extracto_inicio':u['inicio'],'offset_extracto_fin':u['fin'],'referencia':u['referencia'],
             'permiso':self.politica.documento(u['referencia']['archivo_sha256'],u['documento_id'],u['referencia']['fuente_id'])} for u in selected]
        self.ultimo_pool=units
        self.ultimo_diagnostico={'consultas':queries,'conceptos':concepts,'candidatos':len(pool),'unidades':len(units),
            'reranking':cost,'caracteres':size,'segundos':perf_counter()-start,'rangos_candidatos':ranks}
        return evidence,self.ultimo_diagnostico

class MotorFundamentado(MotorLocal):
    def __init__(self,**kwargs):
        from ...llm.fundamentado import ClienteFundamentado
        from ...llm.por_pasaje import ClientePorPasaje
        prepare=kwargs.pop('preparar',True);r=kwargs.get('recuperador') or Recuperador();kwargs['recuperador']=r
        policy=PoliticaPermisos();config=json.loads((RAIZ/'config/historico_fundamentado.json').read_text(encoding='utf-8'))
        if 'cliente' not in kwargs:kwargs['cliente']=(ClientePorPasaje if config.get('generacion')=='por_pasaje' else ClienteFundamentado)(r,policy,config=config)
        super().__init__(preparar=False,**kwargs)
        self.contexto=ContextoFundamentado(r,config=config,politica=policy)
        if prepare:self.preparar()

    def preparar(self):
        self.cliente.comprobar(precargar=True);self.recuperador.preparar();self.listo=True
        self.contexto.puntuar('economía',[])

    def estado(self):
        result=super().estado();result['motor_historico']='fundamentado_por_pasajes';return result

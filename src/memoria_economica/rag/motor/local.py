"""Ruta local: plan determinista, cifras Decimal y una generación documental validada."""
import re
from time import perf_counter
from uuid import uuid4
from .motor import MotorRAG,entrada_prohibida
from .esquemas import Plan,Borrador,Respuesta
from .validacion import validar
from ..almacenamiento.tipos import normalizar_nombre
from ..almacenamiento.consultas import EvidenciaInsuficiente,SeleccionAmbigua,ABSTENCION
from ..almacenamiento.calculos import SeriesIncompatibles
from ...llm.ollama import ClienteOllama,ErrorOllama


def causalidad_categorica_sin_cita(afirmacion):
    return bool(re.search(r'causad[oa]|caus[oó]|provoc[oó]',afirmacion.texto,re.I) and not re.search(r'caused|provoked|wrought|causad|caus[oó]|provoc[oó]',afirmacion.cita_literal,re.I))

def deictico_sin_anclaje(texto,pregunta):
    patron=r'\b(?:actual|actuales|actualmente|actualidad|hoy|ahora|presente)\b'
    n=normalizar_nombre(texto)
    n=re.sub(r'\b(?:hoy|ahora|actualmente)\b(?=\s+(?:se\s+)?(?:conoce|conocid[oa]|denomina|llama)\s+como\b)','',n)
    return bool(re.search(patron,n) and not re.search(patron,normalizar_nombre(pregunta)))

def objetivo_como_resultado(afirmacion):
    t=normalizar_nombre(afirmacion.texto);c=normalizar_nombre(afirmacion.cita_literal)
    return bool(re.search(r'\b(?:corrigio|resolvio|elimino|redujo|logro|restauro)\b',t)
        and re.search(r'\b(?:to correct|aimed at|intended|para corregir|objetivo|pretendia)\b',c)
        and not re.search(r'\b(?:corrected|reduced|eliminated|achieved|resolved|restored|corrigio|redujo|resolvio|consiguio)\b',c))


def recomendacion_como_hecho(afirmacion):
    t=normalizar_nombre(afirmacion.texto);c=normalizar_nombre(afirmacion.cita_literal)
    return bool(re.search(r'\b(?:should|would|could|recommend|deberia|podria|se recomienda)\b',c)
        and re.search(r'\b(?:promueve|impulsa|garantiza|incrementa|genera|creo|mejoro|se recurrio|se adopto|se adoptaron|se aplicaron|se implementaron)\b',t)
        and not re.search(r'\b(?:podria|deberia|recomienda|propone|sugiere|potencial|puede|posible|segun el informe)\b',t)
        and not re.search(r'\b(?:increased|rose|grew|resulted|aumento|crecio|mejoro|se observo)\b',c))

def comparacion_sin_periodos(pregunta,afirmaciones,evidencias=None):
    if not re.search(r'compar|diferenc|contrasta',normalizar_nombre(pregunta)):return []
    expected={a for e in evidencias or [] for a in e.get('partes_solicitadas',[])}
    if len(expected)>1:
        used={a.evidencia_id for _,a in afirmaciones}
        supported={a for e in evidencias if e['evidencia_id'] in used for a in e.get('aspectos_recuperacion',[])}
        return sorted(a.split(':',1)[1] for a in expected-supported)
    years=set(re.findall(r'\b(?:19|20)\d{2}\b',pregunta))
    if len(years)<2:return []
    from ..recuperacion.cobertura import episodios,contiene
    cited=' '.join(a.cita_literal for _,a in afirmaciones)
    groups=dict(episodios(pregunta))
    return sorted(y for y in years if not contiene(cited,groups.get(y,[y])))


def informar_error_documental(respuesta,mensaje):
    """No perder cálculos válidos si falla la explicación de una consulta mixta."""
    respuesta.estado='error_tecnico'
    if respuesta.evidencias_cuantitativas and respuesta.respuesta!=ABSTENCION:
        respuesta.respuesta+='\n\nExplicación documental no completada: '+mensaje
        respuesta.limitaciones.append('Los resultados numéricos anteriores se conservan; no se ha completado la explicación histórica y no se deduce causalidad de los datos.')
    else:respuesta.respuesta=mensaje


class MotorLocal(MotorRAG):
    def __init__(self,**kwargs):
        kwargs.setdefault('cliente',ClienteOllama())
        super().__init__(**kwargs)
        self.contexto.destino='local'

    def preparar(self):
        # Comprobar disponibilidad no requiere generar ni siquiera un prompt vacío.
        self.cliente.comprobar()
        super().preparar()
        from ..recuperacion.modelo import ModeloE5
        if self.recuperador.modelo is None:self.recuperador.modelo=ModeloE5(hilos=8)
        self.recuperador.modelo.consulta('economía')
        if self.contexto.config.get('federada',False):
            from ..recuperacion.explicativa import CorpusExplicativo
            if not hasattr(self.contexto,'_corpus_federado'):
                self.contexto._corpus_federado=CorpusExplicativo(self.recuperador)
            self.contexto.politica=self.contexto._corpus_federado.policy
            corpus=self.contexto._corpus_federado
            cfg=self.contexto.config.get('refuerzo_qwen06',{})
            if cfg.get('activo') and not hasattr(corpus,'refuerzo_qwen'):
                from ..recuperacion.refuerzo_qwen import RefuerzoQwen
                try:corpus.refuerzo_qwen=RefuerzoQwen(cfg,self.recuperador,corpus)
                except Exception as error:
                    corpus.refuerzo_qwen=None
                    corpus.estado_refuerzo={'activo':False,'estado':'respaldo_e5','error_tipo':type(error).__name__}
            wiki=cfg.get('wikipedia',{})
            if wiki.get('activo') and not hasattr(corpus,'wikipedia'):
                from ..recuperacion.wikipedia import CorpusWikipedia
                try:
                    wikipedia=CorpusWikipedia(wiki,self.recuperador,corpus,getattr(corpus,'refuerzo_qwen',None))
                    corpus.rows.update(wikipedia.rows)
                    corpus.policy.permisos_wikipedia=wikipedia.permisos
                    corpus.policy.recargar()
                    corpus.wikipedia=wikipedia
                except Exception as error:
                    corpus.wikipedia=None
                    corpus.estado_wikipedia={'activo':False,'estado':'respaldo_corpus_original','error_tipo':type(error).__name__}
            return
        from ..recuperacion.avanzada import RecuperacionAvanzada
        from ..recuperacion.reranking import Reranker
        if not hasattr(self.recuperador,'_avanzada'):
            self.recuperador._avanzada=RecuperacionAvanzada(self.recuperador)
            self.recuperador._avanzada.reranker=Reranker()

    def cerrar(self):
        corpus=getattr(getattr(self,'contexto',None),'_corpus_federado',None)
        if corpus is not None:
            wikipedia=getattr(corpus,'wikipedia',None)
            if wikipedia is not None:wikipedia.cerrar()
            refuerzo=getattr(corpus,'refuerzo_qwen',None)
            if refuerzo is not None:refuerzo.cerrar()
            corpus.cerrar()
        super().cerrar()

    def estado(self):
        r=super().estado();self.contexto.politica.recargar()
        corpus=getattr(self.contexto,'_corpus_federado',None);refuerzo=getattr(corpus,'refuerzo_qwen',None)
        r['refuerzo_historico_qwen06']=refuerzo.estado() if refuerzo is not None else getattr(corpus,'estado_refuerzo',{'activo':False,'estado':'desactivado'})
        wikipedia=getattr(corpus,'wikipedia',None)
        r['wikipedia_qwen06']=wikipedia.estado() if wikipedia is not None else getattr(corpus,'estado_wikipedia',{'activo':False,'estado':'desactivado'})
        autorizados=sum(self.contexto.autorizado(d) and not d.get('saldo_previo_no_certificado') for d in self.contexto.politica.documentos.values())
        r.update(modelo=self.cliente.modelo,proveedor='ollama_local',herramientas_externas=False,documentos_contexto_autorizado=autorizados,destino_contexto='ollama_local',recuperacion_federada=hasattr(self.contexto,'_corpus_federado'),contexto_preservado=getattr(self.cliente,'config_contexto',{}).get('preservar_fragmentos',False),sintesis_ampliada=getattr(self.cliente,'config_contexto',{}).get('sintesis_ampliada',False),sintesis_adaptativa=getattr(self.cliente,'config_contexto',{}).get('sintesis_adaptativa',False),registro_evaluacion=bool(getattr(self.cliente,'directorio_trazas',None)))
        return r

    def interpretar_local(self,pregunta,anterior=None):
        n=normalizar_nombre(pregunta);years=re.findall(r'\b(?:19|20)\d{2}\b',n)
        from .periodos import intervalo_explicito,intervalo_hasta_disponible
        explicit=intervalo_explicito(pregunta)
        if explicit:years=explicit
        found=[]
        for alias,ids in self.catalogo.alias.items():
            for match in re.finditer(r'(?<!\w)'+re.escape(alias)+r'(?!\w)',n):found.append((match.start(),match.end(),ids))
        # Desambiguar alias anidados en su propio tramo, sin perder otro indicador.
        indicators=sorted(set().union(*(ids for a,b,ids in found if not any(c<=a and b<=d and (c<a or b<d) for c,d,_ in found)))) if found else []
        from .geografia import resolver
        territories,regiones_inciertas=resolver(pregunta,list(self.q._db.execute('SELECT territorio_id,nombre FROM territorios')))
        previous=(anterior or {}).get('parametros_anteriores',{})
        follow=bool(previous and re.search(r'^(?:¿?y\b|para\b.*ahora)|esa evolucion|mismo periodo',n))
        if follow and not indicators and not re.search(r'salario|productividad|deuda|inflacion|paro|pib|interes',n):
            indicators=previous.get('indicadores',[])
            territories=territories or previous.get('territorios',[])
            if not years:years=[y for y in (previous.get('desde'),previous.get('hasta')) if y]
            elif len(years)==1 and 'hasta' in n and previous.get('desde'):years=[previous['desde'],years[0]]
        if not territories and len(previous.get('territorios',[]))==1 and re.search(r'ese pais|dicho pais|su economia',n):territories=previous['territorios']
        evento=bool(re.search(r'crisis|guerra|recesion|pandemia|reformas|industrializacion',n))
        notas=[]
        evolucion=bool(re.search(r'evoluc|trayectoria|desde|posterior|despues|recuperacion',n))
        if not indicators and re.search(r'\bpib\b|producto (?:interior|interno) bruto',n) and evolucion:
            indicators=['pib_real']
            notas.append('PIB sin calificador: se interpreta como nivel de PIB real, no como tasa de crecimiento ni PIB nominal; la fuente y el año base se indican en las referencias. Puede solicitar otra definición.')
        elif not indicators and years and re.search(r'\bpib\b|producto (?:interior|interno) bruto',n) and not re.search(r'por que|causas|consecuencias|impacto|explica|como afect|que papel|relacion',n):
            indicators=['pib_nominal']
            notas.append('PIB sin calificador en una consulta de nivel: se interpreta como PIB nominal total, no real ni por habitante. Se indican moneda y unidad; puede solicitar otra definición.')
        if not indicators and evento and len(territories)>1 and re.search(r'compar|diferenc|contrasta',n):
            indicators=['pib_crecimiento','desempleo']
            notas.append('Comparación económica sin indicadores explícitos: se utilizan crecimiento anual del PIB real y tasa de desempleo, sin deducir causalidad de las series.')
        mixta=bool(indicators and ((evento and re.search(r'consecuenc|efecto|impact|relacion|explica|por que|debio|reformas|compar|diferenc',n)) or re.search(r'\by (?:explica|contextualiza)\b',n)))
        numeric=bool(indicators and (mixta or years or re.search(r'cuanto|tasa|evoluc|compara|calcula|grafico|tabla|valor',n)))
        # Un alias sectorial no convierte una explicación histórica en un cálculo.
        # Conservar la ruta numérica cuando se solicitan magnitudes explícitas.
        explicativa=bool(evento and re.search(r'por que|que papel|que relacion|como influy|que reformas|que cambios',n))
        magnitud=bool(re.search(r'cuanto|tasa|evoluc|compara|calcula|grafico|tabla|valor|porcent|cagr|\bpib\b|inflacion|desempleo|deuda publica',n))
        if explicativa and not magnitud:mixta=False;numeric=False
        if (not years or not mixta) and re.search(r'causas|consecuencias|por que|como afect|que efectos|que diferencias|que politicas',n) and not re.search(r'tasa|evoluc|calcula|cuanto|serie|datos|valor|puntos porcentuales|crecimiento del pib',n):
            mixta=False;numeric=False
        intervalo=None
        abierto=intervalo_hasta_disponible(pregunta) if numeric else None
        if abierto:
            from datetime import datetime
            years=[abierto,str(datetime.now().year)]
        if numeric and not years:
            from .periodos import ventana_abierta
            inferred=ventana_abierta(pregunta)
            if inferred:years,intervalo=inferred
        anio_estadistico=False
        if years:
            for date_match in re.finditer(r'\b(?:en|durante|para)\s+(?:el\s+)?'+years[0]+r'\b',n):
                prefix=n[:date_match.start()]
                names=[b for a,b,_ in found if b<=len(prefix)]
                names.extend(m.end() for m in re.finditer(r'\bpib\b|producto (?:interior|interno) bruto',prefix))
                events=[m.end() for m in re.finditer(r'crisis|guerra|recesion|pandemia|reformas',prefix)]
                if names and max(names)>max(events,default=-1):anio_estadistico=True
        if mixta and len(years)==1 and not anio_estadistico:
            from datetime import datetime
            y=int(years[0]);years=[str(max(1900,y-1)),str(min(datetime.now().year,y+5))]
            intervalo='Ventana descriptiva: año previo al acontecimiento y cinco posteriores, limitada al año actual; no presume duración de la crisis ni causalidad.'

        op='valor' if len(years)<=1 else 'serie'
        for pattern,value in [('compar|frente|versus|\\bvs\\b','comparar'),('variacion porcentual|cambio porcentual|variacion relativa','porcentual'),('variacion absoluta|cambio absoluto|diferencia absoluta','absoluta'),('crecimiento acumulado|variacion acumulada','acumulado'),('puntos porcentuales','puntos_porcentuales'),('cagr|compuesto anual|crecimiento medio anual','cagr'),('media|promedio','media'),('maximo','maximo'),('minimo','minimo')]:
            if re.search(pattern,n):op=value
        if explicit and re.search(r'evoluci[oó]n|evolucion|trayectoria',n) and re.search(r'maxim|minim|mayor caida',n):
            op='comparar' if len(territories)>1 else 'serie'
        clarification=None;nota_ambito=None
        if numeric and regiones_inciertas:
            if territories:
                nota_ambito='Respuesta parcial: solo se muestran los territorios identificados sin ambigüedad. No se comparan '+', '.join(regiones_inciertas)+': requieren una composición geográfica explícita. Europa, UE y zona euro son agregados distintos; no se sustituyen ni se promedian tasas nacionales.'
                if len(territories)==1 and op=='comparar':op='serie'
            else:clarification='Especifica la definición y composición de '+', '.join(regiones_inciertas)+'. Europa, Unión Europea y zona euro son agregados distintos; no se sustituyen regiones ni se promedian tasas nacionales.'
        if numeric and len(territories)>4:clarification='Selecciona como máximo cuatro territorios por consulta; no se omiten territorios silenciosamente.'
        if numeric and len(indicators)>3:clarification='Solicita como máximo tres indicadores por consulta; no se omiten indicadores silenciosamente.'
        parte_numerica=re.split(r'\by (?:explica|contextualiza|analiza|describe)\b',n,maxsplit=1)[0]
        if numeric and re.search(r'variacion|cambio',parte_numerica) and op in ('valor','serie','comparar'):clarification='Especifica variación absoluta, porcentual o en puntos porcentuales; son operaciones distintas.'
        if numeric and not clarification and not territories:clarification='Indica el territorio de la consulta numérica.'
        if numeric and not clarification and not years:clarification='Especifica un año o intervalo temporal concreto; no se presupone cuándo termina la recuperación de una crisis.'
        if not indicators and re.search(r'\bpib\b',n) and re.search(r'cuanto|valor|calcula',n):clarification='Especifica PIB nominal, real o por habitante, territorio y periodo.'
        p=Plan(intencion='ambigua' if clarification else 'cuantitativa' if numeric else 'historica',pregunta_resuelta=pregunta,territorios=territories[:4],indicadores=indicators[:3],desde=years[0] if years else None,hasta=years[-1] if years else None,acontecimientos=[],fuentes=self.catalogo.fuentes_solicitadas(pregunta,[]),operacion=op if numeric else 'ninguna',frecuencia=None,incluir_previsiones=False,documentos=[],tabla='tabla' in n,grafico='grafico' in n or bool(numeric and len(years)>1),aclaracion=clarification,idioma='es')
        if p.intencion=='cuantitativa' and (mixta or re.search(r'\by (?:explica|contextualiza|analiza)\b',n)):p.intencion='mixta'
        if abierto and not p.aclaracion:
            try:
                ultimo=self.cuantitativo.ultimo_anio(p)
                p.hasta=ultimo;p.operacion='comparar' if len(p.territorios)>1 else 'serie';p.grafico=True
                intervalo='Hasta la actualidad significa último dato no previsto disponible en SQLite: '+ultimo+'. Las series pueden terminar en años distintos; se muestran sus extremos reales.'
            except (SeleccionAmbigua,EvidenciaInsuficiente) as e:
                p.aclaracion=getattr(e,'detalle',str(e));p.intencion='ambigua'
        if notas:intervalo=' '.join(filter(None,[intervalo,*notas]))
        # Una ventana inferida puede resolverse sin pedir códigos si hay una
        # definición oficial única y verificable. No empalmar fuentes/unidades.
        if intervalo and not abierto and not notas and not p.fuentes and len(p.territorios)==1 and len(p.indicadores)==1 and p.indicadores[0] in ('pib_real','pib_pc_real') and hasattr(self,'cuantitativo'):
            trial=p.model_copy(update={'fuentes':['Eurostat']})
            try:
                candidate,_=self.cuantitativo.seleccionar(p.territorios[0],p.indicadores[0],trial)
                import json
                unit=json.loads(candidate['dimensiones_json']).get('unit')
                if candidate['frecuencia']=='A' and unit in ('CLV20_MEUR','CLV20_EUR_HAB'):
                    p.fuentes=['Eurostat']
                    intervalo+=' Criterio de fuente explícito: única serie anual Eurostat de volumen encadenado con referencia 2020, en euros; no se empalma con otras definiciones.'
            except (SeleccionAmbigua,EvidenciaInsuficiente):pass
        self._mixta_solicitada=mixta
        self._intervalo_interpretado=intervalo
        self._nota_ambito=nota_ambito
        return p

    def preguntar(self,cid,sid,pregunta):
        start=perf_counter();old=self.conversaciones.repetida(cid,sid,pregunta)
        if old:return old
        r=Respuesta(conversacion_id=cid,consulta_id=str(uuid4()),pregunta=pregunta,respuesta=ABSTENCION,estado='insuficiente')
        metrics={'modelo':self.cliente.modelo,'numero_llamadas':0,'tokens_total':0,'red_externa':False};plan=None
        try:
            blocked=entrada_prohibida(pregunta)
            from .entrada import control_inicial
            control=control_inicial(pregunta) if not blocked else None
            if blocked:r.pregunta='[entrada restringida]';r.estado='fuera_ambito';r.respuesta=blocked
            elif control:
                tipo,r.estado,r.respuesta=control
                metrics['control_inicial']=tipo
            else:
                plan=self.interpretar_local(pregunta,self.conversaciones.anterior(cid));metrics['parametros']=plan.model_dump();metrics['intervalo_inferido']=getattr(self,'_intervalo_interpretado',None)
                mixta=plan.intencion=='mixta' or bool(plan.aclaracion and getattr(self,'_mixta_solicitada',False))
                if re.search(r'(?i)tiempo real|preciso momento|ahora mismo',pregunta):
                    r.estado='fuera_ambito';r.respuesta='No dispongo de información en tiempo real. Solo puedo responder con los datos y documentos locales disponibles, identificando sus fechas.'
                    plan=plan.model_copy(update={'intencion':'fuera_ambito','aclaracion':None});mixta=False;metrics['parametros']=plan.model_dump()
                if plan.aclaracion:r.estado='ambigua';r.respuesta=plan.aclaracion
                elif plan.intencion in ('cuantitativa','mixta'):
                    try:result=self.cuantitativo.ejecutar(plan)
                    except (EvidenciaInsuficiente,SeleccionAmbigua,SeriesIncompatibles) as e:
                        if plan.intencion!='mixta':raise
                        result={'texto':['Parte cuantitativa no resuelta: '+str(e)],'faltantes':[str(e)],'observaciones':[],'calculos':[],'tablas':[],'graficos':[],'limitaciones':[]}
                    r.respuesta='\n\n'.join(result['texto']);r.estado='parcial' if result['faltantes'] else 'suficiente'
                    if metrics.get('intervalo_inferido'):r.respuesta=f'Intervalo utilizado: {plan.desde}–{plan.hasta}. '+metrics['intervalo_inferido']+'\n\n'+r.respuesta
                    if getattr(self,'_nota_ambito',None):
                        r.respuesta+='\n\n'+self._nota_ambito;r.estado='parcial'
                    r.evidencias_cuantitativas=result['observaciones'];r.calculos=result['calculos'];r.tablas=result['tablas'];r.graficos=result['graficos'] if plan.grafico else []
                    r.referencias=[{'evidencia_id':o['evidencia_id'],**o} for o in result['observaciones']];r.limitaciones=result['limitaciones']+result['faltantes']
                    if getattr(self,'_nota_ambito',None):r.limitaciones.append(self._nota_ambito)
                    r.referencias.extend({'evidencia_id':c['evidencia_id'],'tipo':'calculo_determinista','formula':c['formula'],'resultado_decimal':c['resultado_decimal'],'unidad':c['unidad'],'observaciones_utilizadas':c['referencias']} for c in result['calculos'])
                if (plan.intencion=='historica' and not plan.aclaracion) or mixta:
                    documental_validado=False
                    if mixta:r.estado='parcial'
                    from .periodos import consulta_documental
                    documental=consulta_documental(pregunta) if mixta else pregunta
                    docplan=plan.model_copy(update={'pregunta_resuelta':documental})
                    t=perf_counter();evidencias,diag=self.contexto.recuperar(docplan);metrics['recuperacion_segundos']=round(perf_counter()-t,4)
                    metrics['consulta_documental']=documental
                    metrics['recuperacion_detalle']=diag
                    r.evidencias_locales=self.contexto.locales
                    if evidencias:
                        # Solo versiones individualmente autorizadas para este destino.
                        # Los nuevos permisos locales no habilitan un envío remoto.
                        payload=[{'id':e['evidencia_id'],'texto':e['texto'],'titulo':e['referencia']['titulo'],'aspectos':e.get('aspectos_recuperacion',[])} for e in evidencias]
                        metrics['numero_llamadas']=1
                        question_documental=pregunta
                        if mixta and getattr(self.cliente,'config_contexto',{}).get('preservar_fragmentos',False):
                            question_documental='Los cálculos están resueltos por código. Responde solo a esta cuestión documental, sin pedir ni repetir cifras: '+documental
                        draft=self.cliente.generar_local(question_documental,payload,Borrador);metrics.update(generacion=self.cliente.ultima_metrica,tokens_total=self.cliente.ultima_metrica['tokens_entrada']+self.cliente.ultima_metrica['tokens_salida'])
                        metrics['numero_llamadas']=self.cliente.ultima_metrica.get('llamadas',1)
                        validation_start=perf_counter()
                        valid,rejected=validar(draft,evidencias,por_oraciones=getattr(self.cliente,'validar_oraciones',False));metrics['rechazos_deterministas']=rejected
                        for i,a in valid:
                            if causalidad_categorica_sin_cita(a):rejected.append({'indice':i,'motivo':'causalidad_categorica_no_literal'})
                            if deictico_sin_anclaje(a.texto,pregunta):rejected.append({'indice':i,'motivo':'deictico_temporal_sin_anclaje'})
                            if objetivo_como_resultado(a):rejected.append({'indice':i,'motivo':'objetivo_no_acredita_resultado'})
                            if recomendacion_como_hecho(a):rejected.append({'indice':i,'motivo':'recomendacion_no_acredita_hecho'})
                        valid=[(i,a) for i,a in valid if not causalidad_categorica_sin_cita(a) and not deictico_sin_anclaje(a.texto,pregunta) and not objetivo_como_resultado(a) and not recomendacion_como_hecho(a)]
                        faltan_periodos=comparacion_sin_periodos(pregunta,valid,evidencias) if plan.intencion=='historica' or any(e.get('partes_solicitadas') for e in evidencias) else []
                        if faltan_periodos:
                            rejected.append({'motivo':'comparacion_sin_cobertura_temporal','periodos_sin_validar':faltan_periodos})
                            # Conservar información individual válida, pero no una
                            # afirmación comparativa que solo dispone de un episodio.
                            relational=r'\b(?:ambas|ambos|las dos|a diferencia|mientras que|en cambio|similares|diferencias)\b'
                            valid=[(i,a) for i,a in valid if not re.search(relational,normalizar_nombre(a.texto)) or not comparacion_sin_periodos(pregunta,[(i,a)],evidencias)]
                            r.limitaciones.append('Evidencia parcial: no se ha validado una comparación completa de los episodios '+', '.join(faltan_periodos)+'. Se conserva únicamente la información individual respaldada.')
                        metrics['validacion_segundos']=round(perf_counter()-validation_start,6)
                        if valid:
                            documental_validado=True
                            text='\n\n'.join(a.texto+' ['+a.evidencia_id+']' for _,a in valid)
                            r.respuesta=r.respuesta+'\n\n'+text if mixta and r.respuesta!=ABSTENCION else text
                            used={a.evidencia_id for _,a in valid};r.referencias.extend(e for e in evidencias if e['evidencia_id'] in used)
                            # No certificar completitud semántica con una mera cita literal.
                            r.estado='parcial'
                            if faltan_periodos:r.respuesta+='\n\nLa evidencia validada es parcial y no permite completar la comparación solicitada.'
                        r.limitaciones.extend(draft.aspectos_sin_evidencia)
                        r.limitaciones.append('Validación determinista de literalidad, cifras y anclas; no certifica por sí sola el respaldo semántico completo. Síntesis/traducción local, sin aval institucional.')
                        for e in r.referencias:r.limitaciones.extend(e.get('permiso',{}).get('avisos_respuesta',[]))
                    if mixta and not documental_validado:
                        r.respuesta+='\n\nExplicación documental: '+ABSTENCION+'.'
                        r.limitaciones.append('Los datos estadísticos anteriores sí están disponibles; no se ha validado una explicación histórica y no se deduce causalidad de la serie.')
        except SeleccionAmbigua as e:r.estado='ambigua';r.respuesta=str(e)
        except (EvidenciaInsuficiente,SeriesIncompatibles) as e:r.limitaciones.append(str(e))
        except ErrorOllama as e:
            informar_error_documental(r,str(e))
            last=getattr(self.cliente,'ultima_metrica',{})
            if metrics['numero_llamadas'] and last:
                metrics['generacion']=last;metrics['tokens_total']=last.get('tokens_entrada',0)+last.get('tokens_salida',0)
        from ..recuperacion.modelo import memoria_proceso
        metrics['memoria']=memoria_proceso()
        metrics['total_segundos']=round(perf_counter()-start,4);r.metricas=metrics
        self.conversaciones.guardar(cid,sid,r.pregunta,plan if r.estado in ('suficiente','parcial') else None,r)
        return r

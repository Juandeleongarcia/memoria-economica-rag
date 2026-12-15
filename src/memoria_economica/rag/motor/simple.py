"""Alternativa histórica: RRF directo, unidades literales y selección acotada.

No lee preguntas, anotaciones ni evidencias manuales de evaluación.
"""
from collections import Counter
import hashlib
import json
import re
from time import perf_counter
from .contexto import Contexto
from .permisos import PoliticaPermisos,PermisoDenegado,narrativo_propio,palabras
from .local import MotorLocal
from ..ingesta.adquisicion import RAIZ
from ..recuperacion.buscador import Recuperador,Filtros,fusion_rrf
from ..recuperacion.lexico import normalizar


def validar_contexto_local(payload,recuperador,politica,reservar=False):
    """Releer versión/permisos, texto canónico y cuotas antes de cada inferencia."""
    politica.recargar();used=Counter();wordcount=Counter();reservas=[];result=[]
    if not 1<=len(payload)<=4:raise PermisoDenegado('Contexto local vacío o excesivo.')
    for e in payload:
        if not re.fullmatch(r'D[1-9][0-9]*',str(e.get('id',''))):raise PermisoDenegado('ID local inválido.')
        fid=int(e['id'][1:]);f=recuperador._filas([fid]).get(fid)
        if not f:raise PermisoDenegado('Fragmento no vigente.')
        ref=f['referencia'];d=politica.documento(ref['archivo_sha256'],f['documento_id'],ref['fuente_id'])
        if not d or not d['recuperacion_textual'] or not d['local_extractos'] or not d.get('llm_local_extractos',d['groq_extractos']) or d.get('saldo_previo_no_certificado'):
            raise PermisoDenegado('Versión no autorizada para contexto local.')
        t=e.get('texto')
        if not isinstance(t,str) or t not in f['texto'] or not narrativo_propio(t):raise PermisoDenegado('Extracto local no literal o excluido.')
        if hashlib.sha256(f['texto'].encode()).hexdigest()!=f['sha256_texto']:raise PermisoDenegado('Texto canónico alterado.')
        used[ref['archivo_sha256']]+=len(t)
        wordcount[ref['archivo_sha256']]+=palabras(t)
        if used[ref['archivo_sha256']]>d['max_caracteres_por_consulta'] or wordcount[ref['archivo_sha256']]>=d['palabras_obra']:
            raise PermisoDenegado('Límite de extractos por obra excedido.')
        same=[x for prev,x in reservas if prev['archivo_sha256']==d['archivo_sha256']]
        if not politica.disponible(d,[*same,t]):raise PermisoDenegado('Cuota de la obra no disponible.')
        reservas.append((d,t));result.append({'id':e['id'],'texto':t,'titulo':d['titulo']})
    if reservar:politica.reservar(reservas)
    return result


def unidades_literales(texto,maximo=900):
    """Oraciones contiguas hasta 900 caracteres, sin completar frases."""
    spans=[]
    for m in re.finditer(r'.+?[.!?](?=\s|$)',texto,re.S):
        a,b=m.span()
        while a<b and texto[a].isspace():a+=1
        if a<b and texto[a].isupper() and b-a>=100:spans.append((a,b))
        elif a<b and texto[a].isupper():spans.append((a,b))
    result=[]
    for i,(a,b) in enumerate(spans):
        following=[end for _,end in spans[i:] if end-a<=maximo]
        if following:b=max(following)
        if 100<=b-a<=maximo and narrativo_propio(texto[a:b]):result.append((a,b))
    # Muestra espacial, no vocabulario diseñado para preguntas concretas.
    if len(result)>3:result=[result[0],result[len(result)//2],result[-1]]
    return list(dict.fromkeys(result))


class ContextoSimple(Contexto):
    def __init__(self,recuperador,config=None,politica=None):
        super().__init__(recuperador,destino='local')
        self.simple=config or json.loads((RAIZ/'config/historico_simple.json').read_text(encoding='utf-8'))
        if politica is not None:self.politica=politica
        self.reranker=None;self.ultimo_pool=None

    def candidatos(self,pregunta):
        self.politica.recargar()
        fuentes=tuple(sorted({d['fuente_id'] for d in self.politica.documentos.values()
            if self.autorizado(d) and d['recuperacion_textual'] and not d.get('saldo_previo_no_certificado')}))
        if not fuentes:return [],{}
        f=Filtros(fuentes=fuentes);start=perf_counter();lists=[];pool={};timings={}
        for method in ('semantica','lexica'):
            r=self.recuperador.buscar(pregunta,metodo=method,top_k=32,candidatos=64,filtros=f,diversidad=False)
            lists.append([{'fragmento_id':x['fragmento_id'],'puntuacion':x['puntuaciones'][method]} for x in r['resultados']])
            pool.update({x['fragmento_id']:x for x in r['resultados']})
            for key,value in r['tiempos_ms'].items():timings[key]=timings.get(key,0)+value
        ranked=fusion_rrf(*lists);units=[]
        for rank,row in enumerate(ranked[:24]):
            f=pool[row['fragmento_id']]
            for a,b in unidades_literales(f['texto']):
                units.append({'fragmento_id':f"{f['fragmento_id']}:{a}:{b}",'original_id':f['fragmento_id'],
                    'documento_id':f['documento_id'],'texto':f['texto'][a:b],'referencia':f['referencia'],
                    'inicio':a,'fin':b,'rango_rrf':rank+1,'score_fusion_avanzada':row['puntuacion_rrf']})
        timings['recuperacion_total_ms']=(perf_counter()-start)*1000
        return units[:64],timings

    def puntuar(self,pregunta,units):
        if self.reranker is None:
            shared=getattr(self.recuperador,'_avanzada',None)
            if shared is not None:self.reranker=shared.reranker
            if self.reranker is None:
                from ..recuperacion.reranking import Reranker
                self.reranker=Reranker()
        return self.reranker.puntuar(pregunta,[dict(u) for u in units])

    def seleccionar(self,units,*,presupuesto,diversidad=False):
        chosen=[];seen=set();books=Counter();total=0;remaining=list(units)
        while remaining and len(chosen)<4:
            if diversidad:
                remaining.sort(key=lambda u:-(1/(1+units.index(u))-.05*sum(x['documento_id']==u['documento_id'] for x in chosen)))
            u=remaining.pop(0);fid=u['original_id'];ref=u['referencia']
            if fid in seen or any(normalizar(u['texto'])==normalizar(x['texto']) for x in chosen):continue
            d=self.politica.documento(ref['archivo_sha256'],u['documento_id'],ref['fuente_id'])
            if not d or not self.autorizado(d) or not d['recuperacion_textual'] or d.get('saldo_previo_no_certificado'):continue
            size=len(u['texto']);book=ref['archivo_sha256']
            if total+size>presupuesto or books[book]+size>d['max_caracteres_por_consulta']:continue
            if not self.politica.disponible(d,[*[x['texto'] for x in chosen if x['referencia']['archivo_sha256']==book],u['texto']]):continue
            chosen.append(u);seen.add(fid);books[book]+=size;total+=size
        return [{'evidencia_id':'D'+str(u['original_id']),'fragmento_id':u['original_id'],'texto':u['texto'],
            'offset_extracto_inicio':u['inicio'],'offset_extracto_fin':u['fin'],'referencia':u['referencia'],
            'permiso':self.politica.documento(u['referencia']['archivo_sha256'],u['documento_id'],u['referencia']['fuente_id'])}
            for u in chosen]

    def recuperar(self,plan,fuentes=()):
        self.locales=[];units,timings=self.candidatos(plan.pregunta_resuelta);rerank={}
        if self.simple['reranking'] and units:units,rerank=self.puntuar(plan.pregunta_resuelta,units)
        selected=self.seleccionar(units,presupuesto=self.simple['presupuesto_caracteres'],diversidad=self.simple['diversidad'])
        self.ultimo_pool=units
        return selected,{'motor':'simple','unidades_candidatas':len(units),'tiempos':timings,
            'reranking':rerank,'contexto_caracteres':sum(len(e['texto']) for e in selected),'busquedas':2}


class MotorSimple(MotorLocal):
    def __init__(self,**kwargs):
        from ...llm.historico_simple import ClienteHistoricoSimple
        prepare=kwargs.pop('preparar',True)
        retriever=kwargs.get('recuperador') or Recuperador();kwargs['recuperador']=retriever
        policy=PoliticaPermisos()
        kwargs.setdefault('cliente',ClienteHistoricoSimple(retriever,policy))
        super().__init__(preparar=False,**kwargs)
        self.contexto=ContextoSimple(retriever,politica=policy)
        if prepare:self.preparar()

    def preparar(self):
        self.cliente.comprobar(precargar=True);self.recuperador.preparar();self.listo=True
        if self.contexto.simple['reranking'] and self.contexto.reranker is None:
            self.contexto.puntuar('economía',[])

    def estado(self):
        r=super().estado();r['motor_historico']='simplificado';return r

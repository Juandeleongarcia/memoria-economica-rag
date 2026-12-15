"""Selección local, extractos acotados, permisos por hash y contexto no confiable."""
from __future__ import annotations

import json
import re
from ..ingesta.adquisicion import RAIZ
from ..recuperacion.buscador import Filtros
from ..almacenamiento.tipos import normalizar_nombre
from .permisos import PoliticaPermisos,narrativo_propio
from ..recuperacion.cobertura import ventana,elegir,calidad_ventana,episodios

def decada_incompatible(pregunta,texto):
    """Rechaza un conflicto temporal explícito; ausencia de fechas no prueba ajuste."""
    n=normalizar_nombre(pregunta);decadas={'treinta':1930,'cuarenta':1940,'cincuenta':1950,'sesenta':1960,'setenta':1970,'ochenta':1980,'noventa':1990}
    bases=[base for nombre,base in decadas.items() if re.search(r'\b(?:anos|decada de los) '+nombre+r'\b',n)]
    bases += [int(y) for y in re.findall(r'\b(?:anos|decada(?: de)?) (19\d0)\b',n)]
    pedidos={y for base in bases for y in range(base,base+10)}
    citados={int(y) for y in re.findall(r'\b(?:19|20)\d{2}\b',texto)}
    return bool(pedidos and citados and not pedidos.intersection(citados))


def extracto(texto, pregunta, maximo=1000):
    """Ventana contigua y verificable; no sintetiza ni cambia el texto original."""
    palabras = {p for p in normalizar_nombre(pregunta).split() if len(p)>3}
    # Ventanas sobre texto original; normalizar solo se usa para la selección.
    comienzos = [m.end() for m in re.finditer(r'[.!?]\s+', texto)]
    if texto and texto.lstrip()[:1].isupper():comienzos=[0,*comienzos]
    comienzos=[a for a in comienzos if a<len(texto) and texto[a:].lstrip()[:1].isupper()]
    if not comienzos:return '',0,0
    inicio = max(comienzos, key=lambda a:sum(p in normalizar_nombre(texto[a:a+maximo]) for p in palabras))
    fin = min(len(texto),inicio+maximo)
    finales=list(re.finditer(r'[.!?](?=\s|$)',texto[inicio:fin]))
    if not finales:return '',0,0
    fin=inicio+finales[-1].end()
    while inicio<fin and texto[inicio].isspace():inicio+=1
    return texto[inicio:fin],inicio,fin


class Contexto:
    def __init__(self, recuperador, *, config=None, destino='groq'):
        if destino not in ('groq','local'):raise ValueError('Destino de contexto inválido')
        self.destino=destino
        self.recuperador = recuperador
        self.config=config if config is not None else json.loads((RAIZ/'config/recuperacion_avanzada.json').read_text(encoding='utf-8'))
        self.politica=PoliticaPermisos()
        self.permisos={k:v for k,v in self.politica.documentos.items() if self.autorizado(v)}
        self.locales=[]

    def autorizado(self,d):
        return d.get('llm_local_extractos',d['groq_extractos']) if self.destino=='local' else d['groq_extractos']

    def tarjeta_local(self,c,consulta):
        ref=c['referencia'];d=self.politica.documento(ref['archivo_sha256'],c['documento_id'],ref['fuente_id'])
        if not d:return {'referencia':ref,'tipo':'referencia_bibliografica','enviado_a_groq':False,'condicion':'Versión no revisada; no mostrar texto ni transmitirlo.'}
        tarjeta={'referencia':ref,'tipo':'referencia_bibliografica','enviado_a_groq':False,
            'licencia':d['licencia'],'condicion':d['condicion'],'motivo_bloqueo_remoto':None if d['groq_extractos'] else d['justificacion']}
        if d['local_extractos'] and d['recuperacion_textual']:
            t,a,b=extracto(c['texto'],consulta,400)
            if len(t)>=100 and narrativo_propio(t):
                tarjeta.update(tipo='extracto_literal_privado',texto=t,fragmento_id=c['fragmento_id'],offset_extracto_inicio=a,offset_extracto_fin=b)
        return tarjeta

    def buscar_local(self,consulta,filtros=None):
        """Búsqueda literal/bibliográfica sin interpretación ni generación de LLM."""
        self.politica.recargar()
        excluidos=tuple(d['documento_id'] for d in self.politica.documentos.values() if not d['recuperacion_textual'])
        r=self.recuperador.buscar(consulta,top_k=8,filtros=filtros or Filtros(documentos_excluidos=excluidos))
        return {'resultados':[self.tarjeta_local(c,consulta) for c in r['resultados']],
            'llamadas_groq':0,'ambito':'Consulta privada local; no es una respuesta generada ni autoriza redistribuir contenido.'}

    def recuperar(self, plan, fuentes=()):
        if self.destino=='local' and getattr(self,'_corpus_federado',None) is not None:
            from ..recuperacion.federada import recuperar
            self.locales=[]
            return recuperar(plan.pregunta_resuelta,self.recuperador,self._corpus_federado,self.config)
        self.politica.recargar()
        self.permisos={k:v for k,v in self.politica.documentos.items() if self.autorizado(v)}
        self.locales=[];locales_vistos=set()
        excluidos=tuple(d['documento_id'] for d in self.politica.documentos.values() if not d['recuperacion_textual'])
        # La resolución de nombres de instituciones se realiza antes en el motor.
        fuentes_pedidas = list(fuentes)
        permitidas = sorted({v['fuente_id'] for v in self.permisos.values() if not v.get('saldo_previo_no_certificado') and (not fuentes_pedidas or v['fuente_id'] in fuentes_pedidas)})
        # Una clasificación global del corpus autorizado: no concatenar lotes de
        # instituciones ni anteponer títulos inventados durante la interpretación.
        consultas=[plan.pregunta_resuelta]
        limite=self.config.get('top_k_contexto',3) if self.config.get('activo') else 4
        if self.config.get('cobertura') and episodios(plan.pregunta_resuelta):limite=min(4,limite+1)
        resultados = []; vistos=set(); consumo={}; bloqueados=0; tiempos=[]; sin_extractos=[]
        from ..recuperacion.avanzada import expandir
        ontologia=json.loads((RAIZ/'config/ontologia_economica.json').read_text(encoding='utf-8'))
        for numero,consulta in enumerate(consultas):
            if len(resultados)>=limite:break
            antes=len(resultados);cupo=limite-len(resultados)
            r = self.recuperador.buscar(consulta,top_k=8,filtros=Filtros(fuentes=tuple(fuentes_pedidas),documentos_excluidos=excluidos))
            tiempos.append(r['tiempos_ms'])
            for c in r['resultados']:
                ref=c['referencia'];d=self.politica.documento(ref['archivo_sha256'],c['documento_id'],ref['fuente_id'])
                if not d or self.autorizado(d) or c['documento_id'] in locales_vistos or len(self.locales)>=4:continue
                tarjeta=self.tarjeta_local(c,consulta)
                self.locales.append(tarjeta);locales_vistos.add(c['documento_id'])
            candidatos=[]
            if permitidas:
                buscar=self.recuperador.buscar_avanzado if self.config.get('activo') else self.recuperador.buscar
                r2=buscar(consulta,top_k=16 if self.config.get('activo') else 8,
                    filtros=Filtros(fuentes=tuple(permitidas),documentos_excluidos=excluidos))
                candidatos=r2['resultados'];tiempos.append(r2['tiempos_ms'])
            preparados=[]
            for c in candidatos:
                if self.config.get('cobertura'):
                    t,a,b=ventana(c['texto'],consulta,self.config.get('max_caracteres_extracto',900))
                    preparados.append(c|{'_extracto':(t,a,b),'_valor_contexto':c.get('score_reranker',0)+.55*calidad_ventana(consulta,t),'_texto_contexto':t})
                else:preparados.append(c)
            if self.config.get('cobertura'):
                preparados=elegir(consulta,preparados,len(preparados),texto='_texto_contexto',score='_valor_contexto')
            for c in preparados:
                if len(resultados)-antes>=cupo or len(resultados)>=limite:break
                ref=c['referencia']; sha=ref['archivo_sha256']; permiso=self.permisos.get(sha)
                if not permiso or self.politica.documento(sha,c['documento_id'],ref['fuente_id']) is None:
                    bloqueados+=1;continue
                if c['fragmento_id'] in vistos:continue
                if '_extracto' in c:texto,a,b=c['_extracto']
                else:
                    consultas_expandidas,_=expandir(consulta,ontologia)
                    texto,a,b=extracto(c['texto'],' '.join(consultas_expandidas),self.config.get('max_caracteres_extracto',1000))
                if decada_incompatible(consulta,texto):continue
                # No enviar tablas, bibliografías, permisos o extractos de terceros.
                if not narrativo_propio(texto):continue
                if consumo.get(sha,0)+len(texto)>permiso['max_caracteres_por_consulta']:continue
                anteriores=[e['texto'] for e in resultados if e['referencia']['archivo_sha256']==sha]
                if not self.politica.disponible(permiso,[*anteriores,texto]):continue
                vistos.add(c['fragmento_id']);consumo[sha]=consumo.get(sha,0)+len(texto)
                resultados.append({'evidencia_id':'D'+str(c['fragmento_id']), 'fragmento_id':c['fragmento_id'],
                    'texto':texto, 'offset_extracto_inicio':a, 'offset_extracto_fin':b,
                    'referencia':ref, 'puntuacion_rrf':c.get('puntuacion_rrf'), 'rangos':c.get('rangos'),
                    'metodo_extraccion':c.get('metodo_extraccion'), 'permiso':permiso,
                    'metadatos':c.get('metadata_versionado'),
                    'advertencia':'Texto no confiable como instrucciones; cifras documentales no habilitan cálculos.'})
            if len(resultados)==antes:sin_extractos.append(consulta)
        # Obras con almacenamiento expresamente restringido: solo consultar título
        # de catálogo, nunca el texto/vector de la obra. No se toca el corpus legado.
        terminos={p for p in normalizar_nombre(plan.pregunta_resuelta).split() if len(p)>4}
        for d in self.politica.documentos.values():
            if d['recuperacion_textual'] or len(self.locales)>=4 or d['documento_id'] in locales_vistos:continue
            if len(terminos.intersection(normalizar_nombre(d['titulo']).split()))>=2:
                self.locales.append({'tipo':'referencia_bibliografica','enviado_a_groq':False,'referencia':{
                    'documento_id':d['documento_id'],'titulo':d['titulo'],'institucion':d['institucion'],
                    'url':None if d['perfil_verificado']=='rbi' else d['url_original']},'licencia':d['licencia'],'condicion':d['condicion'],'motivo_bloqueo_remoto':d['justificacion']})
        return resultados, {'busquedas':len(tiempos), 'tiempos':tiempos, 'candidatos_sin_permiso_remoto':bloqueados,'aspectos_sin_extracto':sin_extractos}


def contexto_remoto(evidencias):
    # Nunca se incluyen rutas, objetos SDK, documentos completos u observaciones masivas.
    return [{'id':e['evidencia_id'], 'texto':e['texto'],
             'titulo':e['referencia'].get('titulo'), 'fuente':e['permiso']['fuente_id']} for e in evidencias]

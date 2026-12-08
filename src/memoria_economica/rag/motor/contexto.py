"""Selección local, extractos acotados, permisos por hash y contexto no confiable."""
from __future__ import annotations

import json
import re
from ..ingesta.adquisicion import RAIZ
from ..recuperacion.buscador import Filtros
from ..almacenamiento.tipos import normalizar_nombre
from .permisos import PoliticaPermisos,narrativo_propio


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
    def __init__(self, recuperador):
        self.recuperador = recuperador
        self.politica=PoliticaPermisos()
        self.permisos={k:v for k,v in self.politica.documentos.items() if v['groq_extractos']}
        self.locales=[]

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
        self.politica.recargar()
        self.permisos={k:v for k,v in self.politica.documentos.items() if v['groq_extractos']}
        self.locales=[];locales_vistos=set()
        excluidos=tuple(d['documento_id'] for d in self.politica.documentos.values() if not d['recuperacion_textual'])
        # La resolución de nombres de instituciones se realiza antes en el motor.
        fuentes_pedidas = list(fuentes)
        permitidas = sorted({v['fuente_id'] for v in self.permisos.values() if not v.get('saldo_previo_no_certificado') and (not fuentes_pedidas or v['fuente_id'] in fuentes_pedidas)})
        if len(plan.territorios)>1:
            consultas=[plan.pregunta_resuelta+' — '+t for t in plan.territorios]
        else:consultas=list(dict.fromkeys([plan.pregunta_resuelta, *plan.documentos]))[:3]
        resultados = []; vistos=set(); consumo={}; bloqueados=0; tiempos=[]; sin_extractos=[]
        for numero,consulta in enumerate(consultas):
            if len(resultados)>=4:break
            antes=len(resultados);cupo=max(1,(4-len(resultados))//(len(consultas)-numero))
            r = self.recuperador.buscar(consulta,top_k=8,filtros=Filtros(fuentes=tuple(fuentes_pedidas),documentos_excluidos=excluidos))
            candidatos = r['resultados']; tiempos.append(r['tiempos_ms'])
            for c in candidatos:
                ref=c['referencia'];d=self.politica.documento(ref['archivo_sha256'],c['documento_id'],ref['fuente_id'])
                if not d or d['groq_extractos'] or c['documento_id'] in locales_vistos or len(self.locales)>=4:continue
                tarjeta=self.tarjeta_local(c,consulta)
                self.locales.append(tarjeta);locales_vistos.add(c['documento_id'])
            # Buscar también dentro del corpus autorizado aunque los primeros ocho
            # tengan UN permiso: eso no garantiza pertinencia ni diversidad suficiente.
            for inicio in range(0,len(permitidas),100):
                r2 = self.recuperador.buscar(consulta,top_k=8,filtros=Filtros(fuentes=tuple(permitidas[inicio:inicio+100]),documentos_excluidos=excluidos))
                candidatos += r2['resultados']; tiempos.append(r2['tiempos_ms'])
            for c in candidatos:
                if len(resultados)-antes>=cupo or len(resultados)>=4:break
                ref=c['referencia']; sha=ref['archivo_sha256']; permiso=self.permisos.get(sha)
                if not permiso or self.politica.documento(sha,c['documento_id'],ref['fuente_id']) is None:
                    bloqueados+=1;continue
                if c['fragmento_id'] in vistos:continue
                texto,a,b=extracto(c['texto'],consulta)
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

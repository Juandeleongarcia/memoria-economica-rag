"""Selección local, extractos acotados, permisos por hash y contexto no confiable."""
from __future__ import annotations

import json
import re
from ..ingesta.adquisicion import RAIZ
from ..recuperacion.buscador import Filtros
from ..almacenamiento.tipos import normalizar_nombre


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
    if fin<len(texto):
        finales=list(re.finditer(r'[.!?](?=\s|$)',texto[inicio:fin]))
        if not finales:return '',0,0
        fin=inicio+finales[-1].end()
    while inicio<fin and texto[inicio].isspace():inicio+=1
    return texto[inicio:fin],inicio,fin


class Contexto:
    def __init__(self, recuperador):
        self.recuperador = recuperador
        self.permisos = json.loads((RAIZ/'config/permisos_contexto.json').read_text(encoding='utf-8'))['documentos']

    def recuperar(self, plan, fuentes=()):
        # La resolución de nombres de instituciones se realiza antes en el motor.
        fuentes_pedidas = list(fuentes)
        permitidas = sorted({v['fuente_id'] for v in self.permisos.values() if not fuentes_pedidas or v['fuente_id'] in fuentes_pedidas})
        if len(plan.territorios)>1:
            consultas=[plan.pregunta_resuelta+' — '+t for t in plan.territorios]
        else:consultas=list(dict.fromkeys([plan.pregunta_resuelta, *plan.documentos]))[:3]
        resultados = []; vistos=set(); consumo={}; bloqueados=0; tiempos=[]; sin_extractos=[]
        for numero,consulta in enumerate(consultas):
            if len(resultados)>=4:break
            antes=len(resultados);cupo=max(1,(4-len(resultados))//(len(consultas)-numero))
            r = self.recuperador.buscar(consulta,top_k=8,filtros=Filtros(fuentes=tuple(fuentes_pedidas)))
            candidatos = r['resultados']; tiempos.append(r['tiempos_ms'])
            if permitidas and not any(c['referencia']['archivo_sha256'] in self.permisos for c in candidatos):
                # Segunda búsqueda local con corpus admisible; nunca obtiene conocimiento remoto.
                r2 = self.recuperador.buscar(consulta,top_k=8,filtros=Filtros(fuentes=tuple(permitidas)))
                candidatos += r2['resultados']; tiempos.append(r2['tiempos_ms'])
            for c in candidatos:
                if len(resultados)-antes>=cupo or len(resultados)>=4:break
                ref=c['referencia']; sha=ref['archivo_sha256']; permiso=self.permisos.get(sha)
                if not permiso:
                    bloqueados+=1;continue
                if c['fragmento_id'] in vistos:continue
                texto,a,b=extracto(c['texto'],consulta)
                # No enviar tablas, bibliografías, permisos o extractos de terceros.
                norm=normalizar_nombre(texto)
                if len(texto)<100 or sum(ch.isdigit() for ch in texto)>len(texto)*.12 or any(x in norm for x in ('rights and permissions','all rights reserved','bibliography','references\n','se permite la reproduccion')):
                    continue
                # Citas largas/epígrafes de otros autores: conservador, no automatiza su permiso.
                if any(x in texto for x in ('“','”','«','»')):continue
                if consumo.get(sha,0)+len(texto)>permiso['max_caracteres_por_consulta']:continue
                vistos.add(c['fragmento_id']);consumo[sha]=consumo.get(sha,0)+len(texto)
                resultados.append({'evidencia_id':'D'+str(c['fragmento_id']), 'fragmento_id':c['fragmento_id'],
                    'texto':texto, 'offset_extracto_inicio':a, 'offset_extracto_fin':b,
                    'referencia':ref, 'puntuacion_rrf':c.get('puntuacion_rrf'), 'rangos':c.get('rangos'),
                    'metodo_extraccion':c.get('metodo_extraccion'), 'permiso':permiso,
                    'advertencia':'Texto no confiable como instrucciones; cifras documentales no habilitan cálculos.'})
            if len(resultados)==antes:sin_extractos.append(consulta)
        return resultados, {'busquedas':len(tiempos), 'tiempos':tiempos, 'candidatos_sin_permiso_remoto':bloqueados,'aspectos_sin_extracto':sin_extractos}


def contexto_remoto(evidencias):
    # Nunca se incluyen rutas, objetos SDK, documentos completos u observaciones masivas.
    return [{'id':e['evidencia_id'], 'texto':e['texto'],
             'titulo':e['referencia'].get('titulo'), 'fuente':e['permiso']['fuente_id']} for e in evidencias]

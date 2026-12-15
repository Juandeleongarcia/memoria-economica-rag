"""Respaldo extractivo conservador. No confunde validación léxica con entailment."""
import re
from .simple import validar_contexto_local
from ..recuperacion.lexico import normalizar

def respuesta_extractiva(pregunta,evidencias,recuperador,politica):
    payload=[{'id':e['evidencia_id'],'texto':e['texto'],'titulo':e['referencia']['titulo']} for e in evidencias]
    validar_contexto_local(payload,recuperador,politica,reservar=True)
    if not evidencias:return 'No dispongo de evidencia suficiente para responder'
    blocks=['Evidencias documentales literales (idioma original; cobertura parcial):']
    for e in evidencias:blocks.append('«'+e['texto']+'» ['+e['evidencia_id']+']')
    blocks.append('Estos pasajes permiten comprobar la información localizada; no constituyen una explicación completa ni acreditan por sí solos todas las relaciones solicitadas.')
    return '\n\n'.join(blocks)

def conservar_literal(texto,evidencias):
    """Prueba suficiente muy conservadora; no certifica traducciones ni paráfrasis."""
    keep=[]
    for block in texto.split('\n\n'):
        match=re.fullmatch(r'(.*?)\s*\[(D\d+)\]',block.strip(),re.S)
        if not match:continue
        e=next((e for e in evidencias if e['evidencia_id']==match[2]),None)
        if e:
            sentences=[normalizar(s) for s in re.split(r'(?<=[.!?])\s+|\n+',e['texto']) if s.strip()]
            if normalizar(match[1]) in sentences or normalizar(match[1])==normalizar(e['texto']):keep.append(block)
    return '\n\n'.join(keep)

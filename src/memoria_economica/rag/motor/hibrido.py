"""Respaldo extractivo conservador. No confunde validación léxica con entailment."""
import re
from .simple import validar_contexto_local
from ..recuperacion.lexico import normalizar

def respuesta_extractiva(pregunta,evidencias,recuperador,politica):
    if not evidencias:return 'No dispongo de evidencia suficiente para responder'
    payload=[{'id':e['evidencia_id'],'texto':e['texto'],'titulo':e['referencia']['titulo']} for e in evidencias]
    validar_contexto_local(payload,recuperador,politica,reservar=True)
    if not evidencias:return 'No dispongo de evidencia suficiente para responder'
    blocks=['Evidencias documentales literales (idioma original; cobertura parcial):']
    for e in evidencias:blocks.append('«'+e['texto']+'» ['+e['evidencia_id']+']')
    blocks.append('Estos pasajes permiten comprobar la información localizada; no constituyen una explicación completa ni acreditan por sí solos todas las relaciones solicitadas.')
    return '\n\n'.join(blocks)

def pertinentes(pregunta,evidencias):
    """Filtro temático conservador; no certifica que un pasaje responda por completo."""
    import json,math
    from ..recuperacion.bilingue import PlanificadorBilingue,periodos_textuales
    from ..recuperacion.explicativa import DIR,RAIZ
    from ..recuperacion.seleccion_conceptual import menciona
    planner=PlanificadorBilingue(RAIZ/'config/lexico_bilingue_ampliado.json')
    units=[json.loads(line) for line in (DIR/'unidades.jsonl').read_text(encoding='utf-8').splitlines()]
    groups=planner.plan(pregunta)['grupos'];weighted=[]
    rhetoric=r'combat|contrib|afect|politic|policy|factor|effect|caus|measure|compar|differ|expli|papel'
    for group in groups:
        if any(re.search(rhetoric,t) for t in group):continue
        docs={u['documento_id'] for u in units if menciona(u['texto']+' '+u['referencia']['titulo'],group)}
        if docs:weighted.append((len(docs),group))
    if not weighted:return []
    minimum=min(n for n,g in weighted);salient=[g for n,g in weighted if n==minimum]
    # Respaldo adicional desde unidades canónicas del índice explicativo, no solo
    # desde el contexto ya compactado de Qwen. No usa golds ni selección manual.
    from ..recuperacion.explicativa import PoliticaExplicativa
    policy=PoliticaExplicativa();pool=list(evidencias);known={int(e['fragmento_id']) for e in pool}
    for u in units:
        if u['fragmento_id'] in known or not any(menciona(u['referencia']['titulo'],g) for g in salient):continue
        ref=u['referencia'];p=policy.documento(ref['archivo_sha256'],u['documento_id'],ref['fuente_id'])
        if not p or not p.get('llm_local_extractos') or not p['recuperacion_textual']:continue
        pool.append({'fragmento_id':u['fragmento_id'],'evidencia_id':'D'+str(u['fragmento_id']),'texto':u['texto'],'referencia':ref,'permiso':p,'offset_extracto_inicio':0,'offset_extracto_fin':len(u['texto'])})
    mechanisms=r'\b(?:when|because|instead|therefore|result|enable\w*|led|caus\w*|increas\w*|reduc\w*|loan\w*|reform\w*|adopt\w*)\b'
    pool.sort(key=lambda e:-(sum(len(re.findall(re.escape(t),normalizar(e['texto']))) for g in salient for t in g)+len(re.findall(mechanisms,normalizar(e['texto'])))))
    periods=periodos_textuales(pregunta);out=[];books={};total=0
    for e in pool:
        if not any(menciona(e['texto']+' '+e['referencia']['titulo'],g) for g in salient):continue
        years=list(map(int,re.findall(r'\b(?:19|20)\d{2}\b',e['texto'])))
        if periods and years and not any(a<=y<=b for a,b in periods for y in years):continue
        tokens=set(normalizar(e['texto']).split())
        if any(len(tokens&set(normalizar(s['texto']).split()))/max(1,len(tokens|set(normalizar(s['texto']).split())))>.6 for s in out):continue
        key=e['referencia']['archivo_sha256'];n=len(e['texto']);p=e['permiso']
        if total+n>3200 or books.get(key,0)+n>p['max_caracteres_por_consulta']:continue
        if not policy.disponible(p,[s['texto'] for s in out if s['referencia']['archivo_sha256']==key]+[e['texto']]):continue
        out.append(e);total+=n;books[key]=books.get(key,0)+n
        if len(out)==4:break
    return out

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

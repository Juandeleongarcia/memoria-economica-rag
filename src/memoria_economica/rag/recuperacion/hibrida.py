"""Recuperación por aspectos, sin respuestas ni IDs de evaluación."""
import re
from collections import Counter
from .lexico import normalizar

def facetas(q):
    n=normalizar(q);out=[]
    for pattern,label,terms in [('causas|factores|por que','causas','causes factors origins'),
        ('politic|reformas|combatir|medidas','políticas','policy measures reforms response'),
        ('consecuen|impact|afect|papel','efectos','effects consequences mechanisms')]:
        if re.search(pattern,n):out.append((label,q+' '+terms))
    years=list(dict.fromkeys(re.findall(r'\b(?:19|20)\d{2}\b',q)))
    if re.search('compar|diferenc',n) and len(years)==2:
        out.extend((y,q.replace(other,' ')) for y,other in (years,years[::-1]))
    return out[:3] or [('pregunta',q)]

def recuperar(q,base,corpus):
    lists=[('corpus principal',base)];diag=[]
    for label,query in facetas(q):
        ev,d=corpus.buscar(query);lists.append((label,ev));diag.append({'aspecto':label,'consulta':query,'detalle':d})
    selected=[];books=Counter();total=0;seen=set()
    # Cada aspecto recibe turno antes de completar por relevancia dentro de su rama.
    for rank in range(4):
        for label,items in lists:
            if rank>=len(items):continue
            e=items[rank];text=e['texto'];ref=e['referencia'];p=corpus.policy.documento(ref['archivo_sha256'],int(ref['documento_id']),ref['fuente_id'])
            if not p or not p.get('llm_local_extractos',p['groq_extractos']) or p.get('saldo_previo_no_certificado'):continue
            if normalizar(text) in seen or any(normalizar(text) in normalizar(s['texto']) or normalizar(s['texto']) in normalizar(text) for s in selected):continue
            if total+len(text)>3200 or books[ref['archivo_sha256']]+len(text)>p['max_caracteres_por_consulta']:continue
            if not corpus.policy.disponible(p,[s['texto'] for s in selected if s['referencia']['archivo_sha256']==ref['archivo_sha256']]+[text]):continue
            selected.append(e);seen.add(normalizar(text));total+=len(text);books[ref['archivo_sha256']]+=len(text)
            if len(selected)==4:return selected,{'facetas':diag,'seleccion_por_turnos':True}
    return selected,{'facetas':diag,'seleccion_por_turnos':True}

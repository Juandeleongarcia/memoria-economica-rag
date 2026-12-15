"""Compactación literal que conserva unidades explicativas y episodios solicitados."""
import re
from ..recuperacion.lexico import normalizar
from ..recuperacion.cobertura import oraciones,calidad_ventana,elegir,perfil


def conservar(pregunta,evidencias,presupuesto=3600):
    """No volver a compactar fragmentos ya acotados y autorizados por recuperación.

    El presupuesto es un límite operativo, no un objetivo de longitud. Si falta
    espacio, mantener unidades contiguas completas; no mezclar o reescribir texto.
    """
    selected={};size=0;omitted=[]
    for e in evidencias:
        text=e['texto'];remaining=presupuesto-size
        if len(text)>remaining:
            spans=list(oraciones(text))
            ends=[b for a,b in spans if b<=remaining]
            if not ends:omitted.append(e['id']);continue
            text=text[:max(ends)].strip()
        if len(text)<30:omitted.append(e['id']);continue
        if any(text==p['texto'] for p in selected.values()):continue
        selected['P'+str(len(selected)+1)]={'texto':text,'evidencia_id':e['id'],'titulo':e['titulo']}
        size+=len(text)
    return selected,{'seleccionados':len(selected),'caracteres':size,
        'presupuesto_caracteres':presupuesto,'evidencias_omitidas':omitted,
        'criterio':'Fragmentos literales sin segunda selección temática ni exclusión por múltiples fechas.'}


def seleccionar(pregunta,evidencias,presupuesto=1400):
    candidates=[];seen=set()
    for rank,e in enumerate(evidencias):
        spans=list(oraciones(e['texto']))
        for i,(a,b) in enumerate(spans):
            end=b
            if i+1<len(spans) and spans[i+1][1]-a<=650:
                candidate=e['texto'][a:spans[i+1][1]]
                # Mantener antecedentes, pero no fusionar cronologías distintas
                # en una unidad que el modelo pueda confundir causalmente.
                if len(set(re.findall(r'\b(?:18|19|20)\d{2}\b',candidate)))<=1:end=spans[i+1][1]
            sentence=e['texto'][a:end].strip()
            if not 30<=len(sentence)<=650 or normalizar(sentence) in seen:continue
            if re.search(r'\b(?:present|current|presente|actual) (?:crisis|recession|crisis|recesion)\b',normalizar(sentence)) and not re.search(r'actual|presente|hoy',normalizar(pregunta)):continue
            seen.add(normalizar(sentence))
            candidates.append({'texto':sentence,'evidencia_id':e['id'],'titulo':e['titulo'],
                'score':calidad_ventana(pregunta,sentence)-.15*rank,'rango_documental':rank,'orden':i})
            if end!=b:
                single=e['texto'][a:b].strip()
                if 30<=len(single)<=650 and normalizar(single) not in seen:
                    seen.add(normalizar(single));candidates.append({'texto':single,'evidencia_id':e['id'],
                        'titulo':e['titulo'],'score':calidad_ventana(pregunta,single)-.15*rank,
                        'rango_documental':rank,'orden':i})
    selected=elegir(pregunta,candidates,6,score='score',max_caracteres=presupuesto)
    cleaned=[]
    for p in selected:
        if any(p['evidencia_id']==q['evidencia_id'] and p['texto'] in q['texto'] for q in cleaned):continue
        cleaned=[q for q in cleaned if not(q['evidencia_id']==p['evidencia_id'] and q['texto'] in p['texto'])]
        cleaned.append(p)
    covered=set().union(*(perfil(pregunta,p['texto'])[1] for p in cleaned)) if cleaned else set()
    return {'P'+str(i):p for i,p in enumerate(cleaned,1)}, {'candidatos':len(candidates),
        'seleccionados':len(cleaned),'caracteres':sum(len(p['texto']) for p in cleaned),
        'presupuesto_caracteres':presupuesto,'episodios_con_mencion':sorted(covered),
        'limite':'Unidades literales completas; presupuesto de caracteres, no tokens exactos de Qwen. Las etiquetas de búsqueda no certifican hechos.'}

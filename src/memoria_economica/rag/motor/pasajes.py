"""Presupuesto de oraciones completas, diversidad y cita canónica; cero generación."""
import json,re
from ..ingesta.adquisicion import RAIZ
from ..recuperacion.lexico import normalizar,VACIAS
from ..recuperacion.avanzada import expandir


def seleccionar(pregunta,evidencias,presupuesto=1400):
    ontology=json.loads((RAIZ/'config/ontologia_economica.json').read_text(encoding='utf-8'))
    queries,_=expandir(pregunta,ontology)
    terms={w for w in normalizar(' '.join(queries)).split() if w not in VACIAS and len(w)>2}
    candidates=[];seen=set()
    for rank,e in enumerate(evidencias):
        for offset,m in enumerate(re.finditer(r'.+?[.!?](?=\s|$)',e['texto'],re.S)):
            sentence=m.group().strip();canonical=normalizar(sentence)
            if not 30<=len(sentence)<=400 or canonical in seen:continue
            seen.add(canonical);overlap=len(terms&set(canonical.split()))
            n=normalizar(pregunta)
            if re.search(r'compar|diferenc',n) and re.search(r'\b(?:unlike|whereas|contrast|difference|different|compared|diferencia|distinto|mientras)\b',canonical):overlap+=2
            if re.search(r'politic|medidas|adopt',n) and re.search(r'\b(?:adopted|introduced|implemented|adoptaron|aplicaron|implanto|establecio)\b',canonical):overlap+=2
            candidates.append({'texto':sentence,'evidencia_id':e['id'],'titulo':e['titulo'],
                'faceta':e.get('faceta'),'score':overlap,'rango_documental':rank,'orden':offset})
    candidates.sort(key=lambda p:(-p['score'],p['rango_documental'],p['orden']))
    selected=[];used=0;documents=set()
    facetas=set()
    for p in candidates:
        if not p['faceta'] or p['faceta'] in facetas or used+len(p['texto'])>presupuesto:continue
        selected.append(p);used+=len(p['texto']);documents.add(p['evidencia_id']);facetas.add(p['faceta'])
    # Una oración de cada evidencia, si cabe; después completar por pertinencia.
    for diverse in (True,False):
        for p in candidates:
            if p in selected or (diverse and p['evidencia_id'] in documents):continue
            if used+len(p['texto'])>presupuesto:continue
            selected.append(p);used+=len(p['texto']);documents.add(p['evidencia_id'])
    return {'P'+str(i):p for i,p in enumerate(selected,1)}, {'candidatos':len(candidates),'seleccionados':len(selected),'caracteres':used,'presupuesto_caracteres':presupuesto,'limite':'Presupuesto de caracteres, no tokenización exacta Qwen; solo oraciones completas, metadatos no certifican pertinencia.'}

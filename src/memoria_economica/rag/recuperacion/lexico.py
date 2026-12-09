"""Expansión bilingüe acotada y expresiones FTS literales; nunca SQL del usuario."""
from __future__ import annotations
import json
import re
import unicodedata
from functools import lru_cache
from ..ingesta.adquisicion import RAIZ

VACIAS=set('a al algo ante como con cual cuales cuando de del desde donde durante e el ella ellos en entre era es esta este estos fue ha hacia hasta hay how in is la las le lo los me mi o of on para por que qué se si sin sobre son su sus te the to tras un una unos unas what when where which who why y and or not explica explicar describe describir compara comparar factores contribuyeron adoptaron cuales cómo causas consecuencias economía económica económico economic historia history'.split())


@lru_cache(maxsize=512)
def normalizar(texto):
    s=''.join(c for c in unicodedata.normalize('NFKD',texto.casefold()) if not unicodedata.combining(c))
    return ' '.join(re.findall(r'[^\W_]+',s,flags=re.UNICODE))


def literal(texto):return '"'+texto.replace('"','""')+'"'


def consulta_fts(texto):
    if not isinstance(texto,str) or len(texto)>6000 or '\x00' in texto:raise ValueError('Consulta léxica inválida o demasiado larga')
    consulta=normalizar(texto);residuo=' '+consulta+' ';grupos=[];usados=set()
    config=json.loads((RAIZ/'config/alias_recuperacion.json').read_text(encoding='utf-8'))
    # Primero expresiones largas, evitando que un alias contenido elimine otro.
    for variantes in sorted(config['grupos'],key=lambda g:-max(len(normalizar(a)) for a in g)):
        coincidencias=[normalizar(v) for v in variantes if ' '+normalizar(v)+' ' in ' '+consulta+' ']
        if coincidencias and len(grupos)<10:
            alternativas=list(dict.fromkeys(normalizar(v) for v in variantes))[:6]
            clave=tuple(alternativas)
            if clave not in usados:grupos.append('('+' OR '.join(literal(v) for v in alternativas)+')');usados.add(clave)
            for v in sorted(coincidencias,key=len,reverse=True):residuo=residuo.replace(' '+v+' ',' ')
    palabras=list(dict.fromkeys(p for p in residuo.split() if p not in VACIAS))[:16]
    if palabras:grupos.append('('+' AND '.join(literal(p) for p in palabras)+')')
    return ' OR '.join(grupos),{'grupos_expandidos':len(grupos)-(1 if palabras else 0),'terminos_residuales':palabras,'version_alias':config['version']}

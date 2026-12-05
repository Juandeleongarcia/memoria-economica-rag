"""Chunking E5 medido con su tokenizador fijado; nunca carga pesos."""
from __future__ import annotations

import hashlib
import json
import re
from functools import lru_cache

from tokenizers import Tokenizer

from ..ingesta.adquisicion import RAIZ,huella
from .tipos import identidad


@lru_cache(maxsize=1)
def fragmentador_local(configuracion_json):
    """Una sola copia del vocabulario por configuración y proceso."""
    return Fragmentador(json.loads(configuracion_json))


class Fragmentador:
    def __init__(self,config=None):
        self.config=config or json.loads((RAIZ/'config/tokenizador_e5.json').read_text(encoding='utf-8'))
        ruta=RAIZ/self.config['ruta_local']
        if not ruta.is_file() or huella(ruta)!=self.config['sha256']:raise ValueError('Tokenizador E5 ausente o hash incorrecto; preparar explícitamente solo vocabulario')
        self.t=Tokenizer.from_file(str(ruta));self.t.no_truncation();self.t.no_padding();self.huella=identidad('fragmentador-2',self.config)

    def contar(self,texto):return len(self.t.encode(texto).ids)

    def contexto(self,titulo,seccion):
        s=f'{titulo}\n{seccion}'.strip();e=self.t.encode(s,add_special_tokens=False)
        if len(e.ids)>self.config['contexto_max_tokens']:s=s[:e.offsets[self.config['contexto_max_tokens']-1][1]]
        return 'passage: '+s+'\n'

    def generar(self,paginas,titulo):
        # Un documento a la vez; texto y offsets acotados por obra, no por corpus.
        texto='';tramos=[];secciones=[];ultima=''
        for p in paginas:
            if p['estado']!='util' or not p['limpio'].strip():continue
            inicio=len(texto);texto+=p['limpio']+'\n\n';tramos.append((inicio,len(texto)-2,p))
            for m in re.finditer(r'(?m)^([^\n]{4,150})$',p['limpio']):
                s=m.group(1).strip()
                if (re.match(r'^(?:chapter|cap[ií]tulo|section|secci[oó]n|[IVX]{1,6}[. ]|\d{1,2}[. ])',s,re.I) or s.isupper()) and len(s.split())<=22:
                    secciones.append((inicio+m.start(),s))
        if not texto.strip():return
        e=self.t.encode(texto,add_special_tokens=False);offsets=e.offsets;n=len(offsets);inicio=0;ordinal=0;si=0;vistos={}
        while inicio<n:
            a=offsets[inicio][0]
            while si<len(secciones) and secciones[si][0]<=a:ultima=secciones[si][1];si+=1
            prefijo=self.contexto(titulo,ultima);fin=min(n,inicio+self.config['objetivo_tokens_cuerpo'])
            # Favorecer párrafo, luego final de frase. Dividir párrafos largos por tokens.
            if fin<n:
                b=offsets[fin-1][1];lo=offsets[min(fin-1,inicio+int((fin-inicio)*0.7))][0]
                cortes=list(re.finditer(r'\n\s*\n|[.!?][ \n]',texto[lo:b]))
                if cortes:
                    corte=lo+cortes[-1].end()
                    while fin>inicio+1 and offsets[fin-1][1]>corte:fin-=1
            if n-fin<self.config['min_tokens_fragmento'] and self.contar(prefijo+texto[a:offsets[-1][1]])<=self.config['max_tokens_fragmento']:fin=n
            cuerpo=texto[a:offsets[fin-1][1]].strip();entrada=prefijo+cuerpo
            while self.contar(entrada)>self.config['max_tokens_fragmento']:
                fin-=1;cuerpo=texto[a:offsets[fin-1][1]].strip();entrada=prefijo+cuerpo
            b=offsets[fin-1][1];refs=[]
            for x,y,p in tramos:
                if x>=b:break
                if y>a:refs.append({'pagina':p['numero'],'inicio':max(0,a-x),'fin':min(y,b)-x,'metodo':p['metodo']})
            sha=hashlib.sha256(cuerpo.encode()).hexdigest()
            clave_deduplicacion=identidad(sha,prefijo)
            # Deduplicación exacta dentro del documento sin perder páginas de procedencia.
            # Un contexto de sección distinto puede cambiar el significado.
            if clave_deduplicacion in vistos:
                vistos[clave_deduplicacion]['referencias_adicionales'].extend(refs)
            else:
                frag={'ordinal':ordinal,'texto':cuerpo,'sha256':sha,'inicio':a,'fin':b,'seccion':ultima,'tokens':self.contar(entrada),'entrada_e5':entrada,'referencias':refs,'referencias_adicionales':[]}
                vistos[clave_deduplicacion]=frag;ordinal+=1
            if fin==n:break
            inicio=max(inicio+1,fin-self.config['solapamiento_tokens'])
        yield from vistos.values()

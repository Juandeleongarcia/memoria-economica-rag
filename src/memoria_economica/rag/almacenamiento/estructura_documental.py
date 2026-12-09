"""Proyección JSONL local y fragmentación experimental sin reescribir originales."""
import hashlib
import re
from .fragmentacion import Fragmentador


def normalizar_busqueda(texto):
    # No adivinar si un guion duro corresponde a un compuesto o a una partición.
    texto=texto.replace('\u00ad\n','').replace('\u00ad','')
    return re.sub(r'\s+',' ',texto).strip()


def proyectar(fragmento,documento,tipo_documento=None):
    ref=fragmento['referencia']
    return {'version':2,'fragmento_id':str(fragmento['fragmento_id']),'documento_id':str(fragmento['documento_id']),
        'texto_original':fragmento['texto'],'texto_busqueda':normalizar_busqueda(fragmento['texto']),
        'titulo':ref['titulo'],'seccion':fragmento.get('seccion') or None,'autor':ref.get('autor'),
        'institucion':ref.get('institucion'),'pagina':{'inicio':fragmento['pagina_inicio'],'fin':fragmento['pagina_fin']},
        'idioma':fragmento['idioma'],'tipo_documento':tipo_documento,'documento':documento,'url':ref.get('url'),
        'procedencia':{'archivo_sha256':ref['archivo_sha256'],'texto_sha256':fragmento['sha256_texto'],
            'referencia_tipo':ref.get('referencia_tipo'),'lineas':{'inicio':ref.get('linea_inicio'),'fin':ref.get('linea_fin')},
            'offset_inicio':fragmento['offset_inicio'],'offset_fin':fragmento['offset_fin'],'paginas_offsets':ref.get('paginas_offsets',[]),
            'metodo_extraccion':fragmento.get('metodo_extraccion'),'normalizacion':'solo búsqueda; offsets del texto canónico limpiado, no bytes del PDF; páginas desconocidas/HTML permanecen null'},
        'advertencia':'Metadatos editoriales no demuestran el país o periodo de cada afirmación. No usar tablas PDF para cálculos.'}


def por_parrafos(texto,documento_id,pagina,titulo,objetivo=160):
    """Párrafos canónicos, respaldo por tokens si son largos; no resumir ni perder palabras."""
    tokenizer=Fragmentador();prefix=tokenizer.contexto(titulo,'');ordinal=0
    for paragraph in re.finditer(r'\S(?:.*?\S)?(?=\n\s*\n|\Z)',texto,re.S):
        raw=paragraph.group();encoded=tokenizer.t.encode(raw,add_special_tokens=False)
        start=0
        while start<len(encoded.ids):
            end=min(start+objetivo,len(encoded.ids));a=paragraph.start()+encoded.offsets[start][0];b=paragraph.start()+encoded.offsets[end-1][1]
            original=texto[a:b];input_text=prefix+normalizar_busqueda(original)
            if tokenizer.contar(input_text)>448:raise ValueError('Entrada excesiva; no truncar')
            fid=hashlib.sha256(f'parrafos-v1:{documento_id}:{pagina}:{a}:{b}:{original}'.encode()).hexdigest()
            yield {'id':fid,'documento_id':str(documento_id),'pagina':pagina,'offset_inicio':a,'offset_fin':b,'texto_original':original,'texto_busqueda':normalizar_busqueda(original),'entrada_e5':input_text,'tokens':tokenizer.contar(input_text),'ordinal':ordinal}
            ordinal+=1
            if end==len(encoded.ids):break
            start=max(start+1,end-24)

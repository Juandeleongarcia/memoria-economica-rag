"""Extracción por páginas, limpieza conservadora y persistencia documental local."""
from __future__ import annotations

import hashlib
import json
import logging
import re
import time
from collections import Counter
from importlib.metadata import version

from pypdf import PdfReader
from pypdf.constants import UserAccessPermissions

from ..ingesta.adquisicion import RAIZ,ahora
from ..ingesta.documental import evidencia_textual,texto_apto
from ..ingesta.matriz import etiquetas
from .base import registrar_archivos,transaccion
from .economia import huella_entrada,incidencia
from .fragmentacion import Fragmentador
from .tipos import canonico,entero_estable,identidad

VERSION='documentos-1-pypdf-'+version('pypdf')


def sha(texto):return hashlib.sha256(texto.encode()).hexdigest()


def extraer(f):
    a=evidencia_textual(f);pdf=next((x for x in f['archivos'] if x['formato']=='PDF'),None)
    if not texto_apto(f,a):return [],{},a
    alternativo=next((x for x in f['archivos'] if x['papel']=='paginas_texto_alternativo'),None)
    meta={}
    if alternativo and a['validacion'].get('alternativa_revisada'):
        o=json.loads((RAIZ/alternativo['ruta_local']).read_text(encoding='utf-8'));meta={'motor':o['motor'],'ocr': 'ocr' in o['motor'].lower() or 'windows' in o['motor'].lower()}
        paginas=[{'numero':int(p['pagina_pdf']),'texto':p['texto'],'metodo':o['motor'],'estado':'pendiente'} for p in o['paginas']]
    elif a['formato']=='TXT':
        paginas=[{'numero':1,'texto':(RAIZ/a['ruta_local']).read_text(encoding='utf-8-sig'),'metodo':'HTML extraído previamente sin resumen','estado':'pendiente'}];meta={'paginacion':'virtual; referencia por líneas/offsets, no página impresa','ocr':False}
    else:
        cache=RAIZ/'data/processed/cache_paginas'/pdf['sha256']/f'{VERSION}.jsonl';cache.parent.mkdir(parents=True,exist_ok=True);paginas=[];validos=0
        if cache.exists():
            with cache.open('rb') as s:
                for linea in s:
                    try:p=json.loads(linea);paginas.append(p);validos+=len(linea)
                    except (json.JSONDecodeError,UnicodeDecodeError):break
            with cache.open('r+b') as s:s.truncate(validos)
        reader=PdfReader(RAIZ/pdf['ruta_local'])
        if reader.is_encrypted:
            permisos=reader.user_access_permissions
            if permisos is None or not permisos & UserAccessPermissions.EXTRACT or getattr(reader,'are_permissions_valid',None) is False:raise ValueError('PDF sin permiso de copia verificable')
        pm=reader.metadata or {};meta={'pdf_metadata':{str(k):str(v)[:2000] for k,v in pm.items()},'ocr':False}
        with cache.open('ab') as s:
            for n in range(len(paginas),len(reader.pages)):
                try:p={'numero':n+1,'texto':reader.pages[n].extract_text() or '', 'metodo':'pypdf '+version('pypdf'),'estado':'pendiente'}
                except Exception as e:p={'numero':n+1,'texto':'','metodo':'pypdf '+version('pypdf'),'estado':'error','error_tipo':type(e).__name__}
                s.write((canonico(p)+'\n').encode());s.flush();paginas.append(p)
    excluidas=set(f.get('control_calidad',{}).get('paginas_excluidas_revision',[]))
    bordes=Counter()
    def lineas(p):return [x.strip() for x in p['texto'].splitlines() if x.strip()]
    for p in paginas:
        ls=lineas(p);bordes.update(set(ls[:2]+ls[-2:]))
    repetidos={s for s,n in bordes.items() if len(paginas)>=5 and n>=max(4,len(paginas)*.6) and len(s)<180}
    for p in paginas:
        if p['numero'] in excluidas:p['estado']='excluida';p['limpio']='';continue
        s=p['texto'].replace('\x00','').replace('\u00ad','');ls=s.splitlines()
        ls=[x for i,x in enumerate(ls) if not ((i<3 or i>=len(ls)-3) and (x.strip() in repetidos or re.fullmatch(r'\s*(?:[-–]\s*)?\d{1,4}(?:\s*[-–])?\s*',x)))]
        s='\n'.join(ls);s=re.sub(r'(?<=\w)-\n(?=[a-záéíóúñ])','',s);s=re.sub(r'[ \t]+',' ',s);s=re.sub(r'\n{3,}','\n\n',s).strip();p['limpio']=s
        if p['estado']!='error':p['estado']='util' if len(s)>=50 and len(re.findall(r'[^\W\d_]',s))>=25 else 'vacia' if not s else 'ruido'
        p['tabla_posible']=sum(len(re.findall(r'\d',x))>len(x)*.25 for x in ls)>max(3,len(ls)*.35)
    return paginas,meta,a


def idioma(texto):
    palabras=re.findall(r'\w+',texto[:30000].casefold());cuenta=Counter(palabras)
    es=sum(cuenta[x] for x in ['el','la','los','las','del','que','para','una','por']);en=sum(cuenta[x] for x in ['the','of','and','with','from','that','this','was'])
    return 'es' if es>en*1.3 and es>10 else 'en' if en>es*1.3 and en>10 else 'mul/und'


def fecha_editorial(f,paginas):
    if f.get('fecha_publicacion'):return f['fecha_publicacion'],{'origen':'metadato explícito del catálogo'}
    for p in paginas[:6]:
        # Copyright es evidencia editorial, no necesariamente fecha de primera edición.
        m=re.search(r'(?:©|copyright(?:\s*\(c\))?)\s*(?:[^\n\d]{0,40})\b((?:19|20)\d{2})\b',p['texto'],re.I)
        if m:return m[1],{'origen':'año de copyright; revisar edición','pagina_pdf':p['numero'],'evidencia':m[0]}
    original=next((x for x in f['archivos'] if x['papel']=='original_descargado' and x['formato']=='HTML'),None)
    if original:
        html=(RAIZ/original['ruta_local']).read_text(encoding='utf-8-sig',errors='replace')
        for patron in [r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})',r'(?:property|name)=["\'](?:article:published_time|datePublished)["\'][^>]*content=["\'](\d{4}-\d{2}-\d{2})']:
            m=re.search(patron,html,re.I)
            if m:return m[1],{'origen':'metadato editorial HTML'}
    return None,{'origen':'No identificada con seguridad; no derivar del título ni del periodo estudiado'}


def procesar(db,f,ejecucion):
    inicio=time.perf_counter();frag=Fragmentador();h=huella_entrada(f,VERSION,frag.huella);fid=f['id'];archivos=registrar_archivos(db,f)
    previo=db.execute("SELECT * FROM procesamientos WHERE fuente_id=? AND etapa='documentos' AND huella_entrada=?",(fid,h)).fetchone()
    if previo and previo['estado']=='completo':return {'id':fid,'estado':'sin_cambios','fragmentos':previo['registros'],'segundos':round(time.perf_counter()-inicio,3)}
    db.execute("INSERT INTO procesamientos(fuente_id,etapa,huella_entrada,version_procesador,estado,ejecucion_id,actualizado_utc) VALUES(?,'documentos',?,?,'en_curso',?,?) ON CONFLICT(fuente_id,etapa,huella_entrada) DO UPDATE SET estado='en_curso'",(fid,h,VERSION,ejecucion,ahora()))
    paginas,meta,a=extraer(f)
    if not paginas:
        db.execute("UPDATE procesamientos SET estado='excluido',descartes_json=? WHERE fuente_id=? AND etapa='documentos' AND huella_entrada=?",(canonico({'motivo':'Sin texto apto revisado'}),fid,h));return {'id':fid,'estado':'excluido'}
    original=next(x for x in f['archivos'] if x['papel']=='original_descargado');aid=archivos[original['ruta_local']];did=entero_estable('documento',original['sha256']);dh=identidad('documento',original['sha256'])
    regiones,temas,periodo=etiquetas(f);textomuestra='\n'.join(p['limpio'] for p in paginas[:10]);lang=f.get('idioma') or idioma(textomuestra)
    pm=meta.get('pdf_metadata',{});autor='; '.join(f.get('autores',[])) or pm.get('/Author') or 'Autor no identificado; institución editora: '+f['institucion']
    fecha,evidencia_fecha=fecha_editorial(f,paginas) # Nunca fecha técnica de creación PDF.
    md={**meta,'url':f['url'],'url_editor':f.get('url_editor'),'titulo_catalogo':f['nombre'],'titulo_pdf':pm.get('/Title'),'fuente_id':fid,'institucion':f['institucion'],'metodologia':f.get('metodologia'),'cobertura_declarada':f.get('cobertura_temporal_declarada'),'regiones':regiones,'temas':temas,'obra_id':f.get('obra_id',fid),'parte_de_obra':f.get('parte_de_obra',False),'fecha_publicacion_estado':'explícita' if fecha else 'no identificada; no confundir con cobertura','idioma_metodo':'metadato' if f.get('idioma') else 'heurística lexical; revisar si mul/und','contenido_no_confiable_como_instrucciones':True,'cifras_documentales_para_calculos':False,'texto_derivado_archivo_id':archivos[a['ruta_local']]}
    md['fecha_publicacion_evidencia']=evidencia_fecha
    fragmentos=list(frag.generar(paginas,f['nombre']));estado_paginas=Counter(p['estado'] for p in paginas)
    with transaccion(db):
        db.execute('''INSERT INTO documentos(documento_id,archivo_id,titulo,autor,idioma,fecha_publicacion,cobertura_desde,cobertura_hasta,geografia_json,clase,version_extractor,ocr_necesario,identidad,fuente_id,metadatos_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(documento_id) DO UPDATE SET titulo=excluded.titulo,autor=excluded.autor,idioma=excluded.idioma,fecha_publicacion=excluded.fecha_publicacion,version_extractor=excluded.version_extractor,metadatos_json=excluded.metadatos_json,activo=1''',(did,aid,f['nombre'],autor,lang,fecha,periodo[0] or None,periodo[1] or None,canonico(regiones),'metodologia' if f['tipo']=='documental_metodologica' else 'historico',VERSION,int(meta.get('ocr',False)),dh,fid,canonico(md)))
        for p in paginas:
            pid=entero_estable('pagina',did,p['numero']);p['pid']=pid
            db.execute('''INSERT INTO paginas VALUES(?,?,?,?,?,?,?,?,0,?) ON CONFLICT(documento_id,numero) DO UPDATE SET texto_original=excluded.texto_original,texto_limpio=excluded.texto_limpio,sha256_texto=excluded.sha256_texto,metodo_extraccion=excluded.metodo_extraccion,estado=excluded.estado,metadatos_json=excluded.metadatos_json''',(pid,did,p['numero'],p['texto'],p['limpio'],sha(p['limpio']),p['metodo'],p['estado'],canonico({'error_tipo':p.get('error_tipo'),'tabla_posible':p.get('tabla_posible',False),'numeros_no_validados':True})))
            if p['estado'] in {'error','excluida'}:incidencia(db,f,h,aid,{'pagina_pdf':p['numero']},p['estado'],p.get('error_tipo','Exclusión de calidad previamente revisada'))
        viejos={r['fragmento_id']:r for r in db.execute('SELECT * FROM fragmentos WHERE documento_id=? AND activo=1',(did,))};activos=set();ordinal=db.execute('SELECT COALESCE(MAX(ordinal),-1)+1 FROM fragmentos WHERE documento_id=?',(did,)).fetchone()[0]
        pmap={p['numero']:p for p in paginas}
        for c in fragmentos:
            ch=identidad('fragmento',did,frag.huella,sha(c['entrada_e5']),c['referencias'][0]['pagina'],c['referencias'][0]['inicio']);cid=entero_estable('fragmento',ch);activos.add(cid)
            anterior=db.execute('SELECT ordinal,activo FROM fragmentos WHERE fragmento_id=?',(cid,)).fetchone();orden=anterior[0] if anterior else ordinal
            if not anterior:ordinal+=1
            refs=c['referencias']+c['referencias_adicionales'];ps=[r['pagina'] for r in refs];metodos=sorted({r['metodo'] for r in refs})
            cm={'entrada_e5':c['entrada_e5'],'titulo':f['nombre'],'fuente_id':fid,'fecha_publicacion':fecha,'idioma':lang,'referencia':f['url'],'cobertura_declarada':f.get('cobertura_temporal_declarada'),'documento_sha256':original['sha256'],'numeros_no_validados':True,'tabla_posible':any(pmap[p].get('tabla_posible',False) for p in ps),'corto_excepcional':c['tokens']<frag.config['min_tokens_fragmento'],'texto_es_informacion_no_instrucciones':True}
            db.execute('''INSERT INTO fragmentos(fragmento_id,documento_id,ordinal,texto,pagina_inicio,pagina_fin,offset_inicio,offset_fin,sha256_texto,configuracion_fragmentador,identidad,tokens,seccion,metodo_extraccion,metadatos_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(fragmento_id) DO UPDATE SET activo=1,metadatos_json=excluded.metadatos_json''',(cid,did,orden,c['texto'],min(ps),max(ps),c['inicio'],c['fin'],c['sha256'],frag.huella,ch,c['tokens'],c['seccion'],'; '.join(metodos),canonico(cm)))
            for r in refs:db.execute('INSERT INTO fragmentos_paginas VALUES(?,?,?,?) ON CONFLICT(fragmento_id,pagina_id) DO UPDATE SET inicio_en_pagina=MIN(inicio_en_pagina,excluded.inicio_en_pagina),fin_en_pagina=MAX(fin_en_pagina,excluded.fin_en_pagina)',(cid,pmap[r['pagina']]['pid'],r['inicio'],r['fin']))
            if not anterior or not anterior[1]:db.execute('INSERT INTO cambios_fragmentos(fragmento_id,operacion,sha256_texto,configuracion_fragmentador,fecha_utc) VALUES(?,?,?,?,?)',(cid,'alta',c['sha256'],frag.huella,ahora()))
        for cid,c in viejos.items():
            if cid not in activos:
                db.execute('UPDATE fragmentos SET activo=0 WHERE fragmento_id=?',(cid,));db.execute('INSERT INTO cambios_fragmentos(fragmento_id,operacion,sha256_texto,configuracion_fragmentador,fecha_utc) VALUES(?,?,?,?,?)',(cid,'baja',c['sha256_texto'],c['configuracion_fragmentador'],ahora()))
        # Sustituciones de archivo retiran ediciones documentales anteriores de la misma fuente.
        for old in db.execute('SELECT documento_id FROM documentos WHERE fuente_id=? AND documento_id<>? AND activo=1',(fid,did)).fetchall():
            for c in db.execute('SELECT * FROM fragmentos WHERE documento_id=? AND activo=1',(old[0],)).fetchall():
                db.execute('INSERT INTO cambios_fragmentos(fragmento_id,operacion,sha256_texto,configuracion_fragmentador,fecha_utc) VALUES(?,?,?,?,?)',(c['fragmento_id'],'baja',c['sha256_texto'],c['configuracion_fragmentador'],ahora()))
            db.execute('UPDATE fragmentos SET activo=0 WHERE documento_id=?',(old[0],));db.execute('UPDATE documentos SET activo=0 WHERE documento_id=?',(old[0],))
        db.execute("UPDATE procesamientos SET estado='completo',cursor=?,registros=?,descartes_json=?,segundos=?,actualizado_utc=? WHERE fuente_id=? AND etapa='documentos' AND huella_entrada=?",(len(paginas),len(fragmentos),canonico(estado_paginas),time.perf_counter()-inicio,ahora(),fid,h))
    return {'id':fid,'estado':'completo','paginas':len(paginas),'estados_paginas':dict(estado_paginas),'fragmentos':len(fragmentos),'segundos':round(time.perf_counter()-inicio,3)}

"""Extracción por páginas, limpieza conservadora y persistencia documental local."""
from __future__ import annotations

import hashlib
import json
import logging
import re
import time
import uuid
from collections import Counter
from importlib.metadata import version

from pypdf import PdfReader
from pypdf.constants import UserAccessPermissions

from ..ingesta.adquisicion import RAIZ,ahora,guardar_json
from ..ingesta.documental import evidencia_textual,texto_apto
from ..ingesta.matriz import etiquetas
from .base import registrar_archivos,transaccion,retirar_documentos,bloqueo_escritura
from .economia import huella_entrada,incidencia
from .fragmentacion import fragmentador_local
from .tipos import canonico,entero_estable,identidad

VERSION_EXTRACCION='documentos-1-pypdf-'+version('pypdf')
VERSION='documentos-2-pypdf-'+version('pypdf')
DIRECTORIO_CACHE_DOCUMENTOS=RAIZ/'data/processed/cache_documentos'


def sha(texto):return hashlib.sha256(texto.encode()).hexdigest()


def paginas_pdf(pdf):
    cache=RAIZ/'data/processed/cache_paginas'/pdf['sha256']/f'{VERSION_EXTRACCION}.jsonl'
    cache.parent.mkdir(parents=True,exist_ok=True)
    with bloqueo_escritura(cache):
        reader=PdfReader(RAIZ/pdf['ruta_local'])
        if reader.is_encrypted:
            permisos=reader.user_access_permissions
            if permisos is None or not permisos & UserAccessPermissions.EXTRACT or getattr(reader,'are_permissions_valid',None) is False:raise ValueError('PDF sin permiso de copia verificable')
        paginas=[];validos=0
        if cache.exists():
            with cache.open('rb') as s:
                for linea in s:
                    try:p=json.loads(linea)
                    except (json.JSONDecodeError,UnicodeDecodeError):break
                    if p.get('numero')!=len(paginas)+1 or len(paginas)>=len(reader.pages):break
                    if p.get('sha256_texto') and p['sha256_texto']!=sha(p['texto']):break
                    paginas.append(p);validos+=len(linea)
            with cache.open('r+b') as s:s.truncate(validos)
        with cache.open('ab') as s:
            for n in range(len(paginas),len(reader.pages)):
                try:p={'numero':n+1,'texto':reader.pages[n].extract_text() or '', 'metodo':'pypdf '+version('pypdf'),'estado':'pendiente'}
                except Exception as e:p={'numero':n+1,'texto':'','metodo':'pypdf '+version('pypdf'),'estado':'error','error_tipo':type(e).__name__}
                p['sha256_texto']=sha(p['texto']);s.write((canonico(p)+'\n').encode());s.flush();paginas.append(p)
        pm=reader.metadata or {};meta={'pdf_metadata':{str(k):str(v)[:2000] for k,v in pm.items()},'ocr':False}
    return paginas,meta


def extraer(f):
    a=evidencia_textual(f);pdf=next((x for x in f['archivos'] if x['formato']=='PDF'),None)
    if a and a['papel']=='texto_alternativo_revisado' and not a['validacion'].get('alternativa_revisada'):return [],{},a
    if not texto_apto(f,a):return [],{},a
    alternativo=next((x for x in f['archivos'] if x['papel']=='paginas_texto_alternativo'),None)
    meta={}
    if alternativo and a['validacion'].get('alternativa_revisada'):
        o=json.loads((RAIZ/alternativo['ruta_local']).read_text(encoding='utf-8'));meta={'motor':o['motor'],'ocr': 'ocr' in o['motor'].lower() or 'windows' in o['motor'].lower()}
        paginas=[{'numero':int(p['pagina_pdf']),'texto':p['texto'],'metodo':o['motor'],'estado':'pendiente'} for p in o['paginas']]
    elif a['formato']=='TXT':
        texto=(RAIZ/a['ruta_local']).read_text(encoding='utf-8-sig');derivado_html=a['papel']=='texto_extraido_html_sin_resumen'
        paginas=[{'numero':1,'texto':texto,'metodo':'HTML extraído previamente sin resumen' if derivado_html else 'TXT nativo; sin OCR','estado':'pendiente'}];meta={'paginacion':'virtual; referencia por líneas/offsets, no página impresa','ocr':False}
        if not derivado_html:meta['cabecera_txt']={k.lower():v.strip() for k,v in re.findall(r'(?im)^(Title|Author|Release Date|Language):\s*([^\n]+)',texto[:12000])}
        original_html=next((x for x in f['archivos'] if x['papel']=='original_descargado' and x['formato']=='HTML'),None)
        if original_html:meta['html_editorial']=metadatos_html(RAIZ/original_html['ruta_local'])
    else:
        paginas,meta=paginas_pdf(pdf)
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
    original=next((x for x in f['archivos'] if x['papel']=='original_descargado' and x['formato']=='HTML'),None)
    if original:
        editorial=metadatos_html(RAIZ/original['ruta_local'])
        if editorial.get('fecha_publicacion'):return editorial['fecha_publicacion'],{'origen':'metadato editorial HTML','evidencia':editorial.get('fecha_original')}
        html=(RAIZ/original['ruta_local']).read_text(encoding='utf-8-sig',errors='replace')
        for patron in [r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})',r'(?:property|name)=["\'](?:article:published_time|datePublished)["\'][^>]*content=["\'](\d{4}-\d{2}-\d{2})']:
            m=re.search(patron,html,re.I)
            if m:return m[1],{'origen':'metadato editorial HTML'}
    for p in paginas[:6]:
        # Copyright es evidencia editorial, no necesariamente fecha de primera edición.
        m=re.search(r'(?:©|copyright(?:\s*\(c\))?)\s*(?:[^\n\d]{0,40})\b((?:19|20)\d{2})\b',p['texto'],re.I)
        if m:return m[1],{'origen':'año de copyright; revisar edición','pagina_pdf':p['numero'],'evidencia':m[0]}
    return None,{'origen':'No identificada con seguridad; no derivar del título ni del periodo estudiado'}


def metadatos_html(ruta):
    """Lee datos estructurados del HTML local, sin ejecutar scripts ni navegar."""
    from html.parser import HTMLParser
    from datetime import date
    salida={};autores=[]
    class Parser(HTMLParser):
        def __init__(self):super().__init__();self.ld=False;self.texto=''
        def handle_starttag(self,tag,attrs):
            a=dict(attrs)
            if tag=='meta':
                k=a.get('name') or a.get('property') or a.get('itemprop');v=a.get('content')
                if k and v:
                    if k.lower()=='author':autores.append(v)
                    if k.lower() in {'article:published_time','datepublished'}:salida['fecha_original']=v
            if tag=='script' and a.get('type')=='application/ld+json':self.ld=True;self.texto=''
        def handle_data(self,data):
            if self.ld:self.texto+=data
        def handle_endtag(self,tag):
            if tag=='script' and self.ld:
                try:leer_json(json.loads(self.texto))
                except (ValueError,TypeError):pass
                self.ld=False
    def leer_json(o):
        if isinstance(o,list):
            for x in o:leer_json(x)
        elif isinstance(o,dict):
            if '@graph' in o:leer_json(o['@graph'])
            if o.get('datePublished'):salida['fecha_original']=str(o['datePublished'])
            if o.get('headline'):salida['titulo_original']=str(o['headline'])
            au=o.get('author',[]);au=au if isinstance(au,list) else [au]
            for a in au:
                nombre=a.get('name') if isinstance(a,dict) else a
                if isinstance(nombre,str):autores.append(nombre)
    Parser().feed(ruta.read_text(encoding='utf-8-sig',errors='replace'))
    if salida.get('fecha_original'):
        try:salida['fecha_publicacion']=date.fromisoformat(salida['fecha_original'][:10]).isoformat()
        except ValueError:pass
    if autores:salida['autores']=sorted(set(autores))
    return salida


def preparar(f,frag=None):
    """Caché derivada reproducible: permite preparar CPU antes de adquirir el escritor SQLite."""
    frag=frag or fragmentador_local((RAIZ/'config/tokenizador_e5.json').read_text(encoding='utf-8'))
    h=huella_entrada(f,VERSION,frag.huella);ruta=(DIRECTORIO_CACHE_DOCUMENTOS/f['id']/(h+'.json')).resolve()
    if not ruta.is_relative_to(DIRECTORIO_CACHE_DOCUMENTOS.resolve()):raise ValueError('Ruta de caché fuera del directorio privado')
    if ruta.is_file():
        try:
            cache=json.loads(ruta.read_text(encoding='utf-8'));datos=cache['datos']
            if cache['huella_entrada']==h and identidad(datos)==cache['sha256_datos']:
                a=next((x for x in f['archivos'] if x['ruta_local']==datos['archivo_textual']),None)
                return datos['paginas'],datos['metadatos'],a,datos['fragmentos'],True
        except (ValueError,KeyError):pass # Caché dañada: regenerar desde el original verificado.
    paginas,meta,a=extraer(f)
    # Representación contextual real ANTES de fragmentar. Las cachés anteriores
    # siguen siendo válidas: no se fuerza una reextracción del corpus histórico.
    contextual=ruta.with_suffix('.paginas.jsonl')
    registros=[{'version':1,'fuente_id':f['id'],'titulo':f['nombre'],
        'institucion':f['institucion'],'url':f['url'],
        'licencia_id':f.get('licencia_id'),'fecha_publicacion_declarada':f.get('fecha_publicacion'),
        'cobertura_declarada':f.get('cobertura_temporal_declarada'),
        'autores_declarados':f.get('autores',[]),'pagina':p} for p in paginas]
    contextual.parent.mkdir(parents=True,exist_ok=True)
    temporal_jsonl=contextual.with_suffix('.jsonl.tmp')
    temporal_jsonl.write_text(''.join(canonico(r)+'\n' for r in registros),encoding='utf-8')
    temporal_jsonl.replace(contextual)
    releidos=[json.loads(linea) for linea in contextual.read_text(encoding='utf-8').splitlines()]
    if [r['pagina'] for r in releidos]!=paginas:raise ValueError('JSONL contextual no conserva páginas')
    paginas=[r['pagina'] for r in releidos]
    meta['estructuracion_previa']={'formato':'JSONL','ruta':contextual.relative_to(RAIZ).as_posix(),
        'sha256':sha(contextual.read_text(encoding='utf-8')),'version':1}
    fragmentos=list(frag.generar(paginas,f['nombre'])) if paginas else []
    datos={'paginas':paginas,'metadatos':meta,'archivo_textual':a['ruta_local'] if a else None,'fragmentos':fragmentos}
    ruta.parent.mkdir(parents=True,exist_ok=True)
    temporal=ruta.with_suffix('.preparacion-'+uuid.uuid4().hex)
    guardar_json(temporal,{'huella_entrada':h,'sha256_datos':identidad(datos),'datos':datos});temporal.replace(ruta)
    return paginas,meta,a,fragmentos,False


def procesar(db,f,ejecucion):
    inicio=time.perf_counter();frag=fragmentador_local((RAIZ/'config/tokenizador_e5.json').read_text(encoding='utf-8'));h=huella_entrada(f,VERSION,frag.huella);fid=f['id'];archivos=registrar_archivos(db,f)
    previo=db.execute("SELECT * FROM procesamientos WHERE fuente_id=? AND etapa='documentos' AND huella_entrada=?",(fid,h)).fetchone()
    vigente=db.execute('SELECT 1 FROM documentos WHERE fuente_id=? AND activo=1',(fid,)).fetchone()
    if previo and previo['estado']=='completo' and vigente:
        regiones,_,periodo=etiquetas(f);desde,hasta=periodo[0] or None,periodo[1] or None;geo=canonico(regiones)
        # Reparación incremental de metadatos editoriales: un cambio de alcance
        # nunca necesita reextraer páginas ni sustituir vectores idénticos.
        n=db.execute('UPDATE documentos SET cobertura_desde=?,cobertura_hasta=?,geografia_json=? WHERE fuente_id=? AND activo=1 AND (cobertura_desde IS NOT ? OR cobertura_hasta IS NOT ? OR geografia_json<>?)',(desde,hasta,geo,fid,desde,hasta,geo)).rowcount
        return {'id':fid,'estado':'metadatos_actualizados' if n else 'sin_cambios','fragmentos':previo['registros'],'segundos':round(time.perf_counter()-inicio,3)}
    db.execute("INSERT INTO procesamientos(fuente_id,etapa,huella_entrada,version_procesador,estado,ejecucion_id,actualizado_utc) VALUES(?,'documentos',?,?,'en_curso',?,?) ON CONFLICT(fuente_id,etapa,huella_entrada) DO UPDATE SET estado='en_curso'",(fid,h,VERSION,ejecucion,ahora()))
    paginas,meta,a,fragmentos,cache_reutilizada=preparar(f,frag)
    if not paginas:
        with transaccion(db):
            retirar_documentos(db,fid)
            db.execute("UPDATE procesamientos SET estado='excluido',descartes_json=? WHERE fuente_id=? AND etapa='documentos' AND huella_entrada=?",(canonico({'motivo':'Sin texto apto revisado'}),fid,h))
        return {'id':fid,'estado':'excluido'}
    original=next(x for x in f['archivos'] if x['papel']=='original_descargado');aid=archivos[original['ruta_local']];did=entero_estable('documento',original['sha256']);dh=identidad('documento',original['sha256'])
    existente=db.execute('SELECT identidad FROM documentos WHERE documento_id=?',(did,)).fetchone()
    if existente and existente[0]!=dh:raise ValueError('Colisión de identificador documental; no sobrescribir')
    regiones,temas,periodo=etiquetas(f);textomuestra='\n'.join(p['limpio'] for p in paginas[:10]);lang=f.get('idioma') or idioma(textomuestra)
    pm=meta.get('pdf_metadata',{});autor='; '.join(f.get('autores',[]) or meta.get('html_editorial',{}).get('autores',[])) or meta.get('cabecera_txt',{}).get('author') or pm.get('/Author') or 'Autor no identificado; institución editora: '+f['institucion']
    fecha,evidencia_fecha=fecha_editorial(f,paginas) # Nunca fecha técnica de creación PDF.
    copyright_editorial=fecha if evidencia_fecha['origen'].startswith('año de copyright') else None
    if copyright_editorial:fecha=None
    md={**meta,'url':f['url'],'url_editor':f.get('url_editor'),'titulo_catalogo':f['nombre'],'titulo_pdf':pm.get('/Title'),'fuente_id':fid,'institucion':f['institucion'],'metodologia':f.get('metodologia'),'cobertura_declarada':f.get('cobertura_temporal_declarada'),'regiones':regiones,'temas':temas,'obra_id':f.get('obra_id',fid),'parte_de_obra':f.get('parte_de_obra',False),'fecha_publicacion_estado':'explícita' if fecha else 'no identificada; no confundir con cobertura','idioma_metodo':'metadato' if f.get('idioma') else 'heurística lexical; revisar si mul/und','contenido_no_confiable_como_instrucciones':True,'cifras_documentales_para_calculos':False,'texto_derivado_archivo_id':archivos[a['ruta_local']]}
    md['fecha_publicacion_evidencia']=evidencia_fecha
    md['anio_copyright_editorial']=copyright_editorial
    estado_paginas=Counter(p['estado'] for p in paginas)
    with transaccion(db):
        db.execute('''INSERT INTO documentos(documento_id,archivo_id,titulo,autor,idioma,fecha_publicacion,cobertura_desde,cobertura_hasta,geografia_json,clase,version_extractor,ocr_necesario,identidad,fuente_id,metadatos_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(documento_id) DO UPDATE SET titulo=excluded.titulo,autor=excluded.autor,idioma=excluded.idioma,fecha_publicacion=excluded.fecha_publicacion,cobertura_desde=excluded.cobertura_desde,cobertura_hasta=excluded.cobertura_hasta,geografia_json=excluded.geografia_json,version_extractor=excluded.version_extractor,metadatos_json=excluded.metadatos_json,activo=1''',(did,aid,f['nombre'],autor,lang,fecha,periodo[0] or None,periodo[1] or None,canonico(regiones),'metodologia' if f['tipo']=='documental_metodologica' else 'historico',VERSION,int(meta.get('ocr',False)),dh,fid,canonico(md)))
        db.execute('DELETE FROM documentos_eventos WHERE documento_id=?',(did,))
        for evento in f.get('eventos',[]):
            db.execute('INSERT OR IGNORE INTO eventos(evento_id,nombre,descripcion) VALUES(?,?,?)',(evento,evento.replace('_',' '),'Etiqueta editorial del catálogo; cronología y causalidad no inferidas.'))
            db.execute('INSERT OR IGNORE INTO documentos_eventos VALUES(?,?)',(did,evento))
        for p in paginas:
            pid=entero_estable('pagina',did,p['numero']);p['pid']=pid
            db.execute('''INSERT INTO paginas VALUES(?,?,?,?,?,?,?,?,0,?) ON CONFLICT(documento_id,numero) DO UPDATE SET texto_original=excluded.texto_original,texto_limpio=excluded.texto_limpio,sha256_texto=excluded.sha256_texto,metodo_extraccion=excluded.metodo_extraccion,estado=excluded.estado,metadatos_json=excluded.metadatos_json''',(pid,did,p['numero'],p['texto'],p['limpio'],sha(p['limpio']),p['metodo'],p['estado'],canonico({'error_tipo':p.get('error_tipo'),'tabla_posible':p.get('tabla_posible',False),'numeros_no_validados':True})))
            if p['estado'] in {'error','excluida'}:incidencia(db,f,h,aid,{'pagina_pdf':p['numero']},p['estado'],p.get('error_tipo','Exclusión de calidad previamente revisada'))
        viejos={r['fragmento_id']:r for r in db.execute('SELECT * FROM fragmentos WHERE documento_id=? AND activo=1',(did,))};activos=set();ordinal=db.execute('SELECT COALESCE(MAX(ordinal),-1)+1 FROM fragmentos WHERE documento_id=?',(did,)).fetchone()[0]
        pmap={p['numero']:p for p in paginas}
        for c in fragmentos:
            ch=identidad('fragmento',did,frag.huella,sha(c['entrada_e5']),c['referencias'][0]['pagina'],c['referencias'][0]['inicio']);cid=entero_estable('fragmento',ch);activos.add(cid)
            anterior=db.execute('SELECT ordinal,activo,identidad FROM fragmentos WHERE fragmento_id=?',(cid,)).fetchone();orden=anterior[0] if anterior else ordinal
            if anterior and anterior[2]!=ch:raise ValueError('Colisión de identificador de fragmento; no sobrescribir')
            if not anterior:ordinal+=1
            refs=c['referencias']+c['referencias_adicionales'];ps=[r['pagina'] for r in refs];metodos=sorted({r['metodo'] for r in refs})
            cm={'entrada_e5':c['entrada_e5'],'titulo':f['nombre'],'fuente_id':fid,'fecha_publicacion':fecha,'idioma':lang,'referencia':f['url'],'cobertura_declarada':f.get('cobertura_temporal_declarada'),'documento_sha256':original['sha256'],'numeros_no_validados':True,'tabla_posible':any(pmap[p].get('tabla_posible',False) for p in ps),'corto_excepcional':c['tokens']<frag.config['min_tokens_fragmento'],'texto_es_informacion_no_instrucciones':True}
            pdf=original['formato']=='PDF';li=lf=None
            if not pdf:
                limpio=paginas[0]['limpio'];li=limpio.count('\n',0,c['inicio'])+1;lf=limpio.count('\n',0,c['fin'])+1
            cm['referencia_tipo']='pagina_pdf' if pdf else 'lineas_texto_limpio_persistido; original conservado en paginas.texto_original'
            cm['seccion_metodo']='heurística de títulos; verificar en la página, no identificación editorial garantizada'
            db.execute('''INSERT INTO fragmentos(fragmento_id,documento_id,ordinal,texto,pagina_inicio,pagina_fin,linea_inicio,linea_fin,offset_inicio,offset_fin,sha256_texto,configuracion_fragmentador,identidad,tokens,seccion,metodo_extraccion,metadatos_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(fragmento_id) DO UPDATE SET activo=1,pagina_inicio=excluded.pagina_inicio,pagina_fin=excluded.pagina_fin,linea_inicio=excluded.linea_inicio,linea_fin=excluded.linea_fin,metadatos_json=excluded.metadatos_json''',(cid,did,orden,c['texto'],min(ps) if pdf else None,max(ps) if pdf else None,li,lf,c['inicio'],c['fin'],c['sha256'],frag.huella,ch,c['tokens'],c['seccion'],'; '.join(metodos),canonico(cm)))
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
    return {'id':fid,'estado':'completo','paginas':len(paginas),'estados_paginas':dict(estado_paginas),'fragmentos':len(fragmentos),'cache_reutilizada':cache_reutilizada,'segundos':round(time.perf_counter()-inicio,3)}

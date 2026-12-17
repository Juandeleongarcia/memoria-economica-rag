"""Corpus complementario local: originales, unidades literales y caché incremental E5.

No lee preguntas de evaluación, respuestas esperadas ni anotaciones manuales.
No realiza solicitudes de red ni modifica el almacén económico principal.
"""
import hashlib,json,re,sqlite3
from collections import Counter,defaultdict
from html.parser import HTMLParser
from time import perf_counter
import xml.etree.ElementTree as ET
import faiss
import numpy as np
from ..ingesta.adquisicion import RAIZ
from ..motor.permisos import PoliticaPermisos,narrativo_propio
from .bilingue import PlanificadorBilingue,expresion_or
from .lexico import normalizar

DIR=RAIZ/'data/processed/historico_fase9'
IDX=RAIZ/'indexes/historico_fase9'

def sha(text):return hashlib.sha256(text.encode('utf-8')).hexdigest()
def ident(text):return int(sha('historico9:'+text)[:15],16)+1
def leer(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def guardar(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

class HTML(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.root=['root',{},[]];self.stack=[self.root]
    def handle_starttag(self,tag,attrs):
        node=[tag,dict(attrs),[]];self.stack[-1][2].append(node)
        if tag not in ('img','meta','link','br','hr','input','source','wbr','area','embed'):self.stack.append(node)
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,0,-1):
            if self.stack[i][0]==tag:self.stack=self.stack[:i];break
    def handle_data(self,data):self.stack[-1][2].append(data)

EXCLUDE={'navbar','figure','informalfigure','footnote','learning_objectives','key_takeaways','exercises','glossdef','bibliography','references','caption'}
def excluded(node):return node[0] in ('script','style','nav','table','figure','figcaption','blockquote') or bool(set(node[1].get('class','').split())&EXCLUDE)
def text(node):
    if isinstance(node,str):return node
    if excluded(node):return ''
    return ''.join(text(x) for x in node[2])
def nodes(node):
    if isinstance(node,str):return
    yield node
    for child in node[2]:yield from nodes(child)

def extraer(source):
    data=(RAIZ/source['ruta']).read_bytes()
    if hashlib.sha256(data).hexdigest()!=source['sha256']:raise ValueError('Original alterado')
    if 'articulo_id' in source:
        root=ET.fromstring(data);ns={'t':'http://www.tei-c.org/ns/1.0'}
        article=next(d for d in root.findall('.//t:body/t:div',ns) if d.attrib.get('{http://www.w3.org/XML/1998/namespace}id')==source['articulo_id'])
        title=' '.join(''.join(article.find('t:head',ns).itertext()).split());blocks=[];section=title
        def walk(e):
            nonlocal section
            name=e.tag.rsplit('}',1)[-1]
            if name in ('figure','quote','cit','note','table'):return
            if name=='head':section=' '.join(''.join(e.itertext()).split());return
            if name=='p':
                s=' '.join(''.join(e.itertext()).split())
                if s:blocks.append({'texto':s,'seccion':section,'origen_xml':source['articulo_id']+'/p['+str(len(blocks)+1)+']'})
                return
            for c in e:walk(c)
        for child in article:walk(child)
        return title,blocks
    parser=HTML();parser.feed(data.decode('utf-8'));allnodes=list(nodes(parser.root))
    if source['institucion']=='INTEF':root=next(n for n in allnodes if 'exe-text' in n[1].get('class','').split())
    else:root=next(n for n in allnodes if n[1].get('id')=='book-content')
    title=source['titulo'];section=title;blocks=[]
    def walk(n):
        nonlocal section
        if isinstance(n,str) or excluded(n):return
        if n[0] in ('h1','h2','h3','h4'):section=' '.join(text(n).split());return
        if n[0] in ('p','li'):
            s=' '.join(text(n).split())
            if s:blocks.append({'texto':s,'seccion':section,'origen_html':n[1].get('id'),'ordinal_bloque':len(blocks)+1})
            return
        for c in n[2]:walk(c)
    walk(root);return title,blocks

def limites_parrafo(s,maximo=950):
    """Ventanas de oraciones completas, sin cortes de caracteres ni edición del original."""
    if len(s)<=maximo and narrativo_propio(s):return [(0,len(s))]
    cuts=[0]
    for m in re.finditer(r'(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚ0-9])',s):
        token=s[:m.start()].split()[-1].strip('.')
        if len(token)==1 or token.lower() in ('mr','mrs','ms','dr','prof','st','u.s','u.k'):continue
        cuts.append(m.end())
    cuts.append(len(s))
    windows=[]
    for i,a in enumerate(cuts[:-1]):
        ends=[b for b in cuts[i+1:] if 100<=b-a<=maximo and narrativo_propio(s[a:b])]
        if ends:windows.append((a,max(ends)))
    return list(dict.fromkeys(windows))

class PoliticaExplicativa(PoliticaPermisos):
    def recargar(self):
        super().recargar()
        p=DIR/'permisos.json'
        if p.exists():
            # Validar con el contrato normal antes de ampliar; nunca habilitar Groq.
            extra=PoliticaPermisos(ruta=p,libro=self.libro)
            if any(d['groq_extractos'] for d in extra.documentos.values()):raise ValueError('Corpus solo local')
            if set(extra.documentos)&set(self.documentos):raise ValueError('No sobrescribir decisiones existentes')
            self.documentos.update(extra.documentos)
        # Registro local construido solo tras verificar corpus, revisiones y licencias.
        self.documentos.update(getattr(self,'permisos_wikipedia',{}))

def construir(modelo):
    DIR.mkdir(parents=True,exist_ok=True);IDX.mkdir(parents=True,exist_ok=True)
    sources=leer(RAIZ/'config/fuentes_fase9.json')['fuentes'];documents=[];units=[];permissions={};excluded_rows=[]
    for source in sources:
        title,blocks=extraer(source);canonical='\n\n'.join(b['texto'] for b in blocks);did=ident(source['url']);fingerprint=sha(canonical)
        doc=source|{'titulo':title,'documento_id':did,'archivo_sha256':fingerprint,'texto_canonico':canonical,'bloques':blocks}
        documents.append(doc);offset=0;docunits=[]
        for i,b in enumerate(blocks):
            s=b['texto']
            # Error editorial identificado al revisar esta fuente, no regla por pregunta.
            quarantine='Oil prices rose sharply in 1979 as war broke out between Iran and Iraq' in s
            if quarantine:excluded_rows.append({'documento_id':did,'bloque':i,'motivo':'Cronología editorial incompatible: conflicto Irán-Irak en 1980. No corregir el texto; excluir.', 'contraste':'https://cdn.un.org/unyearbook/yun/pdf/1980/1980_322.pdf'})
            for a,z in limites_parrafo(s):
                value=s[a:z]
                if quarantine or not narrativo_propio(value):continue
                # Mantener párrafos completos adyacentes si caben; no tomar solo introducciones.
                end=offset+z
                if a==0 and z==len(s) and i+1<len(blocks) and blocks[i+1]['seccion']==b['seccion']:
                    following=blocks[i+1]['texto']
                    if len(value)+2+len(following)<=950 and narrativo_propio(following) and 'Oil prices rose sharply in 1979 as war broke out between Iran and Iraq' not in following:value+='\n\n'+following;end+=2+len(following)
                fid=ident(source['url']+'\0'+value)
                representation='passage: '+title+' | '+b['seccion']+'\n'+value
                nt=len(modelo.tokenizador.encode(representation,add_special_tokens=True))
                if nt>modelo.config['max_tokens_documento']:raise ValueError('Unidad excesiva; no truncar')
                ref={'documento_id':did,'fuente_id':'historico9_'+str(did),'titulo':title,'institucion':source['institucion'],'autor':source['autor'],
                    'url':source['url'],'archivo_sha256':fingerprint,'fecha_publicacion':source['fecha_publicacion'],
                    'pagina_inicio':None,'pagina_fin':None,'referencia_tipo':'bloque_html_xml','linea_inicio':i+1,'linea_fin':i+1,
                    'bloque_original':b,'offset_canonico_inicio':offset+a,'offset_canonico_fin':end,'sha256_original':source['sha256'],
                    'licencia':source['licencia'],'licencia_url':source['licencia_url']}
                u={'fragmento_id':fid,'documento_id':did,'texto':value,'sha256_texto':sha(value),'referencia':ref,
                   'texto_original':value,'representacion':representation,'tokens':nt,'seccion':b['seccion'],'tema':b['seccion'],
                   'anos_mencionados':sorted(set(re.findall(r'\b(?:18|19|20)\d{2}\b',value))),
                   'periodo_historico':None,'periodo_estado':'No inferido de la fecha editorial; años mencionados no equivalen a cobertura exhaustiva.',
                   'territorios_mencionados':[t for t in ('China','India','Japan','Africa','Europe','Spain','España','Brazil','Argentina','United States','Latin America') if normalizar(t) in normalizar(value)]}
                docunits.append(u)
            offset+=len(s)+2
        docunits=list({u['fragmento_id']:u for u in docunits}.values())
        for i,u in enumerate(docunits):u['anterior']=docunits[i-1]['fragmento_id'] if i else None;u['siguiente']=docunits[i+1]['fragmento_id'] if i+1<len(docunits) else None
        units.extend(docunits)
        permissions[fingerprint]={'archivo_sha256':fingerprint,'documento_id':did,'fuente_id':'historico9_'+str(did),'titulo':title,
            'institucion':source['institucion'],'url_original':source['url'],'licencia':source['licencia'],'condicion':source['condicion'],
            'justificacion':'Licencia individual de la edición verificada; extracción narrativa sin imágenes, citas, tablas ni ejercicios.',
            'perfil_verificado':'fase9_'+source['licencia'],'groq_extractos':False,'local_extractos':True,'recuperacion_textual':True,'llm_local_extractos':True,
            'max_caracteres_por_consulta':1800,'palabras_obra':len(canonical.split()),'avisos_respuesta':[source['condicion']]}
    cachepath=IDX/'cache.npz';cache={}
    if cachepath.exists():
        with np.load(cachepath,allow_pickle=False) as a:cache={str(k):v for k,v in zip(a['claves'],a['vectores'])}
    keys=[sha(modelo.huella+'\0'+u['representacion']) for u in units];new=[i for i,k in enumerate(keys) if k not in cache]
    for start in range(0,len(new),16):
        batch=new[start:start+16];v=modelo.representar([units[i]['representacion'] for i in batch])
        cache.update({keys[i]:vec for i,vec in zip(batch,v)})
        np.savez(cachepath,claves=np.array(list(cache)),vectores=np.array(list(cache.values()),dtype='float32'))
        print('Embeddings nuevos',min(start+16,len(new)),'/',len(new),flush=True)
    index=faiss.IndexIDMap2(faiss.IndexFlatIP(384));index.add_with_ids(np.array([cache[k] for k in keys],dtype='float32'),np.array([u['fragmento_id'] for u in units],dtype='int64'))
    faiss.serialize_index(index).tofile(IDX/'indice.faiss')
    db=sqlite3.connect(DIR/'unidades.sqlite3');db.executescript('CREATE TABLE IF NOT EXISTS unidades(id INTEGER PRIMARY KEY,obj TEXT NOT NULL); CREATE VIRTUAL TABLE IF NOT EXISTS lexical USING fts5(texto); DELETE FROM unidades; DELETE FROM lexical;')
    for u in units:db.execute('INSERT INTO unidades VALUES(?,?)',(u['fragmento_id'],json.dumps(u,ensure_ascii=False)));db.execute('INSERT INTO lexical(rowid,texto) VALUES(?,?)',(u['fragmento_id'],u['referencia']['titulo']+' '+u['seccion']+' '+u['texto']))
    db.commit();db.close()
    with (DIR/'unidades.jsonl').open('w',encoding='utf-8') as f:
        for u in units:f.write(json.dumps(u,ensure_ascii=False)+'\n')
    guardar(DIR/'documentos.json',documents);guardar(DIR/'permisos.json',{'version':2,'documentos':permissions});guardar(DIR/'cuarentena.json',excluded_rows)
    manifest={'modelo':modelo.huella,'unidades':len(units),'documentos':len(documents),'embeddings_nuevos':len(new),'indice_sha256':hashlib.sha256((IDX/'indice.faiss').read_bytes()).hexdigest(),
        'fuentes_config_sha256':sha((RAIZ/'config/fuentes_fase9.json').read_text(encoding='utf-8')),'tokens_min':min(u['tokens'] for u in units),'tokens_max':max(u['tokens'] for u in units)}
    guardar(IDX/'manifest.json',manifest);return manifest

class CorpusExplicativo:
    def __init__(self,r):
        self.r=r;self.policy=PoliticaExplicativa();self.plan=PlanificadorBilingue(RAIZ/'config/lexico_bilingue_ampliado.json')
        self.db=sqlite3.connect((DIR/'unidades.sqlite3').as_uri()+'?mode=ro',uri=True)
        manifest=leer(IDX/'manifest.json');data=(IDX/'indice.faiss').read_bytes()
        if hashlib.sha256(data).hexdigest()!=manifest['indice_sha256']:raise ValueError('Índice explicativo alterado')
        self.index=faiss.deserialize_index(np.frombuffer(data,dtype='uint8'))
        self.rows={u['fragmento_id']:u for u in (json.loads(row[0]) for row in self.db.execute('SELECT obj FROM unidades'))}
        original=r._filas
        def filas(ids):
            return original([i for i in ids if i not in self.rows])|{i:self.rows[i] for i in ids if i in self.rows}
        self.original_filas=original;r._filas=filas
        if set(self.rows)&set(r._mapa_fragmentos):raise ValueError('Colisión de identificadores')
    def buscar(self,q):
        start=perf_counter();self.policy.recargar();plan=self.plan.plan(q);scores=defaultdict(float);branches=[];candidates=set()
        def add(ids,name):
            ids=list(map(int,ids));branches.append({'rama':name,'ids':ids})
            for i,fid in enumerate(ids):scores[fid]+=1/(60+i+1)
            candidates.update(ids[:12])
        for i,query in enumerate(plan['consultas']):
            _,ids=self.index.search(self.r.modelo.consulta(query),48);add([int(x) for x in ids[0] if x>0],'semantica_'+str(i))
        expr=expresion_or(plan['grupos'])
        if expr:add([v[0] for v in self.db.execute('SELECT rowid FROM lexical WHERE lexical MATCH ? ORDER BY bm25(lexical) LIMIT 48',(expr,))],'lexica')
        ranking=sorted(scores,key=lambda k:-scores[k]);candidates.update(ranking[:48])
        rows=[self.rows[i]|{'score_fusion_avanzada':scores[i]} for i in sorted(candidates)]
        from .reranking import Reranker
        if not hasattr(self,'reranker'):self.reranker=Reranker()
        rows,cost=self.reranker.puntuar(q,rows)
        selected=[];books=Counter();total=0
        for row in rows:
            ref=row['referencia'];p=self.policy.documento(ref['archivo_sha256'],row['documento_id'],ref['fuente_id'])
            if not p or not p.get('llm_local_extractos') or not p['recuperacion_textual']:continue
            if any(row['texto'] in e['texto'] or e['texto'] in row['texto'] for e in selected):continue
            n=len(row['texto'])
            if total+n>3200 or books[ref['archivo_sha256']]+n>p['max_caracteres_por_consulta']:continue
            if not self.policy.disponible(p,[row['texto']]):continue
            selected.append(row);total+=n;books[ref['archivo_sha256']]+=n
            if len(selected)==4:break
        ev=[{'evidencia_id':'D'+str(u['fragmento_id']),'fragmento_id':u['fragmento_id'],'texto':u['texto'],'offset_extracto_inicio':0,'offset_extracto_fin':len(u['texto']),
             'referencia':u['referencia'],'permiso':self.policy.documento(u['referencia']['archivo_sha256'],u['documento_id'],u['referencia']['fuente_id'])} for u in selected]
        return ev,{'plan':plan,'ramas':branches,'candidatos':len(candidates),'ranking':[u['fragmento_id'] for u in rows],'reranking':cost,'segundos':perf_counter()-start}
    def cerrar(self):self.r._filas=self.original_filas;self.db.close()

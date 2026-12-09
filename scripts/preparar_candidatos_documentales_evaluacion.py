"""Localiza páginas candidatas para anotación; NO crea qrels ni certifica respuestas."""
import json
import re
import sqlite3
import unicodedata
from memoria_economica.evaluacion.referencias import RAIZ,banco,guardar,sha
from memoria_economica.rag.motor.permisos import PoliticaPermisos

CLAVES={
 'primera_guerra':['war','financing','government'], 'entreguerras':['depression','banking','interwar'],
 'gran_depresion':['gold standard','deflation','depression'],'bretton':['bretton','ajustables','convertibilidad'],
 'segunda_guerra':['war finance','treasury','war'], 'reconstruccion':['dollar shortage','payments','reconstruction'],
 'petroleo':['oil prices','oil crisis','inflation'],'globalizacion':['global value chains','productivity','development'],
 'asia_1997':['1997','asian crisis','financial crisis'],'euro':['1999','2002','monetary'],
 'crisis_2008':['financial crisis','liquidity','2008'],'pandemia':['pandemia','confinamiento','actividad'],
 'inflacion_reciente':['energía','inflación','cuellos'],'industrializacion_es':['industrialización','agricultura','cambio estructural'],
 'republica_guerra':['civil war','republic','1936'],'estabilizacion':['estabilización','desequilibrio','1959'],
 'desarrollismo':['turismo','remesas','sesenta'],'transicion':['moncloa','inflación','transición'],
 'cee':['integración','competencia','comunidad europea'],'china':['poverty','agriculture','urban'],
 'india':['employment','reforms','growth'],'africa':['industrial','regional','integration']}

def normal(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c))

def main():
    db=sqlite3.connect((RAIZ/'data/processed/memoria_economica.sqlite3').as_uri()+'?mode=ro',uri=True);db.row_factory=sqlite3.Row
    policies=PoliticaPermisos();groups={c['grupo']:c for c in banco('desarrollo') if c['tipo']=='historica'};out={}
    annotations=RAIZ/'evaluacion/anotaciones_documentales_desarrollo.json'
    overrides={a['tema']:a['documento_id'] for a in json.loads(annotations.read_text(encoding='utf-8')) if a.get('documento_id')} if annotations.exists() else {}
    for theme,c in groups.items():
        title=c['referencia']['titulo_busqueda']
        if theme in overrides:
            doc=db.execute('SELECT d.*,a.ruta_local,a.sha256,a.formato FROM documentos d JOIN archivos a USING(archivo_id) WHERE d.activo=1 AND d.documento_id=?',(int(overrides[theme]),)).fetchone()
        else:
            doc=db.execute('SELECT d.*,a.ruta_local,a.sha256,a.formato FROM documentos d JOIN archivos a USING(archivo_id) WHERE d.activo=1 AND d.titulo LIKE ? ORDER BY d.documento_id LIMIT 1',('%'+title+'%',)).fetchone()
        if not doc:out[theme]={'estado':'sin_titulo_coincidente'};continue
        pol=policies.documento(doc['sha256'],doc['documento_id'],doc['fuente_id'])
        meta={'documento_id':str(doc['documento_id']),'titulo':doc['titulo'],'fuente_id':doc['fuente_id'],'archivo_sha256':doc['sha256'],'ruta_local':doc['ruta_local'],'permiso_remoto':pol['groq_extractos'] if pol else False}
        if not pol or not pol['recuperacion_textual'] or not pol['local_extractos']:out[theme]={**meta,'estado':'solo_bibliografia_no_duplicar_texto'};continue
        if sha(RAIZ/doc['ruta_local'])!=doc['sha256']:raise ValueError('Original alterado')
        keys=CLAVES[theme];options=[]
        for p in db.execute('SELECT numero,texto_limpio,sha256_texto,metodo_extraccion FROM paginas WHERE documento_id=? ORDER BY numero',(doc['documento_id'],)):
            text=p['texto_limpio'];n=normal(text);score=sum(min(n.count(normal(k)),6)*max(1,len(k.split())) for k in keys)
            if p['numero']<4 or len(text)<500:score-=10
            if score<=0:continue
            # Esta ventana es solo candidata y se revisa antes de asignar relevancia.
            starts=[0,*[m.end() for m in re.finditer(r'[.!?]\s+',text)]]
            start=max(starts,key=lambda i:sum(normal(k) in normal(text[i:i+1000]) for k in keys))
            options.append((score,{'pagina':p['numero'],'sha256_pagina':p['sha256_texto'],'metodo_extraccion':p['metodo_extraccion'],'ventana_inicio':start,'texto':text[start:start+1100]}))
        options.sort(key=lambda x:x[0],reverse=True)
        out[theme]={**meta,'estado':'candidatos_sin_juzgar','candidatos':[x[1] for x in options[:2]]}
    guardar(RAIZ/'outputs/evaluacion_intensiva/candidatos_documentales.json',out)
    print('Candidatos privados guardados. Ninguno se convierte automáticamente en qrel.')

if __name__=='__main__':main()

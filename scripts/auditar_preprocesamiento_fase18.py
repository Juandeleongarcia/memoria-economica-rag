"""Auditoría de originales, entradas reales y offsets. Sin generación ni escrituras al corpus."""
import hashlib
import json
import re
import sqlite3
from collections import Counter
from pathlib import Path
import numpy as np
from pypdf import PdfReader
from memoria_economica.rag.ingesta.adquisicion import RAIZ
from memoria_economica.rag.almacenamiento.fragmentacion import Fragmentador
from memoria_economica.rag.recuperacion.calidad import rol_texto
from memoria_economica.rag.recuperacion.explicativa import extraer

OUT=RAIZ/'outputs/fase18/embeddings'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def norm(s):return re.sub(r'\s+',' ',s).strip()

def main():
    sample=load(OUT/'muestra.json');frag=Fragmentador()
    db=sqlite3.connect((RAIZ/'data/processed/memoria_economica.sqlite3').as_uri()+'?mode=ro',uri=True);db.row_factory=sqlite3.Row
    allstats=dict(db.execute("SELECT count(*) AS fragmentos,min(tokens) AS tokens_min,max(tokens) AS tokens_max,sum(tokens>448) AS tokens_excesivos,sum(coalesce(seccion,'')<>'') AS con_seccion,count(DISTINCT sha256_texto) AS textos_distintos FROM fragmentos_vigentes").fetchone())
    allstats['entradas_e5_ausentes']=db.execute("SELECT count(*) FROM fragmentos_vigentes WHERE json_extract(metadatos_json,'$.entrada_e5') IS NULL OR json_extract(metadatos_json,'$.entrada_e5') NOT LIKE 'passage: %'").fetchone()[0]
    checks=[];pdfpages=[];offsetchecks=[];seen=set()
    for row in sample['pasajes']:
        text=row['entrada_e5'];tokens=frag.contar(text)
        check={'id':row['id'],'tokens':tokens,'limite_correcto':tokens<=448,'prefijo_correcto':text.startswith('passage: '),
               'texto_canonico_incluido':row['texto'] in text,'seccion_en_entrada':bool(row.get('seccion') and row['seccion'] in text),
               'rol':rol_texto(row['texto'],row.get('seccion') or '')}
        current=db.execute("SELECT tokens,json_extract(metadatos_json,'$.entrada_e5') AS entrada FROM fragmentos_vigentes WHERE fragmento_id=?",(row['id'],)).fetchone()
        if current:check.update(tokens_registrados=current['tokens'],tokens_coinciden=tokens==current['tokens'],entrada_coincide_snapshot=current['entrada']==text)
        checks.append(check)
        doc=db.execute('SELECT a.ruta_local,a.formato,d.documento_id FROM documentos d JOIN archivos a USING(archivo_id) WHERE d.documento_id=?',(row['documento_id'],)).fetchone()
        if not doc or doc['formato']!='PDF' or doc['documento_id'] in seen or len(seen)>=3:continue
        seen.add(doc['documento_id']);path=RAIZ/doc['ruta_local'];reader=PdfReader(path)
        page=row['referencia'].get('pagina_inicio')
        if not page:continue
        stored=db.execute('SELECT texto_original,texto_limpio,metodo_extraccion FROM paginas WHERE documento_id=? AND numero=?',(doc['documento_id'],page)).fetchone()
        raw=reader.pages[page-1].extract_text() or '';layout=reader.pages[page-1].extract_text(extraction_mode='layout') or ''
        pdfpages.append({'documento_id':doc['documento_id'],'pagina':page,'metodo_guardado':stored['metodo_extraccion'],
            'caracteres_original_guardado':len(stored['texto_original']),'caracteres_default':len(raw),'caracteres_layout':len(layout),
            'default_igual_guardado_normalizado':norm(raw)==norm(stored['texto_original']),
            'limpio_no_vacio':bool(stored['texto_limpio'])})
        save(OUT/'originales_pdf'/(str(doc['documento_id'])+'_'+str(page)+'.json'),{'default':raw,'layout':layout,'original_guardado':stored['texto_original'],'limpio_guardado':stored['texto_limpio']})
        pages=list(db.execute("SELECT texto_limpio FROM paginas WHERE documento_id=? AND estado='util' ORDER BY numero",(doc['documento_id'],)))
        canonical=''.join(p[0]+'\n\n' for p in pages)
        fs=list(db.execute('SELECT texto,offset_inicio,offset_fin,ordinal FROM fragmentos_vigentes WHERE documento_id=? ORDER BY ordinal LIMIT 20',(doc['documento_id'],)))
        for i,f in enumerate(fs):
            a,b=f['offset_inicio'],f['offset_fin'];o={'documento_id':doc['documento_id'],'ordinal':f['ordinal'],
                 'intervalo_canonico_coincide':canonical[a:b].strip()==f['texto'],
                 'inicio_dentro_palabra':bool(a and a<len(canonical) and canonical[a-1].isalnum() and canonical[a].isalnum())}
            if i+1<len(fs):o['solapamiento_caracteres']=max(0,b-fs[i+1]['offset_inicio'])
            offsetchecks.append(o)
    html=[];docs=load(RAIZ/'data/processed/historico_fase9/documentos.json')
    sample_ids={r['documento_id'] for r in sample['pasajes']}
    for doc in docs:
        if doc['documento_id'] not in sample_ids or len(html)>=3:continue
        title,blocks=extraer(doc);canonical='\n\n'.join(b['texto'] for b in blocks)
        html.append({'documento_id':doc['documento_id'],'titulo':title,'bloques':len(blocks),'hash_canonico_coincide':hashlib.sha256(canonical.encode()).hexdigest()==doc['archivo_sha256'],
                     'limite':'Se excluyen deliberadamente navegación, tablas, imágenes, citas de terceros y ejercicios; esta igualdad no prueba exhaustividad semántica del original.'})
    expr='(Cuba* OR Cuban* OR cubana*) AND (misil* OR missile*)'
    cuba=[dict(x) for x in db.execute('SELECT f.fragmento_id,f.documento_id FROM fragmentos_fts JOIN fragmentos_vigentes f ON f.fragmento_id=fragmentos_fts.rowid WHERE fragmentos_fts MATCH ? LIMIT 30',(expr,))]
    extra=sqlite3.connect((RAIZ/'data/processed/historico_fase9/unidades.sqlite3').as_uri()+'?mode=ro',uri=True)
    cubax=[r[0] for r in extra.execute('SELECT rowid FROM lexical WHERE lexical MATCH ?',(expr,))];extra.close();db.close()
    vectors=np.load(OUT/'e5.npy');norms=np.linalg.norm(vectors,axis=1)
    report={'generaciones':0,'universo':allstats,'muestra':{'pasajes':len(checks),'documentos':sample['documentos'],
           'errores_tokens':sum(not r.get('tokens_coinciden',True) for r in checks),'entradas_excesivas':sum(not r['limite_correcto'] for r in checks),
           'bibliografias_o_navegacion_probables':sum(r['rol']!='contenido' for r in checks),'norma_e5_min':float(norms.min()),'norma_e5_max':float(norms.max()),
           'secciones_no_contenidas_enteras':sum(bool(row.get('seccion')) and not c['seccion_en_entrada'] for row,c in zip(sample['pasajes'],checks))},
           'pdf':pdfpages,'html_xml':html,'offsets':offsetchecks,'cuba_misiles_coincidencias_literal':{'principal':cuba,'complemento':cubax},
           'representacion':'Principal: passage + título/sección hasta 64 tokens + texto; complemento: título + sección + párrafo. Países y años almacenados aparte no se concatenan automáticamente. No se infiere periodo de la fecha editorial.',
           'limite':'Muestra diagnóstica, no auditoría manual de 31.929 páginas. Ruido o coincidencia literal no equivalen a pérdida o pertinencia demostrada.'}
    save(RAIZ/'docs/entrega/auditoria_preprocesamiento.json',report);save(OUT/'auditoria_detallada.json',checks)
    print(json.dumps({k:v for k,v in report.items() if k not in ['offsets','representacion']},ensure_ascii=False,indent=2))

if __name__=='__main__':main()

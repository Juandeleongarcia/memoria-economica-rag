"""Materializa anotaciones asistidas leídas en originales; nunca pide evaluación al LLM."""
import json
import re
import sqlite3
import unicodedata
from html import unescape
from pypdf import PdfReader
from memoria_economica.evaluacion.referencias import RAIZ,banco,guardar,sha

def normal(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if c.isalnum())

def main():
    db=sqlite3.connect((RAIZ/'data/processed/memoria_economica.sqlite3').as_uri()+'?mode=ro',uri=True);db.row_factory=sqlite3.Row
    cases={c['id']:c for c in banco('desarrollo')};candidates=json.loads((RAIZ/'outputs/evaluacion_intensiva/candidatos_documentales.json').read_text(encoding='utf-8'));done=[];pending=[];qrels={}
    for ann in json.loads((RAIZ/'evaluacion/anotaciones_documentales_desarrollo.json').read_text(encoding='utf-8')):
        d=candidates[ann['tema']];did=int(d['documento_id']);row=db.execute('SELECT texto_limpio,sha256_texto,metodo_extraccion FROM paginas WHERE documento_id=? AND numero=?',(did,ann['pagina'])).fetchone()
        if not row or normal(ann['ancla']) not in normal(row['texto_limpio']):pending.extend(ann['preguntas']);continue
        path=RAIZ/d['ruta_local']
        if sha(path)!=d['archivo_sha256']:raise ValueError('Original distinto de la referencia previa')
        if path.suffix.casefold()=='.pdf':original=PdfReader(path).pages[ann['pagina']-1].extract_text() or ''
        elif path.suffix.casefold()=='.txt':original=path.read_text(encoding='utf-8-sig')
        elif path.suffix.casefold() in ('.html','.htm'):original=unescape(re.sub('<[^>]*>',' ',path.read_text(encoding='utf-8-sig')))
        else:pending.extend(ann['preguntas']);continue
        original_ok=normal(ann['ancla']) in normal(original)
        if not original_ok:pending.extend(ann['preguntas']);continue
        fragments=[str(r['fragmento_id']) for r in db.execute('SELECT fragmento_id,texto FROM fragmentos_vigentes WHERE documento_id=? AND pagina_inicio<=? AND pagina_fin>=?',(did,ann['pagina'],ann['pagina'])) if normal(ann['ancla']) in normal(r['texto'])]
        for qid in ann['preguntas']:
            if qid not in cases:raise ValueError('La anotación debe pertenecer a desarrollo')
            g={'estado':'preparado','tipo':'documental','respuesta_esperada':ann['hechos_minimos'],'limites_referencia':ann['alcance'],
              'anotacion':'asistida por Codex leyendo la fuente; no revisión humana ni evaluación del mismo LLM',
              'documento_id':str(did),'titulo':d['titulo'],'pagina':ann['pagina'],'archivo_sha256':d['archivo_sha256'],
              'original_contrastado':True,'metodo_pagina_cache':row['metodo_extraccion'],'qrels_documentos_positivos_conocidos':[str(did)],
              'fragmentos_con_ancla':fragments,'exhaustiva':False,'permiso_remoto':d['permiso_remoto'],
              'revision_humana_requerida':True,'criterio':'Soporte de al menos un aspecto, no respuesta completa ni juicio causal global.'}
            guardar(RAIZ/'outputs/evaluacion_intensiva/referencias'/(qid+'.json'),g);done.append(qid)
            qrels[qid]={k:g[k] for k in ('documento_id','pagina','archivo_sha256','qrels_documentos_positivos_conocidos','fragmentos_con_ancla','exhaustiva')}
    # Estas mixtas cuentan con contraste numérico y contexto nacional/temporal
    # efectivamente leído. No extrapolar el resto de anotaciones a otras geografías.
    annotations=json.loads((RAIZ/'evaluacion/anotaciones_documentales_desarrollo.json').read_text(encoding='utf-8'))
    for theme in ('estabilizacion','cee','desarrollismo'):
        case=next(c for c in cases.values() if c['tipo']=='mixta' and c['grupo']==theme)
        ann=next(a for a in annotations if a['tema']==theme)
        numerical=RAIZ/'outputs/evaluacion_intensiva/referencias'/(case['id']+'.json')
        document=RAIZ/'outputs/evaluacion_intensiva/referencias'/(ann['preguntas'][0]+'.json')
        if not numerical.exists() or not document.exists():continue
        g=json.loads(numerical.read_text(encoding='utf-8'));d=json.loads(document.read_text(encoding='utf-8'))
        if g.get('numerica_estado')!='preparado' or d.get('estado')!='preparado':continue
        g.update(estado='preparado',documental=d,respuesta_esperada={'numerica':'Celdas originales verificadas','documental':d['respuesta_esperada']});guardar(numerical,g)
        qrels[case['id']]={k:d[k] for k in ('documento_id','pagina','archivo_sha256','qrels_documentos_positivos_conocidos','fragmentos_con_ancla','exhaustiva')}
    guardar(RAIZ/'evaluacion/qrels_desarrollo.json',{'anotacion':'Asistida, fuentes originales contrastadas; positivos conocidos no exhaustivos. Sin etiquetas finales.','preguntas':qrels})
    print(json.dumps({'preparadas':done,'pendientes_contraste_original':pending},ensure_ascii=False))

if __name__=='__main__':main()

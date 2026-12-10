"""Contabilidad y preservación verificables del lote; sin inferencia generativa."""
import json,shutil
from collections import Counter
from pathlib import Path
from memoria_economica.evaluacion.referencias import RAIZ,guardar,sha
from memoria_economica.rag.almacenamiento.base import conectar
from memoria_economica.rag.motor.permisos import PoliticaPermisos
from memoria_economica.rag.recuperacion.modelo import configuracion_modelo

def main():
    batch=json.loads((RAIZ/'config/ampliacion_fase4.json').read_text(encoding='utf-8'));ids=batch['fuentes'];p=PoliticaPermisos()
    catalog=json.loads((RAIZ/'config/fuentes.json').read_text(encoding='utf-8'));sources={s['id']:s for s in catalog['fuentes']}
    manifest=json.loads((RAIZ/'data/manifests/fuentes.json').read_text(encoding='utf-8'));downloads={s['id']:s for s in manifest['fuentes']}
    out={'fecha':'2026-12-10','inicio':{'documentos':258,'paginas':31624,'fragmentos':78508,'observaciones':10704424},'lote':batch['lote'],'fuentes':[],'descartes':batch['descartes']}
    with conectar(solo_lectura=True) as db:
        out['fin']={k:db.execute(sql).fetchone()[0] for k,sql in {
            'documentos':'SELECT count(*) FROM documentos WHERE activo=1',
            'paginas':'SELECT count(*) FROM paginas p JOIN documentos d USING(documento_id) WHERE d.activo=1',
            'fragmentos':'SELECT count(*) FROM fragmentos_vigentes',
            'series_activas':'SELECT count(*) FROM series WHERE activo=1',
            'observaciones_almacenadas':'SELECT count(*) FROM observaciones',
            'territorios_catalogo':'SELECT count(*) FROM territorios',
            'territorios_con_datos':'SELECT count(DISTINCT territorio_id) FROM series WHERE activo=1'}.items()}
        print('Contabilidad documental obtenida',flush=True)
        # Conteo vigente real, no confundir ediciones antiguas con datos activos.
        out['fin']['observaciones']=db.execute('SELECT count(*) FROM observaciones_vigentes').fetchone()[0]
        out['fuentes_integradas_datos']=db.execute('SELECT count(DISTINCT fuente_id) FROM series WHERE activo=1').fetchone()[0]
        out['fin']['sqlite_bytes']=(RAIZ/'data/processed/memoria_economica.sqlite3').stat().st_size
        out['frecuencias_series']=[dict(r) for r in db.execute('SELECT frecuencia,count(*) AS series FROM series WHERE activo=1 GROUP BY frecuencia')]
        new_ids=[];counts=Counter();tokens=[]
        for sid in ids:
            d=db.execute('SELECT d.*,a.sha256 FROM documentos d JOIN archivos a USING(archivo_id) WHERE d.fuente_id=? AND d.activo=1',(sid,)).fetchone()
            if not d:raise ValueError('Falta documento de lote: '+sid)
            rights=p.documento(d['sha256'],d['documento_id'],sid)
            if not rights:raise ValueError('Falta revisión individual')
            frags=list(db.execute('SELECT fragmento_id,tokens,texto,sha256_texto,pagina_inicio,pagina_fin FROM fragmentos_vigentes WHERE documento_id=?',(d['documento_id'],)))
            new_ids.extend(r['fragmento_id'] for r in frags);tokens.extend(r['tokens'] for r in frags)
            for f in frags:
                if f['tokens']>448:raise ValueError('Fragmento excede contrato')
                if __import__('hashlib').sha256(f['texto'].encode()).hexdigest()!=f['sha256_texto']:raise ValueError('Texto alterado')
            for k in ('groq_extractos','local_extractos','llm_local_extractos'):counts[k]+=bool(rights.get(k,False))
            files=downloads[sid]['archivos'];bytes_originales=sum(a['bytes'] for a in files if a['papel']=='original_descargado')
            out['fuentes'].append({'id':sid,'documento_id':str(d['documento_id']),'titulo':d['titulo'],'autor':d['autor'],'fecha_publicacion':d['fecha_publicacion'],
                'url':sources[sid]['url'],'fecha_descarga':downloads[sid].get('fecha_descarga_utc'),'archivo_sha256':d['sha256'],
                'paginas':db.execute('SELECT count(*) FROM paginas WHERE documento_id=?',(d['documento_id'],)).fetchone()[0],
                'fragmentos':len(frags),'licencia':rights['licencia'],'permiso_local':rights.get('llm_local_extractos',rights['groq_extractos']),
                'permiso_remoto':rights['groq_extractos'],'bytes_originales':bytes_originales,'alcance_declarado':sources[sid]['matriz'],
                'jsonl_previos':[r[0] for r in db.execute("SELECT json_extract(metadatos_json,'$.estructuracion_previa.ruta') FROM documentos WHERE documento_id=?",(d['documento_id'],))]})
        out['lote_medidas']={'identificados':len(ids)+len(batch['descartes']),'descargados':len(ids),'procesados':len(out['fuentes']),'autorizados_llm_local':counts['llm_local_extractos'],
            'autorizados_groq_nuevos':counts['groq_extractos'],'bibliograficos_candidatos_no_integrados':len(batch['descartes']),
            'fragmentos_nuevos_vigentes':len(new_ids),'paginas_nuevas':sum(s['paginas'] for s in out['fuentes']),
            'bytes_originales_nuevos':sum(s['bytes_originales'] for s in out['fuentes']),
            'tokens':{'min':min(tokens),'max':max(tokens),'media':sum(tokens)/len(tokens),'histograma':dict(Counter('0–127' if t<128 else '128–255' if t<256 else '256–383' if t<384 else '384–448' for t in tokens))}}
        out['permisos_totales']={'documentos_revisados':len(p.documentos),'local_llm_operativos':sum(d.get('llm_local_extractos',d['groq_extractos']) and not d.get('saldo_previo_no_certificado') for d in p.documentos.values())}
        out['formatos_documentales_reales']=[dict(r) for r in db.execute('SELECT a.formato,count(*) AS documentos FROM documentos d JOIN archivos a USING(archivo_id) WHERE d.activo=1 GROUP BY a.formato')]
        out['ejemplos_formatos_datos']=[]
        for sid in ['mpd_2023','wb_ny_gdp_mktp_kd','eurostat_pib_pc']:
            r=db.execute('SELECT s.fuente_id,o.observacion_id,a.formato,a.sha256,o.localizador_json FROM series s JOIN observaciones_vigentes o USING(serie_id) JOIN archivos a USING(archivo_id) WHERE s.fuente_id=? LIMIT 1',(sid,)).fetchone()
            if r:out['ejemplos_formatos_datos'].append(dict(r))
        out['comprobacion_bancos']={name:sha(RAIZ/'evaluacion'/name) for name in ['banco_desarrollo.json','banco_final.json']}
        original=json.loads((RAIZ/'evaluacion/manifest.json').read_text(encoding='utf-8'))['archivos']
        if any(original[k]!=v for k,v in out['comprobacion_bancos'].items()):raise ValueError('Banco alterado')
        out['antecedente_cobertura_cuantitativa']={'ruta':'docs/cobertura_sqlite.json','sha256':sha(RAIZ/'docs/cobertura_sqlite.json'),
            'fecha_original':'2026-12-07','nota':'Observaciones intactas en esta fase documental. Matriz histórica previa reutilizada, no reevaluada como cobertura factual universal.'}
    out['espacio_libre_bytes']=shutil.disk_usage(RAIZ).free
    out['notas']=['Páginas HTML/TXT virtuales, referencias por líneas; no equiparar a páginas PDF.',
        'Cobertura declarada no acredita pasaje útil para cualquier pregunta; periodos OWID no delimitados se conservan desconocidos.',
        'Se conservan estados no_clasificado, estimado, reconstrucción y previsión; no convertirlos en observados.',
        'No se crean agregados de PIB continental desde tasas nacionales. Europa/Asia requieren definición y series compatibles.']
    guardar(RAIZ/'docs/fase4/corpus.json',out);print(json.dumps({'fin':out['fin'],'lote':out['lote_medidas']},ensure_ascii=False))

if __name__=='__main__':main()

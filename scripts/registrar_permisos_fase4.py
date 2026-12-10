"""Decisiones de este lote revisado, vinculadas a archivo y documento individuales.

No amplía autorizaciones remotas. Una edición distinta exige otra revisión.
"""
import json
from memoria_economica.rag.ingesta.adquisicion import RAIZ,guardar_json,huella
from memoria_economica.rag.almacenamiento.base import conectar
from memoria_economica.rag.motor.permisos import PoliticaPermisos,palabras

def main():
    batch=json.loads((RAIZ/'config/ampliacion_fase4.json').read_text(encoding='utf-8'))
    catalog=json.loads((RAIZ/'config/fuentes.json').read_text(encoding='utf-8'));sources={s['id']:s for s in catalog['fuentes']}
    manifest=json.loads((RAIZ/'data/manifests/fuentes.json').read_text(encoding='utf-8'));downloads={s['id']:s for s in manifest['fuentes']}
    policy_path=RAIZ/'config/permisos_contexto.json';policy=json.loads(policy_path.read_text(encoding='utf-8'));reviews=[]
    revision_path=RAIZ/'config/revisiones_fase4.json'
    if not revision_path.exists():raise ValueError('Falta la revisión individual congelada; no se conceden permisos automáticamente')
    frozen={d['fuente_id']:d for d in json.loads(revision_path.read_text(encoding='utf-8'))['documentos']}
    with conectar(solo_lectura=True) as db:
        for sid in batch['fuentes']:
            s=sources[sid];lic=catalog['licencias'][s['licencia_id']]
            d=db.execute('SELECT d.*,a.sha256,a.ruta_local FROM documentos d JOIN archivos a USING(archivo_id) WHERE d.fuente_id=? AND d.activo=1',(sid,)).fetchone()
            if not d:raise ValueError('Falta documento procesado: '+sid)
            expected=frozen.get(sid)
            if not expected or expected['archivo_sha256']!=d['sha256'] or expected['documento_id']!=d['documento_id']:
                raise ValueError('Edición sin revisión individual: '+sid+'. Revisar licencia y versión antes de autorizar.')
            if huella(RAIZ/d['ruta_local'])!=d['sha256']:raise ValueError('Edición alterada')
            pages=list(db.execute('SELECT numero,sha256_texto,texto_original FROM paginas WHERE documento_id=? ORDER BY numero',(d['documento_id'],)))
            legal_url=s.get('url_editor') or s['url']
            if s['licencia_id']=='owid_texto':legal_url='https://ourworldindata.org/faqs'
            elif s['licencia_id']=='state_milestones_cc0':legal_url=lic['url']
            elif sid=='ice_moncloa_cee_2005':legal_url='https://www.revistasice.com/index.php/ICE/article/view/842'
            elif sid=='adb_china_sustainable_2019':legal_url=lic['url']
            if sid=='ec_crisis_europe_2009' and 'Reproduction is authorised' not in pages[1]['texto_original']:raise ValueError('Aviso no coincide')
            avisos=['Síntesis/traducción local propia, sin aval de la institución; consulte la fuente original.']
            if s['licencia_id']=='ice_ncsa':avisos.append('Adaptación académica no comercial de ICE, CC BY-NC-SA 4.0; atribución al autor y enlace en la referencia. Adaptaciones compartidas bajo esa licencia, independiente de la licencia del código.')
            if s['licencia_id']=='owid_texto':avisos.append('Originalmente publicado por los autores identificados en Our World in Data, CC BY 4.0. Traducción no oficial, no autorizada institucionalmente ni avalada. No es una republicación editada del artículo; terceros y gráficos excluidos.')
            if s['licencia_id']=='state_milestones_cc0':avisos.append('Milestones es una colección retirada y no actualizada; perspectiva institucional estadounidense, sin aval.')
            e={'fuente_id':sid,'documento_id':d['documento_id'],'archivo_sha256':d['sha256'],'titulo':d['titulo'],'institucion':s['institucion'],'url_original':s['url'],
                'licencia':lic['nombre'],'condicion':lic['condiciones'],'url_oficial':legal_url,'perfil_verificado':'fase4_revision_individual_local',
                'justificacion':'Versión individual contrastada con licencia de su artículo o aviso expreso de la obra; uso académico local de narrativa propia con atribución. No se habilita proveedor remoto ni redistribución de originales.',
                'categoria':'dominio_publico' if s['licencia_id']=='state_milestones_cc0' else 'reutilizacion_condicionada',
                'groq_extractos':False,'llm_local_extractos':True,'local_extractos':True,'recuperacion_textual':True,
                'envio_completo':False,'redistribucion_original_por_aplicacion':False,'fecha_revision':'2026-12-10',
                'paginas_obra':len(pages),'palabras_obra':palabras(' '.join(p['texto_original'] for p in pages)),
                'paginas_muestreadas':[p['numero'] for p in pages[:2]],'paginas_avisos_revisadas':[{'pagina':p['numero'],'sha256_texto':p['sha256_texto']} for p in pages[:2]],
                'max_caracteres_por_consulta':1800,'max_palabras_acumuladas':None,'fraccion_maxima':None,'avisos_respuesta':avisos,
                'alcance':'Narrativa propia, extractos acotados, sin tablas, figuras ni citas identificables de terceros. Solo Ollama local. Revisión asistida; no dictamen jurídico ni lectura semántica humana de cada párrafo.'}
            policy['documentos'][d['sha256']]=e;reviews.append(e)
    policy['fecha_revision']='2026-12-10';guardar_json(policy_path,policy)
    guardar_json(RAIZ/'config/revisiones_fase4.json',{'version':1,'fecha':'2026-12-10','documentos':reviews,'nota':'Las fuentes candidatas descartadas no son documentos integrados. No cambia ninguna decisión previa.'})
    PoliticaPermisos();print(json.dumps({'decisiones_individuales':len(reviews),'groq_nuevos':0,'llm_local_nuevos':len(reviews)}))

if __name__=='__main__':main()

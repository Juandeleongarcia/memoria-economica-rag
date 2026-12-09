"""Matriz de menciones verificables, inventario y exclusiones; no presume respondibilidad."""
import json
from collections import Counter
from memoria_economica.evaluacion.referencias import RAIZ,guardar
from memoria_economica.rag.almacenamiento.base import conectar
from memoria_economica.rag.motor.permisos import PoliticaPermisos

TEMAS={
 'economia_pre1914':['gold standard','patrón oro','1900'],
 'primera_guerra':['First World War','Primera Guerra Mundial'],
 'hiperinflacion':['hyperinflation','hiperinflación'],
 'gran_depresion':['Great Depression','Gran Depresión'],
 'new_deal':['New Deal'],
 'segunda_guerra':['Second World War','Segunda Guerra Mundial'],
 'bretton_woods':['Bretton Woods'],
 'plan_marshall':['Marshall Plan','Plan Marshall'],
 'reconstruccion':['reconstruction','reconstrucción'],
 'historia_espana':['Spanish economy','economía española'],
 'estabilizacion1959':['Plan de Estabilización','stabilization plan'],
 'petroleo':['oil shock','oil crisis','crisis del petróleo'],
 'estanflacion':['stagflation','estanflación','Great Inflation'],
 'deuda_latam':['Latin American debt','deuda latinoamericana'],
 'reformas_china':['China reform','Chinese reforms','reformas chinas'],
 'japon_crisis':['Japan financial','Japanese banking','crisis japonesa'],
 'urss':['Soviet Union','Unión Soviética'],
 'globalizacion':['globalization','globalisation','globalización'],
 'euro':['monetary union','unión monetaria'],
 'crisis_asiatica':['Asian crisis','crisis asiática'],
 'crisis_financiera2008':['global financial crisis','crisis financiera global'],
 'deuda_europea':['sovereign debt crisis','crisis de deuda soberana'],
 'pandemia':['COVID','pandemic','pandemia'],
 'inflacion_reciente':['energy prices','precios energéticos'],
 'comercio_desigualdad':['trade','comercio','inequality','desigualdad'],
 'productividad_empleo_deuda':['productivity','productividad','employment','empleo','debt','deuda']}


def main():
    db=conectar(solo_lectura=True);policy=PoliticaPermisos();ids=json.loads((RAIZ/'config/ampliacion_estrategica.json').read_text(encoding='utf-8'))['fuentes']
    docs={d['documento_id']:dict(d) for d in db.execute('SELECT d.*,a.sha256 FROM documentos d JOIN archivos a USING(archivo_id) WHERE d.activo=1')}
    decisions={did:policy.documento(d['sha256'],did,d['fuente_id']) for did,d in docs.items()}
    matrix={}
    for theme,terms in TEMAS.items():
        expr=' OR '.join('"'+t.replace('"','""')+'"' for t in terms)
        matches=list(db.execute('SELECT DISTINCT f.documento_id FROM fragmentos_fts JOIN fragmentos_vigentes f ON f.fragmento_id=fragmentos_fts.rowid WHERE fragmentos_fts MATCH ?',(expr,)))
        docids=[r[0] for r in matches if r[0] in decisions and decisions[r[0]] and decisions[r[0]]['recuperacion_textual']]
        allowed=[d for d in docids if decisions[d]['groq_extractos'] and not decisions[d].get('saldo_previo_no_certificado')]
        matrix[theme]={'terminos':terms,'documentos_con_mencion':len(docids),'con_permiso_remoto_registrado_operativo':len(allowed),
            'fuentes_nuevas_con_mencion':sorted({docs[d]['fuente_id'] for d in allowed if docs[d]['fuente_id'] in ids}),
            'muestra_fuentes':sorted({docs[d]['fuente_id'] for d in allowed})[:8]}
    added=[]
    for did,d in docs.items():
        if d['fuente_id'] not in ids:continue
        added.append({'fuente_id':d['fuente_id'],'documento_id':str(did),'titulo':d['titulo'],'sha256':d['sha256'],
            'paginas':db.execute('SELECT count(*) FROM paginas WHERE documento_id=?',(did,)).fetchone()[0],
            'fragmentos':db.execute('SELECT count(*) FROM fragmentos_vigentes WHERE documento_id=?',(did,)).fetchone()[0],
            'narrativa_no_observaciones':True,'geografia_declarada':json.loads(d['geografia_json'])})
    excluded=[{'fuente_id':d['fuente_id'],'documento_id':str(did),'motivo':decisions[did]['justificacion']} for did,d in docs.items() if decisions[did] and not decisions[did]['recuperacion_textual']]
    manifest=json.loads((RAIZ/'data/manifests/fuentes.json').read_text(encoding='utf-8'))
    report={'fecha':'2026-12-09','fuentes_catalogo':len(manifest['fuentes']),'estados_descarga':dict(Counter(f['estado'] for f in manifest['fuentes'])),
        'documentos_activos':len(docs),'paginas':db.execute('SELECT count(*) FROM paginas p JOIN documentos d USING(documento_id) WHERE d.activo=1').fetchone()[0],
        'fragmentos_vigentes':db.execute('SELECT count(*) FROM fragmentos_vigentes').fetchone()[0],
        'nuevas_fuentes':added,'nuevas_observaciones':0,
        'groq_registrados':sum(bool(p and p['groq_extractos']) for p in decisions.values()),
        'groq_operativos_antes_de_cupos_y_pasajes':sum(bool(p and p['groq_extractos'] and not p.get('saldo_previo_no_certificado')) for p in decisions.values()),
        'matriz_menciones':matrix,'excluidos_almacenamiento_distribucion':excluded,
        'distribucion_corpus':{'autorizada':False,'originales_textos_sqlite_faiss_embeddings_modelos_excluidos_git':True,
            'regla':'No distribuir la base o índice completos: contienen legado restringido. No se prepara paquete del corpus. Cualquier futuro exportador requiere lista positiva individual de redistribución, independiente de Groq, y exclusión de textos/vectores restringidos.'},
        'limites':['Menciones léxicas no equivalen a evidencia causal, cobertura exhaustiva ni respuesta correcta.',
            '120 permisos operativos no garantizan extracto narrativo elegible, pertinencia o saldo disponible.',
            'La nueva tanda refuerza sobre todo historia monetaria y relaciones internacionales; persisten desequilibrios regionales y necesidad de más fuentes académicas contrastables.',
            'OpenStax U.S. History descartado: aviso oficial restringe ingestión en ofertas generativas sin permiso escrito. No se descarga ni elude mediante otra versión.']}
    guardar(RAIZ/'docs/optimizacion/cobertura_estrategica.json',report);db.close()
    print(json.dumps({k:v for k,v in report.items() if k not in ('matriz_menciones','nuevas_fuentes','limites','excluidos_almacenamiento_distribucion')},ensure_ascii=False))


if __name__=='__main__':main()

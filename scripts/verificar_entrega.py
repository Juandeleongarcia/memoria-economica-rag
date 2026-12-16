"""Censo reproducible de recursos locales y comprobación SQL; cero generaciones.

No descarga, no reconstruye y no lee conversaciones ni credenciales.
"""
import hashlib
import json
import sqlite3
import sys
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
from memoria_economica.rag.almacenamiento.consultas import Consultas
from memoria_economica.rag.motor.catalogo import Catalogo
from memoria_economica.rag.motor.cuantitativo import Cuantitativo
from memoria_economica.rag.motor.local import MotorLocal

ROOT=Path(__file__).resolve().parents[1]

def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
def actualizar_permisos(stats):
    db=ro(ROOT/'data/processed/memoria_economica.sqlite3')
    policy=load(ROOT/'config/permisos_contexto.json')['documentos']
    if isinstance(policy,dict):policy=list(policy.values())
    extra_policy=load(ROOT/'data/processed/historico_fase9/permisos.json')['documentos']
    policy+=list(extra_policy.values()) if isinstance(extra_policy,dict) else extra_policy
    authorized={int(d['documento_id']) for d in policy if d.get('llm_local_extractos',d.get('groq_extractos',False)) and d['recuperacion_textual'] and not d.get('saldo_previo_no_certificado')}
    grouped=dict(db.execute('SELECT documento_id,count(*) FROM fragmentos_vigentes GROUP BY documento_id'))
    mainids=set(grouped);db.close()
    extra=ro(ROOT/'data/processed/historico_fase9/unidades.sqlite3')
    docs=Counter(int(loads['documento_id']) for (raw,) in extra.execute('SELECT obj FROM unidades') if (loads:=json.loads(raw)))
    extra.close()
    stats.update(permisos_versiones_registradas=len(policy),versiones_autorizadas_registro=len(authorized),
        principal_documentos_autorizados_disponibles=len(mainids&authorized),
        principal_fragmentos_autorizados=sum(n for i,n in grouped.items() if i in authorized),
        complementario_documentos=len(docs),complementario_unidades=sum(docs.values()),
        complementario_documentos_autorizados=len(set(docs)&authorized),
        complementario_unidades_autorizadas=sum(n for i,n in docs.items() if i in authorized),
        versiones_autorizadas_disponibles=len((mainids|set(docs))&authorized))

def censo():
    dbpath=ROOT/'data/processed/memoria_economica.sqlite3';db=ro(dbpath)
    count=lambda sql:db.execute(sql).fetchone()[0]
    stats={'fecha_utc':datetime.now(timezone.utc).isoformat(),'python':sys.version.split()[0],
           'sqlite':sqlite3.sqlite_version,'generaciones':0,
           'documentos_registrados_sqlite':count('SELECT count(*) FROM documentos'),
           'documentos_activos_sqlite':count('SELECT count(*) FROM documentos WHERE activo=1'),
           'paginas_registradas':count('SELECT count(*) FROM paginas'),
           'paginas_documentos_activos':count('SELECT count(*) FROM paginas p JOIN documentos d USING(documento_id) WHERE d.activo=1'),
           'fragmentos_vigentes':count('SELECT count(*) FROM fragmentos_vigentes'),
           'documentos_con_fragmentos':count('SELECT count(DISTINCT documento_id) FROM fragmentos_vigentes'),
           'observaciones_almacenadas':count('SELECT count(*) FROM observaciones'),
           'observaciones_vigentes':count('SELECT count(*) FROM observaciones_vigentes'),
           'series_activas':count('SELECT count(*) FROM series WHERE activo=1'),
           'indicadores_series_activas':count('SELECT count(DISTINCT indicador_id) FROM series WHERE activo=1'),
           'territorios_series_activas':count('SELECT count(DISTINCT territorio_id) FROM series WHERE activo=1'),
           'fuentes_series_activas':count('SELECT count(DISTINCT fuente_id) FROM series WHERE activo=1'),
           'bytes_sqlite':dbpath.stat().st_size}
    db.close();actualizar_permisos(stats)
    active=load(ROOT/'indexes/e5/activo.json');base=ROOT/'indexes/e5'/active['generacion']
    primary=load(base/'manifiesto.json');supp=load(ROOT/'indexes/historico_fase9/manifest.json')
    stats['indices']=[]
    for path,metadata,key in [(base/'indice.faiss',primary,'sha256_indice'),(ROOT/'indexes/historico_fase9/indice.faiss',supp,'indice_sha256')]:
        with path.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
        stats['indices'].append({'ruta':path.relative_to(ROOT).as_posix(),'vectores':metadata.get('fragmentos',metadata.get('unidades')),'sha256':actual,'coincide_manifiesto':actual==metadata[key]})
    stats['vectores_totales']=sum(i['vectores'] for i in stats['indices'])
    return stats

def main():
    stats=load(ROOT/'docs/entrega/recursos_verificados.json') if '--solo-sql' in sys.argv else censo()
    if '--solo-sql' in sys.argv:actualizar_permisos(stats)
    stats['pruebas_sql_sin_llm']=[]
    with Consultas() as q:
        catalog=Catalogo(q);m=MotorLocal.__new__(MotorLocal);m.q=q;m.catalogo=catalog;m.cuantitativo=Cuantitativo(q,catalog)
        try:
            cases=['Muestra la evolución del PIB de China desde 1978 hasta la actualidad',
                   'Compara la inflación y la tasa de desempleo en Francia e Italia entre 2010 y 2015',
                   'Compara las consecuencias de la crisis de 2008 en España y Alemania']
            for question in cases:
                p=m.interpretar_local(question)
                row={'pregunta':question,'plan':p.model_dump(),'nota':m._intervalo_interpretado,'llamadas_llm':0}
                if not p.aclaracion:
                    result=m.cuantitativo.ejecutar(p)
                    row.update(observaciones=len(result['observaciones']),tablas=len(result['tablas']),graficos=len(result['graficos']),faltantes=result['faltantes'])
                stats['pruebas_sql_sin_llm'].append(row)
        finally:catalog.cerrar()
    dest=ROOT/'docs/entrega';dest.mkdir(parents=True,exist_ok=True)
    (dest/'recursos_verificados.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in stats.items() if k!='pruebas_sql_sin_llm'},ensure_ascii=False,indent=2))
    for row in stats['pruebas_sql_sin_llm']:print(json.dumps(row,ensure_ascii=False))
    if not all(i['coincide_manifiesto'] for i in stats['indices']):raise SystemExit(1)

if __name__=='__main__':main()

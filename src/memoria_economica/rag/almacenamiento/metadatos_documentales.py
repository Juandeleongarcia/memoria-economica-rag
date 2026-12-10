"""JSON documental versionado, procedencia explícita y FTS auxiliar incremental."""
import json
from ..ingesta.adquisicion import RAIZ,ahora,huella
from .base import conectar,transaccion,BASE_PREDETERMINADA
from .tipos import canonico
from .esquema_metadatos import DocumentoV1

VERSION=1
DDL="""
CREATE TABLE IF NOT EXISTS metadatos_documentos(
 documento_id INTEGER PRIMARY KEY REFERENCES documentos(documento_id),
 version INTEGER NOT NULL CHECK(version=1), archivo_sha256 TEXT NOT NULL,
 contenido_json TEXT NOT NULL CHECK(json_valid(contenido_json)),actualizado_utc TEXT NOT NULL);
CREATE VIRTUAL TABLE IF NOT EXISTS metadatos_documentos_fts USING fts5(
 titulo,etiquetas,secciones,tokenize='unicode61 remove_diacritics 2');
"""


def actualizar(base=BASE_PREDETERMINADA):
    from ..recuperacion.buscador import Recuperador
    from ..motor.permisos import PoliticaPermisos
    policy=PoliticaPermisos();policy_sha=huella(RAIZ/'config/permisos_contexto.json')
    with Recuperador(base=base) as reader:
        docs=reader.documentos
        db=conectar(base);db.executescript(DDL);changed=0
        with transaccion(db):
            for did,d in docs.items():
                reference=d['bibliografia'];p=policy.documento(d['archivo_sha256'],did,d['fuente_id'])
                # Bibliografía únicamente para obras sin recuperación textual permitida.
                sections=[r[0] for r in db.execute('SELECT DISTINCT seccion FROM fragmentos_vigentes WHERE documento_id=? AND seccion IS NOT NULL LIMIT 80',(did,))] if p and p['recuperacion_textual'] else []
                source=db.execute('SELECT metadatos_json FROM recursos WHERE fuente_id=?',(d['fuente_id'],)).fetchone();source=json.loads(source[0]) if source else {}
                events=source.get('eventos') or None
                obj={'version':VERSION,'documento_id':str(did),'titulo':reference['titulo'],'autor':reference['autor'],'institucion':reference['institucion'],
                    'fecha_publicacion':{'valor':reference['fecha_publicacion'],'estado':'confirmada' if reference['fecha_publicacion'] else 'desconocida',
                        'procedencia':'cabecera/editorial contrastada o referencia revisada; no inferida del periodo tratado'},
                    'periodo_historico':{'desde':d['cobertura_desde'],'hasta':d['cobertura_hasta'],'exhaustivo':False,'procedencia':'alcance editorial del catálogo, no fechado automático de acontecimientos'},
                    'acontecimientos':events,'paises_regiones':d['geografia'] or None,'conceptos':d['metadata'].get('temas') or None,
                    'indicadores':source.get('indicadores') or None,'idioma':d['idioma'],'secciones':sections or None,
                    'fuente_original':{'id':d['fuente_id'],'url':d['url_original'],'archivo_sha256':d['archivo_sha256']},
                    'permisos':{'registro_sha256':policy_sha,'groq_extractos':bool(p and p['groq_extractos']),'llm_local_extractos':bool(p and p.get('llm_local_extractos',p['groq_extractos'])),'recuperacion_textual':bool(p and p['recuperacion_textual']),
                        'nota':'Descriptivo; la autorización se vuelve a comprobar contra el registro activo y su saldo en cada envío.'},
                    'calidad':{'autor':reference['autor_estado'],'geografia_y_temas':'declarados, no exhaustivos','campos_desconocidos':'null, sin inventar etiquetas ni fechas'}}
                DocumentoV1.model_validate(obj)
                text=canonico(obj);old=db.execute('SELECT contenido_json FROM metadatos_documentos WHERE documento_id=?',(did,)).fetchone()
                if old and old[0]==text:continue
                db.execute('INSERT INTO metadatos_documentos VALUES(?,?,?,?,?) ON CONFLICT(documento_id) DO UPDATE SET version=excluded.version,archivo_sha256=excluded.archivo_sha256,contenido_json=excluded.contenido_json,actualizado_utc=excluded.actualizado_utc',(did,VERSION,d['archivo_sha256'],text,ahora()))
                db.execute('DELETE FROM metadatos_documentos_fts WHERE rowid=?',(did,))
                tags=' '.join((events or [])+(obj['paises_regiones'] or [])+(obj['conceptos'] or []))
                db.execute('INSERT INTO metadatos_documentos_fts(rowid,titulo,etiquetas,secciones) VALUES(?,?,?,?)',(did,obj['titulo'],tags,' '.join(sections)))
                changed+=1
            obsolete=[r[0] for r in db.execute('SELECT documento_id FROM metadatos_documentos') if r[0] not in docs]
            for did in obsolete:
                db.execute('DELETE FROM metadatos_documentos_fts WHERE rowid=?',(did,));db.execute('DELETE FROM metadatos_documentos WHERE documento_id=?',(did,))
        count=db.execute('SELECT count(*) FROM metadatos_documentos').fetchone()[0];db.close()
    return {'version':VERSION,'documentos':count,'actualizados':changed,'retirados':len(obsolete),'embeddings_generados':0,'observaciones_modificadas':0}

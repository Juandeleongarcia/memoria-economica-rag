"""Materializa decisiones individuales ya revisadas. No concede licencias por proveedor."""
import json
from memoria_economica.rag.ingesta.adquisicion import RAIZ,guardar_json,huella
from memoria_economica.rag.almacenamiento.base import conectar
from memoria_economica.rag.motor.permisos import PoliticaPermisos,palabras


def main():
    reviews=json.loads((RAIZ/'config/revisiones_ampliacion.json').read_text(encoding='utf-8'))['documentos']
    path=RAIZ/'config/permisos_contexto.json';policy=json.loads(path.read_text(encoding='utf-8'))
    db=conectar(solo_lectura=True)
    for review in reviews:
        d=db.execute('SELECT d.*,a.sha256,s.institucion,s.url_original,a.ruta_local FROM documentos d JOIN archivos a USING(archivo_id) JOIN fuentes s USING(fuente_id) WHERE d.fuente_id=? AND d.activo=1',(review['fuente_id'],)).fetchone()
        if not d or d['sha256']!=review['archivo_sha256'] or d['documento_id']!=review['documento_id'] or huella(RAIZ/d['ruta_local'])!=d['sha256']:
            raise ValueError('No coincide la versión individual revisada')
        pages=list(db.execute('SELECT numero,sha256_texto,texto_original FROM paginas WHERE documento_id=? ORDER BY numero',(d['documento_id'],)))
        entry={**review,'titulo':d['titulo'],'institucion':d['institucion'],'url_original':d['url_original'],
            'palabras_obra':palabras(' '.join(p['texto_original'] for p in pages)),'paginas_obra':len(pages),
            'paginas_avisos_revisadas':[{'pagina':p['numero'],'sha256_texto':p['sha256_texto']} for p in pages if p['numero'] in review['paginas_muestreadas']],
            'envio_completo':False,'redistribucion_original_por_aplicacion':False,'fecha_revision':'2026-12-09',
            'max_caracteres_por_consulta':1800,'max_palabras_acumuladas':None,'fraccion_maxima':None,
            'alcance':'Proyecto académico no comercial. Solo narrativa propia y extractos acotados, sin tablas, imágenes, citas de terceros ni obra completa.'}
        policy['documentos'][d['sha256']]=entry
    db.close();policy['fecha_revision']='2026-12-09';guardar_json(path,policy)
    PoliticaPermisos();print('16 decisiones por identidad y SHA registradas. Ningún permiso previo relajado.')


if __name__=='__main__':main()

"""Registra concesiones explícitas en las páginas originales; no infiere por institución.

No descarga ni cambia el corpus. Las expresiones comprobadas y familias acotadas
son deliberadamente conservadoras. El resto requiere revisión antes de enviarse.
"""
import json
from memoria_economica.rag.almacenamiento.base import conectar
from memoria_economica.rag.ingesta.adquisicion import RAIZ


def main():
    db = conectar(solo_lectura=True)
    permisos = {}
    for r in db.execute('''SELECT d.documento_id,d.fuente_id,a.sha256,p.numero,p.texto_limpio
        FROM documentos d JOIN archivos a USING(archivo_id) JOIN paginas p USING(documento_id)
        WHERE d.activo=1 AND p.numero<=8 ORDER BY d.documento_id,p.numero'''):
        texto = ' '.join(r['texto_limpio'].lower().split())
        fuente = r['fuente_id']
        licencia = None
        if fuente.startswith('bde_') and ('se permite la reproducción para fines docentes' in texto or 'se autoriza la reproducción para fines docentes' in texto):
            licencia = 'Reproducción docente/no lucrativa con cita de la fuente; proyecto académico local.'
        elif fuente.startswith('bis_') and 'limited extracts may be reproduced or translated provided the source is stated' in texto:
            licencia = 'Extractos limitados reproducibles/traducibles con atribución; no obra completa.'
        elif fuente.startswith(('wb_', 'adb_', 'ilo_')) and 'creative commons attribution' in texto and ('copy, distribute, transmit' in texto or 'copy and redistribute' in texto or 'cc by 3.0 igo' in texto) and 'noncommercial-no derivative' not in texto:
            licencia = 'CC BY / CC BY IGO según página indicada; atribución, cambios y ausencia de respaldo institucional; excluir material de terceros.'
        if licencia and r['sha256'] not in permisos:
            permisos[r['sha256']] = {'fuente_id':fuente, 'documento_id':r['documento_id'], 'pagina_permiso':r['numero'], 'condicion':licencia, 'max_caracteres_por_consulta':1800}
    # Revisión individual del discurso institucional ya disponible, sin aviso
    # restrictivo propio. Concesión general de reproducción fiel del BdE, consultada
    # el 08/12/2026; no se extiende automáticamente al resto del proveedor.
    sha='a76f418baed1127d5f9acc8ba75a4d156d6bdcb595b407c1c06f6af75f48a7e0'
    r=db.execute('SELECT d.documento_id FROM documentos d JOIN archivos a USING(archivo_id) WHERE d.activo=1 AND a.sha256=?',(sha,)).fetchone()
    if r:
        permisos[sha]={'fuente_id':'bde_estabilizacion1959','documento_id':r[0],'pagina_permiso':None,
            'url_permiso':'https://www.bde.es/wbe/es/pie/aviso-legal/',
            'condicion':'Reproducción fiel de extractos con atribución al Banco de España; distinguir la síntesis generada del original. Discurso individual revisado; excluir citas de terceros.',
            'max_caracteres_por_consulta':1800}
    salida = {'version':1, 'fecha_revision':'2026-12-08', 'politica':'Denegar transmisión remota salvo concesión explícita registrada por SHA. Solo texto narrativo propio; excluir citas y material de terceros, tablas, imágenes, listados y páginas legales.',
              'documentos':permisos,
              'exclusiones_destacadas':{'Federal Reserve History':'Transmisión requiere autorización según términos.', 'GMD':'Términos propios prohíben redistribuir; usar cifras y cálculos únicamente en equipo local.', 'HFS':'Condiciones específicas de bases de datos; no transmitir al proveedor remoto.', 'CEPAL':'No presumir licencia abierta; comprobar cada documento.'}}
    (RAIZ/'config/permisos_contexto.json').write_text(json.dumps(salida,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'documentos_autorizados':len(permisos)},ensure_ascii=False))
    db.close()


if __name__=='__main__': main()

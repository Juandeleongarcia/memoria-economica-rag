"""Mide cobertura nacional española sin cargar una base ni armonizar series."""
import json
from memoria_economica.rag.ingesta.adquisicion import RAIZ, ahora, guardar_json, huella
from memoria_economica.rag.ingesta.cobertura import inspeccionar_serie


def main():
    path=RAIZ/'data/manifests/fuentes.json';m=json.loads(path.read_text(encoding='utf-8'));series={}
    perfiles={'banco_mundial_zip','gmd','imf_serie','eurostat','ocde','wid','ilostat','bis_bulk','bde_monetario'}
    for f in m['fuentes']:
        if f['estado']!='descargada':continue
        if f.get('perfil') not in perfiles and f['id'] not in {'jst_r6','mpd_2023','hfs_general','ine_paro'}:continue
        if f.get('perfil')=='wid' and f['id']!='wid_es':continue
        if f.get('perfil')=='ilostat' and not f['id'].startswith('ilo_esp_'):continue
        r=inspeccionar_serie(f,{'ESP':'economia','ES':'economia','Spain':'economia'},{'ESP','ES','Spain','España'})
        if r and r['celdas_numericas_no_nulas']:
            series[f['id']]=r
    guardar_json(RAIZ/'docs/cobertura_espana.json',{'fecha_utc':ahora(),'manifiesto_sha256':huella(path),'series':series,
        'seleccion_territorial':['ESP','ES','Spain','España'],'limites':['Solo España nacional, sin comunidades de la EPA ni agregados europeos.',
        'Conserva códigos y unidades originales: no suma ni armoniza series entre fuentes.','Rangos de valores numéricos no garantizan continuidad ni observación realizada. GMD y WEO incluyen previsiones.','Documentos con salarios o comercio en tablas PDF no se cuentan como series estructuradas hasta cotejar y extraer sus cifras.']})
    print('Cobertura española medida:',len(series),'recursos tabulares, sin red ni carga SQL.')


if __name__=='__main__':main()

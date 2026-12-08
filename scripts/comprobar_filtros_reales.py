"""Filtros y trazabilidad sobre documentos reales; sin inferencia ni nuevas fuentes."""
from memoria_economica.rag.recuperacion.buscador import Recuperador,Filtros
from memoria_economica.rag.recuperacion.indice import json_atomico
from memoria_economica.rag.ingesta.adquisicion import RAIZ,ahora


def main():
    casos=[]
    with Recuperador() as r:
        for nombre,filtros in [
            ('fuente_y_periodo_no_exhaustivo',Filtros(fuentes=('bde_autarquia_exterior',),desde=1959,hasta=1959)),
            ('idioma',Filtros(idiomas=('es',))),
            ('geografia',Filtros(territorios=('Spain',))),
            ('tema',Filtros(temas=('politica_monetaria',))),
            ('periodo_desconocido',Filtros(fuentes=('gmd_apendice',),desde=1959,hasta=1959)),
            ('fuente_inexistente',Filtros(fuentes=('fuente_inexistente_de_prueba',)))]:
            q='historical data' if nombre=='periodo_desconocido' else 'Plan de Estabilización 1959'
            x=r.buscar(q,metodo='lexica',top_k=3,filtros=filtros)
            if filtros.fuentes:assert all(f['referencia']['fuente_id'] in filtros.fuentes for f in x['resultados'])
            if nombre=='idioma':assert all(f['idioma']=='es' for f in x['resultados'])
            if nombre=='fuente_y_periodo_no_exhaustivo':
                assert x['resultados'];assert all('periodo_fuera_alcance_declarado_no_exhaustivo' in f['metadatos_filtro_desconocidos'] for f in x['resultados'])
            if nombre=='fuente_inexistente':assert not x['resultados']
            trazabilidad=[]
            for f in x['resultados']:
                assert f['referencia']['paginas_offsets']
                for ref in f['referencia']['paginas_offsets']:
                    p=r.db.execute('SELECT texto_limpio,documento_id FROM paginas WHERE pagina_id=?',(ref['pagina_id'],)).fetchone()
                    assert p['documento_id']==f['documento_id'];assert 0<=ref['inicio_en_pagina']<ref['fin_en_pagina']<=len(p['texto_limpio'])
                trazabilidad.append({'fragmento_id':f['fragmento_id'],'fuente_id':f['referencia']['fuente_id'],'pagina':f['referencia']['pagina_inicio'],
                    'idioma':f['idioma'],'avisos':f['metadatos_filtro_desconocidos']})
            casos.append({'caso':nombre,'resultados':trazabilidad,'correcto':True})
    json_atomico(RAIZ/'docs/filtros_reales.json',{'fecha_utc':ahora(),'correcto':True,'casos':casos,
        'limite':'Fuente e idioma se filtran; los ámbitos editoriales no exhaustivos se conservan señalados. Coincidencia de territorio/tema/periodo requiere leer el fragmento.'})
    print('Seis comprobaciones de filtros y referencias reales superadas.')


if __name__=='__main__':main()

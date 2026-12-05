"""Selección dirigida, explícita y sin red para reforzar huecos históricos."""
import argparse
import json
from memoria_economica.rag.ingesta.adquisicion import RAIZ, guardar_json, validar_catalogo

BDE='https://www.bde.es/f/webbde/SES/Secciones/Publicaciones/PublicacionesSeriadas/'
EHE=BDE+'EstudiosHistoriaEconomica/'

# id, institución, título, URL primaria, inicio/fin, región, temas.
ESPANA=[
 ('bde_ley1921','bde','100 años de la Ley de Ordenación Bancaria de 1921',EHE+'Fic/BE-EHE-76.pdf',1900,1930,['actividad','politica_monetaria','sistema_financiero','precios','comercio']),
 ('bde_dinero1883','bde','La teoría cuantitativa del dinero. La demanda de dinero en España: 1883–1998',EHE+'Fic/roja72.pdf',1900,1998,['actividad','politica_monetaria','precios']),
 ('bde_ipc_historico','bde','La inflación en España. Un índice de precios de consumo, 1830–2012',EHE+'Fic/roja64.pdf',1900,2012,['precios','empleo_salarios']),
 ('bde_crisis_cambiarias','bde','Crisis cambiarias y políticas de intervención en España, 1880–1975',EHE+'Fic/roja66.pdf',1900,1975,['politica_monetaria','sistema_financiero','comercio']),
 ('bde_historia1782','bde','The Banco de España, 1782–2017. The history of a central bank',EHE+'Files/roja73e.pdf',1900,2017,['politica_monetaria','sistema_financiero','finanzas_publicas','guerras_reconstruccion']),
 ('bde_gran_banca','bde','El comportamiento de la gran banca en España, 1921–1974',EHE+'Fic/roja48.pdf',1921,1974,['sistema_financiero','desarrollo','finanzas_publicas']),
 ('bde_patron_oro','bde','Ventajas y riesgos del patrón oro para la economía española, 1850–1913',EHE+'Fic/roja47.pdf',1900,1913,['politica_monetaria','precios','comercio']),
 ('bde_estabilizacion1959','bde','La contribución del Banco de España al Plan de Estabilización de 1959','https://www.bde.es/f/webbde/INF/MenuHorizontal/SobreElBanco/Conferencias/2019/MALO.pdf',1940,1965,['actividad','politica_monetaria','finanzas_publicas','comercio','desarrollo']),
 ('moncloa_textos','mpr','Los Pactos de la Moncloa, Colección Informe 17','https://www.mpr.gob.es/servicios2/publicaciones/vol17/descarga/Coleccion-Informe-17-Los-Pactos-de-la-Moncloa.pdf',1973,1982,['finanzas_publicas','precios','empleo_salarios','politica_monetaria']),
 ('moncloa_cabrera','cepc','Los Pactos de la Moncloa: acuerdos políticos frente a la crisis','https://www.cepc.gob.es/sites/default/files/2022-06/36172mercedescabrerahyp26.pdf',1973,1978,['finanzas_publicas','empleo_salarios','precios']),
 ('uc3m_primo_presupuesto','uc3m','La política presupuestaria de la Dictadura de Primo de Rivera: ¿una reconsideración necesaria?','https://e-archivo.uc3m.es/bitstreams/21afbf52-f6fa-45c9-ab4f-586efd10fc16/download',1923,1930,['finanzas_publicas','actividad','desarrollo']),
 ('uc3m_salarios_mercados','uc3m','La integración de los mercados de trabajo en España, 1850–1930','https://e-archivo.uc3m.es/bitstreams/69f83a79-f8c7-426f-9c6c-b82ef4f9ed79/download',1900,1930,['empleo_salarios','precios','desarrollo']),
 ('ujaen_siglo_economia','ujaen','España (1923–2023): un siglo de economía','https://ruja.ujaen.es/server/api/core/bitstreams/5af25754-fc15-4562-89b1-3ea07f140a4c/content',1923,2023,['actividad','desarrollo','finanzas_publicas','empleo_salarios','comercio','guerras_reconstruccion']),
 ('ulpgc_historia_economica','ulpgc','Historia económica mundial y de España. Materiales de estudio','https://accedacris.ulpgc.es/bitstream/10553/1180/1/3886.pdf',1900,2000,['actividad','desarrollo','comercio','energia','guerras_reconstruccion']),
 ('bde_notas_tipos1938','bde','Notas estadísticas relativas a las series históricas de los tipos de interés del Banco de España, 1938–1998',BDE+'NotasEstadisticas/22/Fich/nest16.pdf',1938,1998,['politica_monetaria','sistema_financiero']),
 ('bde_money_spain','bde','Money in Spain. New historical statistics, 1830–1998',BDE+'DocumentosTrabajo/18/Files/dt1806e.pdf',1900,1998,['politica_monetaria','sistema_financiero','finanzas_publicas']),
 ('uc3m_segunda_republica','uc3m','Aproximación a los estudios sobre la economía en la Segunda República española hasta 1936','https://e-revistas.uc3m.es/index.php/REVHISTO/article/download/4297/2863',1931,1936,['actividad','finanzas_publicas','empleo_salarios','desarrollo']),
 ('bde_cambio_estructural','bde','El proceso de cambio estructural de la economía española desde una perspectiva histórica',BDE+'DocumentosOcasionales/19/Fich/do1907.pdf',1900,2018,['actividad','desarrollo','empleo_salarios']),
 ('bde_constitucion25','bde','Una visión macroeconómica de los veinticinco años de vigencia de la Constitución española',BDE+'DocumentosOcasionales/03/Fic/do0307.pdf',1973,2003,['actividad','politica_monetaria','finanzas_publicas','energia','empleo_salarios','comercio']),
 ('bde_adhesion_cee','bde','La entrada de España en la Comunidad Europea: balance macroeconómico','https://www.bde.es/f/webbde/SES/Secciones/Publicaciones/InformesBoletinesRevistas/BoletinEconomico/01/Fich/be0110_art4.pdf',1986,2001,['actividad','comercio','finanzas_publicas','desarrollo']),
]
INTERNACIONAL=[
 ('lse_india_tecnologia','lse','Useful and Reliable: Technological Transformation in Colonial India','https://eprints.lse.ac.uk/113442/1/Roy_Technology_and_Culture_post_copyedited_version_March_2021.pdf',1900,1947,'India',['desarrollo','actividad','empleo_salarios','comercio']),
 ('hitotsubashi_japon_industria','hitotsubashi','Industrialization and External Relations: Industrialization of Japan, 1887–1969','https://hermes-ir.lib.hit-u.ac.jp/hermes/ir/re/7972/HJeco0180200330.pdf',1900,1969,'Japón',['desarrollo','actividad','comercio']),
 ('rieti_japon_algodon','rieti','Industrial Development, Firm Dynamics and Patterns of Productivity Growth: Cotton-spinning in Prewar Japan, 1894–1924','https://www.rieti.go.jp/jp/publications/dp/08e021.pdf',1900,1924,'Japón',['desarrollo','actividad','empleo_salarios','comercio']),
 ('lse_china_mecanismos','lse','Performance and Mechanisms of the Maoist Economy: A Holistic Approach, 1950–1980','https://www.lse.ac.uk/Economic-History/Assets/Documents/WorkingPapers/Economic-History/2022/WP345.pdf',1950,1980,'China',['actividad','desarrollo','empleo_salarios','finanzas_publicas']),
 ('wb_china_industria_empleo','wb','Industrialization, technology and employment in the People’s Republic of China','https://documents1.worldbank.org/curated/en/824001468771854639/pdf/multi0page.pdf',1950,1980,'China',['actividad','desarrollo','empleo_salarios']),
 ('wb_china_industria_urbana','wb','Industrial change and urban development in China: WPS3806','https://documents1.worldbank.org/curated/en/260841468019146874/pdf/wps3806.pdf',1950,2005,'China',['actividad','desarrollo','comercio','poblacion']),
 ('warwick_urss_produccion','warwick','Soviet industrial production, 1928 to 1955: real growth and hidden inflation','https://warwick.ac.uk/fac/soc/economics/staff/mharrison/public/jce00.pdf',1928,1955,'Europa del Este y URSS',['actividad','desarrollo','precios','guerras_reconstruccion']),
 ('nber_urss_transformacion','nber','Was Stalin Necessary for Russia’s Economic Development?','https://www.nber.org/system/files/working_papers/w19425/w19425.pdf',1900,1940,'Europa del Este y URSS',['actividad','desarrollo','empleo_salarios','guerras_reconstruccion']),
 ('ebrd_transicion1999','ebrd','Transition Report 1999: Ten years of transition','https://www.ebrd.com/publications/transition-report-1999-english.pdf',1989,1999,'Europa del Este y URSS',['actividad','desarrollo','precios','sistema_financiero','desigualdad_pobreza']),
 ('lse_india_capacidad_fiscal','lse','State Capacity and the Economic History of Colonial India','https://eprints.lse.ac.uk/100723/3/Roy_State_Capacity_Copy_edit.pdf',1900,1947,'India',['finanzas_publicas','desarrollo','comercio']),
 ('lse_africa_moneda_comercio','lse','Trade and Money in British West Africa, 1912–1970','https://eprints.lse.ac.uk/128610/1/project_muse_962969.pdf',1912,1970,'África',['politica_monetaria','comercio','desarrollo','finanzas_publicas']),
]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--coleccion',choices=['espana','internacional'],required=True);p.add_argument('--incorporar',action='store_true');a=p.parse_args()
    c=json.loads((RAIZ/'config/fuentes.json').read_text(encoding='utf-8'));ids={f['id'] for f in c['fuentes']};urls={f['url'] for f in c['fuentes']}
    for inst,nombre,url in [('mpr','Ministerio de la Presidencia','https://www.mpr.gob.es/'),('cepc','Centro de Estudios Políticos y Constitucionales','https://www.cepc.gob.es/'),('uc3m','Universidad Carlos III de Madrid','https://e-archivo.uc3m.es/'),('ujaen','Universidad de Jaén','https://ruja.ujaen.es/'),('ulpgc','Universidad de Las Palmas de Gran Canaria','https://accedacris.ulpgc.es/'),('hitotsubashi','Hitotsubashi University','https://hermes-ir.lib.hit-u.ac.jp/'),('warwick','University of Warwick / autores','https://warwick.ac.uk/fac/soc/economics/staff/mharrison/public/'),('nber','NBER / autores','https://www.nber.org/research/data'),('ebrd','European Bank for Reconstruction and Development','https://www.ebrd.com/home/news-and-events/publications/economics/transition-reports.html')]:
        c['licencias'].setdefault(inst,{'nombre':nombre,'url':url,'condiciones':'Acceso público para consulta académica; respetar derechos de autores/editor y versión depositada. No se presupone licencia abierta ni se redistribuyen originales.'})
    nuevas=[]
    filas=[(*r[:6],'España',r[6]) for r in ESPANA] if a.coleccion=='espana' else INTERNACIONAL
    for ident,inst,titulo,url,inicio,fin,region,temas in filas:
        if ident in ids or url in urls:continue
        nuevas.append({'id':ident,'institucion_id':inst,'institucion':c['licencias'][inst]['nombre'],'nombre':titulo,'url':url,'url_editor':url,'archivo':ident+'.pdf','formato':'PDF','tipo':'documental','licencia_id':inst,'perfil':'','indicadores':[],'unidades':'Contexto original; no observaciones armonizadas','metodologia':'Selección dirigida a un hueco histórico. Documento completo independiente; no sumar capítulos/derivados. Conservar autor, fuentes y discrepancias metodológicas.','cobertura_temporal_declarada':f'{inicio}–{fin}','cobertura_geografica_declarada':region,'eventos':[],'lote':'refuerzo_08_'+a.coleccion,'matriz':{'periodo':[inicio,fin],'regiones':[region],'temas':temas}})
    if a.incorporar:
        c['fuentes'].extend(nuevas);validar_catalogo(c);guardar_json(RAIZ/'config/fuentes.json',c)
    print('Selecciones nuevas:',len(nuevas),'sin solicitudes de red')


if __name__=='__main__':main()

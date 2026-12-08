"""Contratos locales de rankings, filtros y consultas literales, sin inferencia."""
import unittest
from memoria_economica.rag.recuperacion.buscador import Filtros,admite,fusion_rrf,seleccionar_diversos
from memoria_economica.rag.recuperacion.lexico import consulta_fts
from memoria_economica.rag.recuperacion.calidad import priorizar,rol_texto
from memoria_economica.rag.recuperacion.referencias import bibliografia


class Recuperacion(unittest.TestCase):
    def test_autor_tecnico_no_se_presenta_como_credito_y_revision_exige_hash(self):
        d={'institucion':'CC BY 4.0 para datos','institucion_id':'wb','autores_catalogo':None,'metadata':{},
            'fuente_id':'prueba','archivo_sha256':'a'*64,'titulo':'Etiqueta del catálogo','fecha_publicacion':None}
        r=bibliografia(d,{});self.assertEqual(r['institucion'],'Banco Mundial');self.assertIsNone(r['autor'])
        revision={'prueba':{'archivo_sha256':'b'*64,'pagina':1,'autor':'Autor de prueba','titulo':'Crédito de prueba'}}
        self.assertFalse(bibliografia(d,revision)['revision_bibliografica_aplicada'])
        revision['prueba']['archivo_sha256']='a'*64
        self.assertEqual(bibliografia(d,revision)['autor'],'Autor de prueba')

    def test_rrf_combina_rangos_no_magnitudes_incompatibles(self):
        sem=[{'fragmento_id':1,'puntuacion':0.99},{'fragmento_id':2,'puntuacion':0.9}]
        lex=[{'fragmento_id':2,'puntuacion':-100000},{'fragmento_id':3,'puntuacion':-0.01}]
        r=fusion_rrf(sem,lex);self.assertEqual([x['fragmento_id'] for x in r],[2,1,3])
        self.assertAlmostEqual(r[0]['puntuacion_rrf'],1/61+1/62)
        self.assertEqual(len(fusion_rrf(sem+sem,lex)),3)
        with self.assertRaises(ValueError):fusion_rrf(sem,lex,k=0)
        with self.assertRaises(ValueError):fusion_rrf(sem,lex,k=float('nan'))

    def test_filtros_no_inventan_metadata_ausente(self):
        d={'fuente_id':'tecnica','idioma':'en','cobertura_desde':None,'cobertura_hasta':None,'geografia':[],'metadata':{}}
        f=Filtros(desde=1959,hasta=1959,territorios=('España',),temas=('estabilizacion',))
        self.assertTrue(admite(d,f)[0]);self.assertEqual(set(admite(d,f)[1]),{'periodo','territorio','temas'})
        self.assertFalse(admite(d,Filtros(desde=1959,conservar_desconocidos=False))[0])
        self.assertFalse(admite(d,Filtros(idiomas=('es',)))[0])
        d.update(cobertura_desde=2000,cobertura_hasta=2020);self.assertTrue(admite(d,f)[0])
        d['metadata']['cobertura_exhaustiva']=True;self.assertFalse(admite(d,f)[0]);d['metadata'].pop('cobertura_exhaustiva')
        d['geografia']=['Mundo'];self.assertTrue(admite(d,Filtros(territorios=('España',)))[0])
        d['geografia']=['Europa'];self.assertTrue(admite(d,Filtros(territorios=('Spain',)))[0])
        d['geografia']=['España'];self.assertTrue(admite(d,Filtros(territorios=('Europa',)))[0])
        d['geografia']=['América Latina'];self.assertTrue(admite(d,Filtros(territorios=('Brasil',)))[0])
        d['geografia']=['Europa'];self.assertTrue(admite(d,Filtros(territorios=('territorio no catalogado',)))[0])
        with self.assertRaises(ValueError):Filtros(desde=2000,hasta=1900)
        with self.assertRaises(ValueError):Filtros(fuentes='tecnica')
        with self.assertRaises(ValueError):Filtros(desde='1959')

    def test_alcance_editorial_no_descarta_el_contexto_de_1959(self):
        d={'fuente_id':'ensayo','idioma':'es','cobertura_desde':1940,'cobertura_hasta':1958,
           'geografia':['España'],'metadata':{'temas':['comercio']}}
        f=Filtros(desde=1959,hasta=1959,temas=('politica_monetaria',),territorios=('Europa',))
        ok,avisos=admite(d,f);self.assertTrue(ok)
        self.assertIn('periodo_fuera_alcance_declarado_no_exhaustivo',avisos)
        self.assertIn('tema_no_catalogado_no_exhaustivo',avisos)
        self.assertFalse(admite(d,Filtros(desde=1959,conservar_desconocidos=False))[0])

    def test_alias_bilingues_y_operadores_como_texto(self):
        expresion,_=consulta_fts('¿Qué fue la Gran Depresión?');self.assertIn('"great depression"',expresion)
        expresion,_=consulta_fts('política monetaria del BCE');self.assertIn('"monetary policy"',expresion);self.assertIn('"european central bank"',expresion)
        expresion,_=consulta_fts('"; DROP TABLE fuentes; --');self.assertIn('"drop"',expresion);self.assertNotIn(';',expresion)
        self.assertEqual(consulta_fts('¿y de la?')[0],'')
        with self.assertRaises(ValueError):consulta_fts('x\x00y')

    def test_diversidad_y_solapamiento_conservan_referencias(self):
        def candidato(cid,doc,a,b,sha):return {'fragmento_id':cid,'documento_id':doc,'offset_inicio':a,'offset_fin':b,'sha256_texto':sha,'referencia':{'documento_id':doc}}
        cs=[candidato(1,1,0,100,'a'),candidato(2,1,10,110,'b'),candidato(3,2,0,100,'a'),candidato(4,3,0,100,'c')]
        r=seleccionar_diversos(cs,3);self.assertEqual([x['fragmento_id'] for x in r],[1,4])
        self.assertEqual(r[0]['referencias_adicionales'],[{'documento_id':2}])
        r=seleccionar_diversos(cs,1)
        self.assertEqual(len(r),1);self.assertEqual(r[0]['referencias_adicionales'],[{'documento_id':2}])

    def test_prioridad_contextual_no_confunde_otro_pais_con_la_consulta(self):
        def c(cid,texto,titulo,score):return {'fragmento_id':cid,'texto':texto,'referencia':{'titulo':titulo},'seccion':'','puntuacion_rrf':score}
        candidatos=[c(1,'Industrialización de otro territorio','Ensayo técnico',0.03),
                    c(2,'Industrialization in China','Ensayo técnico',0.01),
                    c(3,'China. University Press\nJournal of Economics\nUnpublished.','Referencias',0.04)]
        r,anclas=priorizar('Industrialización de China',candidatos)
        self.assertEqual(r[0]['fragmento_id'],2);self.assertIn('china',anclas)
        self.assertEqual(r[0]['puntuacion_rrf'],0.01)
        self.assertEqual(rol_texto('Un párrafo con contenido.'),'contenido')
        r,_=priorizar('crisis del petróleo de 1973',[c(1,'Crisis del petróleo de 1979','Ensayo',0.04),c(2,'Crisis del petróleo de 1973','Ensayo',0.01)])
        self.assertEqual(r[0]['fragmento_id'],2)


if __name__=='__main__':unittest.main()

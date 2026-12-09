"""Contratos del evaluador: no Groq, no ajustes sobre el conjunto final."""
from decimal import Decimal
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from memoria_economica.evaluacion.referencias import banco,calcular,guardar,Originales,sha
from memoria_economica.evaluacion.metricas import relevancia,calificar_control,distribucion
from memoria_economica.evaluacion.ejecucion import ordenar

RAIZ=Path(__file__).resolve().parents[1]
tempfile.tempdir=str(RAIZ/'.cache')

class TestEvaluacion(unittest.TestCase):
    def test_particion_fija_sin_grupos_compartidos(self):
        dev=banco('desarrollo');final=banco('final')
        self.assertEqual((len(dev),len(final)),(220,60));self.assertEqual(len({r['pregunta'] for r in dev+final}),280)
        self.assertFalse({r['grupo'] for r in dev}&{r['grupo'] for r in final})

    def test_banco_modificado_se_bloquea(self):
        with patch('memoria_economica.evaluacion.referencias.sha',return_value='alteracion'):
            with self.assertRaises(ValueError):banco('desarrollo')

    def test_oraculo_decimal_y_tasas_no_suma(self):
        self.assertEqual(Decimal(calcular(['100','110'],'porcentual')),Decimal(10))
        self.assertEqual(Decimal(calcular(['10','10'],'tasas_compuestas')),Decimal(21))
        self.assertEqual(Decimal(calcular(['2.5','3.7'],'puntos_porcentuales')),Decimal('1.2'))
        self.assertEqual(Decimal(calcular(['1','8','3'],'media')),Decimal(4))
        self.assertEqual(calcular(['1','8','3'],'minimo'),'1')
        self.assertEqual(calcular(['1','8','3'],'maximo'),'8')

    def test_cagr_usa_anios_no_numero_de_registros(self):
        self.assertAlmostEqual(float(calcular(['100','121'],'cagr',anios=2)),10,places=12)

    def test_metricas_no_inventan_etiquetas(self):
        self.assertIsNone(relevancia(['1','2'],[]))
        r=relevancia(['4','2','2','9'],['2','8'])
        self.assertEqual(r['recall_positivos_conocidos'],.5);self.assertEqual(r['reciprocal_rank'],.5)
        self.assertEqual(relevancia(['4'],['2'])['reciprocal_rank'],0)

    def test_latencias_no_inventan_observaciones_ausentes(self):
        self.assertEqual(distribucion([None])['n'],0)
        self.assertIsNone(distribucion([])['p95_rango_mas_proximo'])
        r=distribucion([0,None,1,2,100])
        self.assertEqual((r['n'],r['mediana'],r['p95_rango_mas_proximo']),(4,1.5,100))

    def test_no_puntua_semantica_desde_estado_suficiente(self):
        self.assertIsNone(calificar_control('premisa_falsa','suficiente'))
        self.assertFalse(calificar_control('fuera_ambito','ambigua'))
        self.assertTrue(calificar_control('ambigua','ambigua'))

    def test_reanudacion_orden_y_seguimientos(self):
        cases=[{'id':'B','grupo':'f','tipo':'seguimiento','turno':1},{'id':'A','grupo':'f','tipo':'seguimiento','turno':0},{'id':'C','grupo':'c','tipo':'fuera_ambito'}]
        self.assertEqual([x['id'] for x in ordenar(cases)],['C','A','B'])

    def test_celdas_originales_no_aceptan_float_redondeado(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'a.csv';p.write_text('Country Name,Country Code,Indicator Name,Indicator Code,2000\nPrueba,ZZZ,Indice,I,1.000000000000000001\n',encoding='utf-8')
            row={'ruta_local':'a.csv','formato':'CSV','observacion_id':1,'valor_decimal':'1.000000000000000001','archivo_sha256':sha(p),'localizador_json':json.dumps({'fila_csv':2,'columna':'2000'})}
            with patch('memoria_economica.evaluacion.referencias.RAIZ',Path(folder)),patch('memoria_economica.rag.almacenamiento.lectores.RAIZ',Path(folder)):
                originals=Originales();originals.precargar([row]);self.assertTrue(originals.comprobar(row))
                self.assertFalse(originals.comprobar(row|{'valor_decimal':'1.0'}))

    def test_guardado_reemplaza_archivo_completo(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'resultado.json';guardar(p,{'estado':'pendiente'});guardar(p,{'estado':'completo'})
            self.assertEqual(json.loads(p.read_text(encoding='utf-8')),{'estado':'completo'});self.assertFalse(p.with_suffix('.json.tmp').exists())

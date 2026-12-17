"""Formato determinista sin modificar cifras ni añadir inferencias generativas."""
import unittest
from memoria_economica.rag.motor.descriptivo import frase_valor


class TestFormatoNumerico(unittest.TestCase):
    def test_denominador_y_procedencia_solo_si_constan(self):
        o={'observacion_id':1,'periodo_original':'2013','valor_decimal':'26.090000000000001','magnitud':'porcentaje',
           'unidad':'Unemployment, total (% of total labor force) (modeled ILO estimate)','fuente_nombre':'Banco Mundial'}
        s=frase_valor(o,'España','Tasa de Tasa de desempleo')
        self.assertIn('la tasa de desempleo en España fue del 26,09 % de la población activa',s)
        self.assertIn('Organización Internacional del Trabajo',s);self.assertIn('[O1]',s)
        self.assertEqual(o['valor_decimal'],'26.090000000000001')
        o['unidad']='%';self.assertNotIn('población activa',frase_valor(o,'España','Desempleo'))
        self.assertNotIn('Organización Internacional',frase_valor(o,'España','Desempleo'))

    def test_siglas_y_unidades(self):
        o={'observacion_id':2,'periodo_original':'2023','valor_decimal':'1234.567','magnitud':'moneda','unidad':'USD corrientes','fuente_nombre':'Fuente de prueba'}
        s=frase_valor(o,'Territorio','PIB nominal')
        self.assertIn('el PIB nominal',s);self.assertIn('1.234,57 USD corrientes',s)


if __name__=='__main__':unittest.main()

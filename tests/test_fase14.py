"""Regresiones de segmentación y conservación; no certifican calidad del LLM."""
import unittest
from memoria_economica.rag.recuperacion.cobertura import oraciones
from memoria_economica.rag.motor.pasajes import conservar


class TestContextoFiel(unittest.TestCase):
    def test_siglas_abreviaturas_y_decimales(self):
        text='Dr. J. M. Keynes worked with the U.S. Treasury. Output fell 3.14 percent. See Fig. 2 and pp. 10–12. Another sentence.'
        parts=[text[a:b] for a,b in oraciones(text)]
        self.assertIn('Dr. J. M. Keynes worked with the U.S. Treasury.',parts)
        self.assertIn('Output fell 3.14 percent.',parts)
        self.assertIn('See Fig. 2 and pp. 10–12.',parts)
        self.assertEqual(''.join(parts).replace(' ',''),text.replace(' ',''))

    def test_referencia_permanece_con_oracion(self):
        text='La producción creció.[12] después cambió el comercio. Otra oración.'
        parts=[text[a:b] for a,b in oraciones(text)]
        self.assertEqual(parts[0],'La producción creció.[12]')
        self.assertEqual(parts[1],'después cambió el comercio.')

    def test_no_descartar_roles_por_anios_distintos(self):
        text='Negotiations started in 1942. In 1944 the IMF was created. It provided financial assistance for temporary deficits.'
        ev=[{'id':'D1','titulo':'Documento fixture','texto':text}]
        passages,diag=conservar('What did the institution do?',ev,3600)
        self.assertEqual(passages['P1']['texto'],text)
        self.assertEqual(diag['evidencias_omitidas'],[])

    def test_presupuesto_no_corta_siglas(self):
        text='The U.S. Treasury provided financial assistance. The programme continued for several years.'
        passages,_=conservar('financial assistance',[{'id':'D1','titulo':'Fixture','texto':text}],60)
        self.assertEqual(passages['P1']['texto'],'The U.S. Treasury provided financial assistance.')


if __name__=='__main__':unittest.main()

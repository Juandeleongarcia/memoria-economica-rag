"""Regresiones funcionales con otros años/países, sin modelo real."""
import unittest
from types import SimpleNamespace
from memoria_economica.rag.motor.local import MotorLocal,deictico_sin_anclaje
from memoria_economica.rag.motor.periodos import intervalo_explicito,consulta_documental
from memoria_economica.rag.motor.descriptivo import sintetizar
from test_fase5a import punto
from test_motor import plan
from memoria_economica.rag.recuperacion.calidad import rol_texto


class TestInterpretacionYPresentacion(unittest.TestCase):
    def test_denominacion_historica_no_es_un_dato_actual(self):
        self.assertFalse(deictico_sin_anclaje('Comenzó lo que hoy se conoce como la crisis.','Explica el acontecimiento'))
        self.assertTrue(deictico_sin_anclaje('Hoy la producción aumenta.','Explica el acontecimiento'))

    def test_catalogo_de_publicaciones_no_es_narracion(self):
        text='1101 ALFA BETA: A research paper.\n1102 GAMMA DELTA: Another paper.\n1103 EPSILON ZETA: A report.'
        self.assertEqual(rol_texto(text),'referencias_o_navegacion_probables')


    def motor(self):
        m=MotorLocal.__new__(MotorLocal)
        m.catalogo=SimpleNamespace(alias={'desempleo':{'desempleo'}},fuentes_solicitadas=lambda *a:[])
        m.q=SimpleNamespace(_db=SimpleNamespace(execute=lambda *a:[{'territorio_id':'FRA','nombre':'France'}]))
        return m

    def test_suceso_no_sustituye_extremos_explicitos(self):
        p=self.motor().interpretar_local('Explica la crisis de 2012 y analiza la tasa de desempleo en Francia entre 2011 y 2018')
        self.assertEqual((p.desde,p.hasta),('2011','2018'));self.assertEqual(p.intencion,'mixta')

    def test_repetir_inicio_no_reduce_intervalo(self):
        p=self.motor().interpretar_local('¿Cómo evolucionó el desempleo en Francia entre 2011 y 2018, cuál fue el máximo y cuántos puntos porcentuales aumentó desde 2011 hasta ese máximo?')
        self.assertEqual((p.desde,p.hasta),('2011','2018'));self.assertEqual(p.operacion,'serie')

    def test_intervalo_invertido_no_se_ordena_para_ocultarlo(self):
        self.assertEqual(intervalo_explicito('entre 2018 y 2011'),['2018','2011'])

    def test_clausulas_documentales_sin_anios_estadisticos(self):
        q='¿Cómo afectó la crisis de 2012 a Francia? Explica sus causas y analiza la evolución de la tasa de desempleo entre 2011 y 2018'
        h=consulta_documental(q);self.assertIn('2012',h);self.assertNotIn('2011',h);self.assertNotIn('2018',h)

    def test_sintesis_conjunta_sin_repeticion_de_cambios_mecanicos(self):
        a=[punto(2011,'4',pais='FRA'),punto(2012,'-2',pais='FRA')]
        b=[punto(2011,'3',pais='DEU'),punto(2012,'-1',pais='DEU')]
        for o in a+b:o['indicador_id']='pib_crecimiento'
        p=plan(indicadores=['pib_crecimiento'],desde='2011',hasta='2012',territorios=['FRA','DEU'],operacion='comparar')
        text=sintetizar([[a,b]],SimpleNamespace(conceptos={}),p)
        self.assertEqual(len(text),3);self.assertIn('comparación',text[0]);self.assertIn('contracción',text[1]);self.assertNotIn('inversiones',' '.join(text))

    def test_historia_sobre_inflacion_no_exige_cifras(self):
        p=self.motor().interpretar_local('¿Qué consecuencias tuvo la crisis sobre el desempleo en Francia?')
        self.assertEqual(p.intencion,'historica');self.assertIsNone(p.aclaracion)


if __name__=='__main__':unittest.main()

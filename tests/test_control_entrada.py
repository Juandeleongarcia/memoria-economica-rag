"""Control previo: sin búsquedas, cálculos ni generación para mensajes sociales."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4
from memoria_economica.rag.motor.entrada import control_inicial,FUERA_AMBITO
from memoria_economica.rag.motor.local import MotorLocal
from memoria_economica.rag.motor.conversaciones import Conversaciones


class TestControlEntrada(unittest.TestCase):
    def test_saludos_gracias_y_despedidas_completos(self):
        for q,t in [('¡Hola!','saludo'),('Buenos días','saludo'),('Hola, ¿cómo estás?','saludo'),('Muchas gracias por tu ayuda','agradecimiento'),('Hasta luego','despedida')]:
            self.assertEqual(control_inicial(q)[0],t)

    def test_fuera_de_ambito_claro_y_ambiguedad(self):
        for q in ['¿Qué tiempo hace en Madrid?','Dame una receta de cocina','Cuéntame un chiste','¿Quién ganó el partido de fútbol?']:
            self.assertEqual(control_inicial(q)[1],'fuera_ambito')
        for q in ['¿Qué pasó?','Ayuda','Crisis','???','¿Puedes ayudarme?','Explícame eso']:
            self.assertEqual(control_inicial(q)[1],'ambigua')
        self.assertEqual(control_inicial('¿Qué puedes hacer?')[0],'presentacion')

    def test_preguntas_validas_y_seguimientos_no_se_filtran(self):
        for q in ['Hola, ¿qué fue Bretton Woods?','Gracias, ¿cuál fue el PIB de Perú en 2023?',
                  '¿Cómo afectó el clima a los precios agrícolas?','¿Qué impacto económico tuvo el fútbol en España?',
                  '¿Cuáles fueron las causas de la Gran Depresión?','¿Y España en el mismo período?',
                  '¿Qué fue el mercantilismo?','¿Cómo evolucionó la población de India?']:
            self.assertIsNone(control_inicial(q),q)

    def test_intenciones_ajenas_sin_listas_de_personas(self):
        for q in ['¿Quién es Cristiano Ronaldo?', '¿Quién escribió Don Quijote de la Mancha?',
                  '¿Quién ganó el Mundial de 2010?', '¿Quién compuso esta canción?',
                  'Hola, ¿quién es esta actriz?', '¿Quién ganó el torneo de tenis?']:
            self.assertEqual(control_inicial(q),('fuera_ambito','fuera_ambito',FUERA_AMBITO),q)
        for q in ['¿Qué impacto económico tuvo el Mundial de 2010?',
                  '¿Qué consecuencias económicas tuvo la Segunda Guerra Mundial?',
                  '¿Cuál fue el PIB de España en 2023?',
                  '¿Quién es el economista que propuso esa reforma?',
                  '¿Quién escribió sobre las causas de la inflación?',
                  '¿Quién ganó con la apertura comercial?', '¿Quién fue Keynes?',
                  '¿Qué fue Bretton Woods?']:
            self.assertIsNone(control_inicial(q),q)

    def test_motor_no_activa_rag_ni_modelo_y_guarda_el_turno(self):
        m=MotorLocal.__new__(MotorLocal);m.cliente=SimpleNamespace(modelo='qwen3.5:4b',generar_local=Mock(side_effect=AssertionError('No generar')))
        m.contexto=SimpleNamespace(recuperar=Mock(side_effect=AssertionError('No recuperar')))
        m.interpretar_local=Mock(side_effect=AssertionError('No interpretar'))
        m.conversaciones=Conversaciones(':memory:')
        try:
            cid=m.conversaciones.nueva()['conversacion_id']
            for q in ['hola','gracias','adiós','¿Qué tiempo hace?','Explica',
                      '¿Quién es Cristiano Ronaldo?','¿Quién escribió Don Quijote?',
                      '¿Quién ganó el Mundial de 2010?']:
                r=m.preguntar(cid,str(uuid4()),q)
                self.assertEqual(r.metricas['numero_llamadas'],0);self.assertEqual(r.metricas['tokens_total'],0)
                self.assertFalse(r.referencias);self.assertTrue(r.respuesta)
                if q.startswith('¿Quién'):
                    self.assertEqual(r.respuesta,FUERA_AMBITO)
                self.assertEqual(m.conversaciones.recuperar(cid,r.consulta_id).respuesta,r.respuesta)
            m.interpretar_local.assert_not_called();m.contexto.recuperar.assert_not_called();m.cliente.generar_local.assert_not_called()
        finally:m.conversaciones.cerrar()


if __name__=='__main__':unittest.main()

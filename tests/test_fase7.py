"""Regresiones de referencias y unidades, sin descargar ni generar."""
import unittest
from unittest.mock import patch
from memoria_economica.llm.fundamentado import interpretar_pasajes
from memoria_economica.rag.motor.fundamentado import ventanas_explicativas

class TestFase7(unittest.TestCase):
    def test_negacion_compuesta_ausente_no_se_aprueba_por_coincidir_palabras(self):
        from memoria_economica.rag.motor.esquemas import Borrador
        from memoria_economica.rag.motor.validacion import validar
        source='Activity declined, inducing governments to introduce restrictions.'
        draft=Borrador.model_validate({'afirmaciones':[{'texto':'La actividad no mejoró ni indujo restricciones.','evidencia_id':'D1','cita_literal':source,'causal':False}],'aspectos_sin_evidencia':[]})
        valid,rejected=validar(draft,[{'evidencia_id':'D1','texto':source}])
        self.assertFalse(valid);self.assertEqual(rejected[0]['motivo'],'negacion_conjunta_no_respaldada')
    def test_porcentajes_equivalentes_no_cambian_unidad(self):
        from memoria_economica.rag.motor.cantidades import numeros_equivalentes
        self.assertTrue(numeros_equivalentes('subió al 20-50%', 'rates of between 20 and 50 per cent.'))
        self.assertTrue(numeros_equivalentes('un 17,5 %', '17.5%'))
        self.assertTrue(numeros_equivalentes('durante 1979-81', 'during 1979–1981'))
        self.assertFalse(numeros_equivalentes('20 puntos porcentuales', '20 per cent'))
        self.assertFalse(numeros_equivalentes('bajó -5%', 'rose 5%'))
        self.assertFalse(numeros_equivalentes('50%', '5%'))

    def test_mapeo_no_comparte_textos_ni_reasigna_citas(self):
        from memoria_economica.llm.por_pasaje import ClientePorPasaje
        from memoria_economica.rag.motor.esquemas import Borrador
        rows=[{'id':'D1','titulo':'Fuente uno','texto':'Primer soporte literal.'},
              {'id':'D2','titulo':'Fuente dos','texto':'Segundo soporte literal.'}]
        payloads=[]
        def responder(http,payload):
            payloads.append(payload)
            raw='Una explicación de la primera fuente.' if len(payloads)==1 else 'Atribución incorrecta. [P9]'
            return raw,{'ttft_segundos':.1,'segundos':.2,'tokens_entrada':10,'tokens_salida':8,'memoria':{}},{'done_reason':'stop'}
        with patch('memoria_economica.llm.por_pasaje.validar_contexto_local',return_value=rows),patch('memoria_economica.llm.por_pasaje.inferir_stream',side_effect=responder):
            cli=ClientePorPasaje(None,None)
            try:result=cli.generar_local('Pregunta general',rows,Borrador)
            finally:cli.cerrar()
        self.assertIn(rows[0]['texto'],payloads[0]['messages'][1]['content'])
        self.assertNotIn(rows[1]['texto'],payloads[0]['messages'][1]['content'])
        self.assertEqual(len(result.afirmaciones),1)
        self.assertEqual(result.afirmaciones[0].evidencia_id,'D1')
        self.assertEqual(cli.ultima_metrica['llamadas'],2)
        self.assertEqual(cli.ultima_metrica['tokens_entrada'],20)

    def test_hasta_cuatro_ideas_sin_perder_las_medidas(self):
        sources={'P'+str(i):{'id':'D'+str(i),'texto':'Soporte literal '+str(i)} for i in range(1,5)}
        claims,missing,reasons=interpretar_pasajes('Factor. [P1]\nCronología. [P2]\nConsecuencia. [P3]\nMedida. [P4]',sources)
        self.assertEqual(len(claims),4);self.assertEqual(claims[-1]['evidencia_id'],'D4');self.assertFalse(reasons)

    def test_referencia_desconocida_no_se_reasigna(self):
        claims,missing,reasons=interpretar_pasajes('Una afirmación. [P9]',{'P1':{'id':'D1','texto':'Texto'}})
        self.assertEqual(claims,[]);self.assertIn('referencia_inexistente',reasons)

    def test_limitacion_no_se_convierte_en_afirmacion_citada(self):
        claims,missing,reasons=interpretar_pasajes('Una afirmación. [P1]\nLIMITACIÓN: Faltan medidas fiscales.',{'P1':{'id':'D1','texto':'Texto'}})
        self.assertEqual(len(claims),1);self.assertEqual(missing,['Faltan medidas fiscales'])

    def test_abreviaturas_y_cuotas_conservan_intervalos_originales(self):
        text=('The U.S. financial system was affected by international monetary conditions and sustained external pressures. '
              'Those conditions had different implications for domestic credit and foreign investment over the following years. ')
        spans=ventanas_explicativas(text)
        self.assertTrue(spans)
        self.assertTrue(any('The U.S. financial' in text[a:b] for a,b in spans))
        self.assertTrue(all(100<=b-a<=950 for a,b in spans))

    def test_no_selecciona_anaforico_sin_pais(self):
        text='This country had a vulnerable financial system and was affected by changes in international investor sentiment and capital flows.'
        self.assertEqual(ventanas_explicativas(text),[])

if __name__=='__main__':unittest.main()

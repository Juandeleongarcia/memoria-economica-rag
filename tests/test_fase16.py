"""Regresiones de corte y plazo; sin llamadas al modelo real."""
import asyncio
import json
from time import perf_counter
import unittest
from unittest.mock import patch,Mock
import httpx
from memoria_economica.llm.ollama import ClienteOllama,ErrorOllama,mantener_equipo_activo
from memoria_economica.rag.motor.esquemas import Borrador
from memoria_economica.rag.motor.validacion import validar
from memoria_economica.rag.motor.local import informar_error_documental
from memoria_economica.rag.motor.esquemas import Respuesta


CONFIG={'presupuesto_caracteres':3600,'presupuesto_multiaspecto_caracteres':3600,
        'preservar_fragmentos':True,'sintesis_ampliada':False,'max_generacion_segundos':1}
EVIDENCE=[{'id':'D1','titulo':'Informe sintético','texto':'La institución facilitaba financiación temporal a los participantes.'}]


class TestCorreccionesTecnicas(unittest.TestCase):
    def test_error_documental_conserva_calculo_sin_declarar_respuesta_completa(self):
        r=Respuesta(conversacion_id='fixture',consulta_id='fixture',pregunta='Consulta mixta',
            respuesta='Dato calculado: 2,50 puntos porcentuales [O1].',estado='parcial',evidencias_cuantitativas=[{'evidencia_id':'O1'}])
        informar_error_documental(r,'Tiempo máximo superado.')
        self.assertIn('2,50 puntos porcentuales [O1]',r.respuesta)
        self.assertIn('Explicación documental no completada',r.respuesta)
        self.assertEqual(r.estado,'error_tecnico');self.assertTrue(r.limitaciones)
    def test_requisito_energetico_temporal_restaura_estado_incluso_si_falla(self):
        function=Mock(side_effect=[0x80000000,0x80000003]);kernel=Mock(SetThreadExecutionState=function)
        with patch('memoria_economica.llm.ollama.sys.platform','win32'), patch('ctypes.WinDLL',return_value=kernel,create=True):
            with self.assertRaises(RuntimeError):
                with mantener_equipo_activo():raise RuntimeError('Fallo sintético')
        self.assertEqual([x.args[0] for x in function.call_args_list],[0x80000003,0x80000000])
    def test_sigla_del_conflicto_conserva_afirmacion_respaldada(self):
        text='Restrictions persisted in the post-WWII era.'
        draft=Borrador.model_validate({'afirmaciones':[{'texto':'Las restricciones persistieron después de la Segunda Guerra Mundial.',
            'evidencia_id':'D1','cita_literal':text,'causal':False}],'aspectos_sin_evidencia':[]})
        good,bad=validar(draft,[{'evidencia_id':'D1','texto':text}]);self.assertEqual(len(good),1);self.assertEqual(bad,[])

    def test_no_confunde_las_dos_guerras(self):
        text='Restrictions persisted in the post-WWII era.'
        draft=Borrador.model_validate({'afirmaciones':[{'texto':'Las restricciones persistieron después de la Primera Guerra Mundial.',
            'evidencia_id':'D1','cita_literal':text,'causal':False}],'aspectos_sin_evidencia':[]})
        good,bad=validar(draft,[{'evidencia_id':'D1','texto':text}]);self.assertEqual(good,[]);self.assertTrue(bad)

    def test_frase_superior_a_350_no_se_corta_y_conserva_referencia(self):
        text='Una explicación suficientemente desarrollada y completa. '*9
        def responder(request):
            data=json.loads(request.content)
            self.assertNotIn('maxLength',data['format']['$defs']['Seleccion']['properties']['texto'])
            self.assertEqual(data['keep_alive'],-1)
            return httpx.Response(200,json={'message':{'content':json.dumps({'afirmaciones':[
                {'texto':text,'pasaje_id':'P1'}],'faltantes':[]})},'done_reason':'stop'})
        with_client=ClienteOllama(CONFIG,transporte=httpx.MockTransport(responder));self.addCleanup(with_client.cerrar)
        draft=with_client.generar_local('Explica la institución',EVIDENCE,Borrador)
        self.assertEqual(draft.afirmaciones[0].texto,text)
        self.assertEqual(draft.afirmaciones[0].cita_literal,EVIDENCE[0]['texto'])

    def test_plazo_total_cancela_peticion_y_no_reintenta(self):
        calls=[];cancelled=[]
        async def lento(request):
            calls.append(1)
            try:await asyncio.sleep(1)
            finally:cancelled.append(1)
        c=ClienteOllama(CONFIG|{'max_generacion_segundos':.04},transporte=httpx.MockTransport(lento));self.addCleanup(c.cerrar)
        start=perf_counter()
        with self.assertRaisesRegex(ErrorOllama,'No se publica una respuesta incompleta'):
            c.generar_local('Explica la institución',EVIDENCE,Borrador)
        self.assertLess(perf_counter()-start,.8)
        self.assertEqual(calls,[1]);self.assertEqual(cancelled,[1]);self.assertTrue(c.ultima_metrica['tiempo_agotado'])

    def test_salida_agotada_no_se_publica(self):
        def cortada(request):return httpx.Response(200,json={'message':{'content':'{"afirmaciones":['},'done_reason':'length'})
        c=ClienteOllama(CONFIG,transporte=httpx.MockTransport(cortada));self.addCleanup(c.cerrar)
        with self.assertRaisesRegex(ErrorOllama,'Salida truncada'):c.generar_local('Explica la institución',EVIDENCE,Borrador)

    def test_cadena_excesiva_se_rechaza_entera_sin_recortar(self):
        def enorme(request):return httpx.Response(200,json={'message':{'content':json.dumps({'afirmaciones':[
            {'texto':'x'*1401,'pasaje_id':'P1'}],'faltantes':[]})},'done_reason':'stop'})
        c=ClienteOllama(CONFIG,transporte=httpx.MockTransport(enorme));self.addCleanup(c.cerrar)
        with self.assertRaisesRegex(ErrorOllama,'no cumple el contrato'):c.generar_local('Explica la institución',EVIDENCE,Borrador)


if __name__=='__main__':unittest.main()

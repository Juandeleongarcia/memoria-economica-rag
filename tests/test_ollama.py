"""Contratos locales; no usa el modelo real ni una conexión de red."""
import json
import unittest
import httpx
from memoria_economica.llm.ollama import ClienteOllama,ErrorOllama
from memoria_economica.rag.motor.esquemas import Borrador


class TestOllama(unittest.TestCase):
    def test_factor_no_es_causa_categorica(self):
        from memoria_economica.rag.motor.local import causalidad_categorica_sin_cita
        from types import SimpleNamespace
        self.assertTrue(causalidad_categorica_sin_cita(SimpleNamespace(texto='El colapso fue causado por la guerra.',cita_literal='The initial factor was the war.')))
        self.assertFalse(causalidad_categorica_sin_cita(SimpleNamespace(texto='El documento señala la guerra como un factor.',cita_literal='The initial factor was the war.')))
    def test_sin_razonamiento_sin_herramientas_sin_claves(self):
        def responder(request):
            self.assertEqual(request.url.host,'127.0.0.1')
            self.assertNotIn('authorization',request.headers)
            body=json.loads(request.content);self.assertIs(body['think'],False)
            self.assertEqual(body['keep_alive'],-1);self.assertNotIn('tools',body)
            self.assertEqual(body['model'],'qwen3.5:4b')
            return httpx.Response(200,json={'message':{'content':'{"afirmaciones":[],"faltantes":[]}'},'done_reason':'stop','prompt_eval_count':10,'eval_count':5})
        c=ClienteOllama();c.http.close();c.http=httpx.Client(base_url='http://127.0.0.1:11434',transport=httpx.MockTransport(responder),trust_env=False)
        self.addCleanup(c.cerrar);r=c.generar_local('Prueba',[{'id':'D1','texto':'Este es un pasaje sintético suficientemente largo para comprobar una referencia local.','titulo':'Prueba'}],Borrador)
        self.assertEqual(r.afirmaciones,[]);self.assertEqual(c.ultima_metrica['tokens_salida'],5)

    def test_servicio_ausente_error_saneado(self):
        def ausente(request):raise httpx.ConnectError('fallo sintético')
        c=ClienteOllama();c.http.close();c.http=httpx.Client(base_url='http://127.0.0.1:11434',transport=httpx.MockTransport(ausente))
        self.addCleanup(c.cerrar)
        with self.assertRaises(ErrorOllama):c.comprobar()

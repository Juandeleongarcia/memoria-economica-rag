import json
import unittest
import httpx
from memoria_economica.rag.motor.pasajes import anclar_oraciones
from memoria_economica.llm.ollama import ClienteOllama
from memoria_economica.rag.motor.esquemas import Borrador


class TestSintesisAdaptativa(unittest.TestCase):
    def test_fecha_y_accion_permanecen_en_ancla_precisa(self):
        text='Negotiations started in 1991. The agreement entered into force in 1994.'
        anchors=anclar_oraciones({'P1':{'texto':text,'titulo':'Fixture','evidencia_id':'D1'}})
        self.assertNotIn('1991',anchors['P1_2']['texto'])
        self.assertIn('1994',anchors['P1_2']['texto'])
        for a in anchors.values():self.assertEqual(text[a['inicio_local']:a['fin_local']],a['texto'])

    def test_pronombre_conserva_antecedente_literal(self):
        text='The firms received financing from the cooperative. They invested the funds in equipment.'
        anchors=anclar_oraciones({'P1':{'texto':text,'titulo':'Fixture','evidencia_id':'D1'}})
        self.assertEqual(anchors['P1_2']['texto'],text)

    def test_mas_de_dos_ideas_sin_obligar_seis_ni_usar_red(self):
        def responder(request):
            data=json.loads(request.content)
            self.assertEqual(data['format']['properties']['afirmaciones']['maxItems'],6)
            self.assertIs(data['think'],False);self.assertNotIn('tools',data)
            definition=data['format']['$defs']['SeleccionAdaptativa']['properties']
            self.assertEqual(definition['texto']['maxLength'],1400)
            labels=definition['pasaje_id']['enum']
            body={'afirmaciones':[{'texto':('Explicación sintética completa sin cortar palabras. '*9 if i==0 else 'Idea sintética '+str(i)),
                                  'pasaje_id':label} for i,label in enumerate(labels[:3])],'faltantes':[]}
            return httpx.Response(200,json={'message':{'content':json.dumps(body)},'done_reason':'stop','prompt_eval_count':100,'eval_count':50})
        c=ClienteOllama({'presupuesto_caracteres':3600,'presupuesto_multiaspecto_caracteres':3600,
                        'preservar_fragmentos':True,'sintesis_ampliada':False,'sintesis_adaptativa':True})
        c.http.close();c.http=httpx.Client(base_url='http://127.0.0.1:11434',transport=httpx.MockTransport(responder),trust_env=False)
        self.addCleanup(c.cerrar)
        text='The institute offered credit. The agency financed infrastructure. The board oversaw repayments.'
        result=c.generar_local('Describe the institutions',[{'id':'D1','titulo':'Fixture','texto':text}],Borrador)
        self.assertEqual(len(result.afirmaciones),3)
        self.assertGreater(len(result.afirmaciones[0].texto),350)
        self.assertTrue(all(a.cita_literal in text for a in result.afirmaciones))


if __name__=='__main__':unittest.main()

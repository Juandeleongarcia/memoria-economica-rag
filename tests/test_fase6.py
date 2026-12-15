"""Contratos del candidato experimental; sin red ni modelos reales."""
import hashlib
import json
import unittest
from types import SimpleNamespace
import httpx
from memoria_economica.llm.historico_simple import interpretar_natural,inferir_stream
from memoria_economica.rag.motor.simple import validar_contexto_local,unidades_literales
from memoria_economica.rag.motor.permisos import PermisoDenegado

class TestFase6(unittest.TestCase):
    def setUp(self):
        self.text='Una descripción histórica suficientemente extensa para comprobar el uso literal de una evidencia documental autorizada. '
        self.sources={'1':{'id':'D7','texto':self.text}}

    def test_referencia_inexistente_no_se_reasigna(self):
        claims,reasons=interpretar_natural('Una explicación. [2]',self.sources)
        self.assertEqual(claims,[]);self.assertIn('referencia_inexistente',reasons)

    def test_texto_sin_cita_y_citas_multiples_no_se_aprueban(self):
        claims,reasons=interpretar_natural('Explicación sin asignación segura. [1][2]',self.sources)
        self.assertEqual(claims,[])
        claims,reasons=interpretar_natural('Una explicación. [1] Otra sin cita.',self.sources)
        self.assertEqual(len(claims),1);self.assertIn('texto_sin_referencia',reasons)

    def test_mapeo_solo_a_etiqueta_predeclarada(self):
        claims,reasons=interpretar_natural('Una explicación. [1]',self.sources)
        self.assertFalse(reasons);self.assertEqual(claims[0]['evidencia_id'],'D7')
        self.assertEqual(claims[0]['cita_literal'],self.text)

    def test_permisos_se_releen_y_texto_alterado_no_pasa(self):
        f={'texto':self.text,'sha256_texto':hashlib.sha256(self.text.encode()).hexdigest(),
           'documento_id':8,'referencia':{'archivo_sha256':'abc','fuente_id':'prueba'}}
        r=SimpleNamespace(_filas=lambda ids:{7:f})
        d={'recuperacion_textual':True,'local_extractos':True,'llm_local_extractos':True,'groq_extractos':False,
           'archivo_sha256':'abc','palabras_obra':1000,'max_caracteres_por_consulta':1800,'titulo':'Prueba'}
        reloaded=[];reserved=[]
        p=SimpleNamespace(recargar=lambda:reloaded.append(True),documento=lambda *args:d,
                          disponible=lambda *args:True,reservar=lambda rows:reserved.extend(rows))
        validar_contexto_local([{'id':'D7','texto':self.text}],r,p,reservar=True)
        self.assertEqual(len(reloaded),1);self.assertEqual(len(reserved),1)
        d['llm_local_extractos']=False
        with self.assertRaises(PermisoDenegado):validar_contexto_local([{'id':'D7','texto':self.text}],r,p)
        d['llm_local_extractos']=True
        with self.assertRaises(PermisoDenegado):validar_contexto_local([{'id':'D7','texto':self.text+' Inventado.'}],r,p)
        f['sha256_texto']='otra'
        with self.assertRaises(PermisoDenegado):validar_contexto_local([{'id':'D7','texto':self.text}],r,p)

    def test_cuota_acumulada_y_obra_completa_bloqueadas(self):
        f={'texto':self.text,'sha256_texto':hashlib.sha256(self.text.encode()).hexdigest(),'documento_id':8,
           'referencia':{'archivo_sha256':'abc','fuente_id':'prueba'}}
        d={'recuperacion_textual':True,'local_extractos':True,'llm_local_extractos':True,'groq_extractos':False,
           'archivo_sha256':'abc','palabras_obra':1000,'max_caracteres_por_consulta':len(self.text)+1,'titulo':'Prueba'}
        p=SimpleNamespace(recargar=lambda:None,documento=lambda *args:d,disponible=lambda *args:True)
        with self.assertRaises(PermisoDenegado):validar_contexto_local([{'id':'D7','texto':self.text}]*2,SimpleNamespace(_filas=lambda ids:{7:f}),p)

    def test_unidades_son_literales_acotadas(self):
        text=self.text*20
        for a,b in unidades_literales(text):
            self.assertTrue(100<=b-a<=900);self.assertIn(text[a:b],text);self.assertIn(text[b-1],'.!?')

    def test_stream_ttft_y_salida_original(self):
        chunks=[{'message':{'content':'Hola'}},{'message':{'content':' mundo'},'done':True,'prompt_eval_count':9,'eval_count':3}]
        with httpx.Client(base_url='http://127.0.0.1:11434',transport=httpx.MockTransport(lambda req:
            httpx.Response(200,content='\n'.join(json.dumps(x) for x in chunks)))) as client:
            raw,metrics,done=inferir_stream(client,{'stream':True})
        self.assertEqual(raw,'Hola mundo');self.assertIsNotNone(metrics['ttft_segundos'])
        self.assertLessEqual(metrics['ttft_segundos'],metrics['segundos']);self.assertEqual(metrics['tokens_entrada'],9)

if __name__=='__main__':unittest.main()

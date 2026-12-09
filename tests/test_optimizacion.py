"""Regresiones de contrato; no memoriza respuestas ni llama a Groq."""
from unittest import TestCase
from unittest.mock import patch
from types import SimpleNamespace
from test_motor import plan
from memoria_economica.rag.motor.interpretacion import ajustar_plan
from memoria_economica.rag.motor.catalogo import Catalogo
from memoria_economica.rag.motor.cuotas import Presupuesto,duracion
from memoria_economica.llm.errores import ErrorLimiteGroq


class TestInterpretacion(TestCase):
    def previous(self):return {'parametros_anteriores':plan(desde='1955',hasta='1955').model_dump()}

    def test_porcentual_no_se_convierte_en_pp(self):
        p,_=ajustar_plan(plan(operacion='puntos_porcentuales'),'Calcula el cambio porcentual del PIB real entre 1980 y 2000')
        self.assertEqual(p.operacion,'porcentual')

    def test_pp_explicitos_se_conservan(self):
        p,_=ajustar_plan(plan(operacion='porcentual'),'Calcula la variación en puntos porcentuales del paro')
        self.assertEqual(p.operacion,'puntos_porcentuales')

    def test_historia_sin_indicador_no_es_ambigua(self):
        p,_=ajustar_plan(plan(intencion='historica',aclaracion='La pregunta es cualitativa y no solicita cifras'),'Explica los mecanismos de una crisis bancaria')
        self.assertIsNone(p.aclaracion);self.assertEqual(p.intencion,'historica')

    def test_aclaracion_real_no_se_elimina(self):
        p,_=ajustar_plan(plan(intencion='ambigua',aclaracion='¿Qué país y año?'),'¿Cuánto fue el PIB?')
        self.assertEqual(p.intencion,'ambigua');self.assertEqual(p.aclaracion,'¿Qué país y año?')

    def test_seguimiento_hasta_anio_hereda_inicio_y_no_inventa_cifras(self):
        p,_=ajustar_plan(plan(intencion='ambigua',desde=None,hasta=None,indicadores=[],aclaracion='Falta valor final'),
            'Para Canadá, calcula ahora el cambio porcentual hasta 1961.',self.previous())
        self.assertEqual((p.desde,p.hasta,p.operacion,p.intencion),('1955','1961','porcentual','cuantitativa'))

    def test_reformulacion_no_inserta_respuesta_del_modelo(self):
        p,_=ajustar_plan(plan(pregunta_resuelta='La inflación fue causada por factores desconocidos'),'¿Qué causó la inflación?')
        self.assertEqual(p.pregunta_resuelta,'¿Qué causó la inflación?')

    def test_otra_variable_no_hereda_indicador(self):
        p,_=ajustar_plan(plan(intencion='ambigua',indicadores=[],desde=None,hasta=None,aclaracion='Defina el salario'),
            'Muestra ahora el salario de Canadá.',self.previous())
        self.assertEqual(p.indicadores,[]);self.assertEqual(p.intencion,'ambigua')

    def test_historia_mundial_no_exige_pais(self):
        p,_=ajustar_plan(plan(intencion='ambigua',indicadores=[],acontecimientos=['reconstrucción'],aclaracion='Especifique un país'),'¿Cómo afectó la reconstrucción a las economías?')
        self.assertEqual(p.intencion,'historica');self.assertIsNone(p.aclaracion)

    def test_dato_no_se_sustituye_por_disponibilidad(self):
        p,_=ajustar_plan(plan(operacion='disponibilidad'),'¿Cuánto era el PIB real por habitante de Canadá en 1920?')
        self.assertEqual(p.operacion,'valor')


class TestProcedencia(TestCase):
    def catalog(self):
        c=Catalogo.__new__(Catalogo);c.fuentes={'ilo_directo':{'nombre':'Directo'},'wb_distribucion':{'nombre':'Distribuido'}}
        c.productores={'ilo_':[{'fuente_id':'wb_distribucion'}]};return c

    def test_productor_original_con_distribuidor(self):
        self.assertEqual(self.catalog().fuentes_resueltas(['OIT'],pregunta='Estimación modelizada OIT'),['ilo_directo','wb_distribucion'])

    def test_portal_exclusivo_no_se_sustituye(self):
        self.assertEqual(self.catalog().fuentes_resueltas(['OIT'],pregunta='Solo descargas del portal OIT'),['ilo_directo'])


class TestFundamentacion(TestCase):
    def test_deuda_no_se_traslada_a_otra_guerra(self):
        from memoria_economica.rag.motor.validacion import evento_sin_soporte
        self.assertTrue(evento_sin_soporte('Financió la Segunda Guerra Mundial.','Se amortizó la deuda de la Guerra Civil española.'))
        self.assertFalse(evento_sin_soporte('Financió la Segunda Guerra Mundial.','It financed the Second World War.'))

    def test_desconocido_no_admite_fecha_inventada(self):
        from memoria_economica.rag.almacenamiento.esquema_metadatos import Fecha
        from pydantic import ValidationError
        with self.assertRaises(ValidationError):Fecha(valor='1973',estado='desconocida',procedencia='sin evidencia')


class TestEtapasPersistentes(TestCase):
    def test_otro_proceso_reutiliza_solo_payload_identico(self):
        from pathlib import Path
        import tempfile
        from test_motor import TestReanudacionLLM
        from memoria_economica.evaluacion.checkpoints import instalar
        from memoria_economica.rag.motor.esquemas import Plan
        helper=TestReanudacionLLM();result=helper.resultado()
        class Cliente:
            llamadas=0
            def generar(self,*a,**kw):self.llamadas+=1;return result
        with tempfile.TemporaryDirectory() as tmp:
            c=Cliente()
            for i in range(2):
                m=helper.motor(c);active=instalar(m,Path(tmp));active['id']='sintetica'
                metrics={'llamadas':[],'reintentos':0}
                m._llamar('interpretacion',{'pregunta':'ficticia'},'Instrucciones',Plan,metrics)
            self.assertEqual(c.llamadas,1);self.assertTrue(metrics['llamadas'][0]['reutilizada'])
            m._llamar('interpretacion',{'pregunta':'otra'},'Instrucciones',Plan,{'llamadas':[],'reintentos':0})
            self.assertEqual(c.llamadas,2)


class TestCuotas(TestCase):
    def test_parser_reset_y_desconocido(self):
        self.assertEqual(duracion('2m3.5s'),123.5)
        self.assertEqual(duracion('150ms'),.15)
        self.assertEqual(duracion('desconocido'),60)

    def test_reset_real_no_retiene_remaining_sesenta_segundos(self):
        p=Presupuesto()
        with patch('memoria_economica.rag.motor.cuotas.monotonic',return_value=10):
            p.registrar(SimpleNamespace(tokens_total=7000,cuotas={'x-ratelimit-remaining-tokens':'0','x-ratelimit-reset-tokens':'2s'}))
            with self.assertRaises(ErrorLimiteGroq):p.comprobar('texto','instrucciones',None)
        with patch('memoria_economica.rag.motor.cuotas.monotonic',return_value=13):
            self.assertGreater(p.comprobar('texto','instrucciones',None),0)

    def test_cache_solo_se_descuenta_si_el_proveedor_lo_informa(self):
        p=Presupuesto();p.registrar(SimpleNamespace(tokens_total=7000,tokens_entrada_cache=5000,cuotas={}))
        self.assertEqual(p.ventana[-1][1],2000)
        p.registrar(SimpleNamespace(tokens_total=7000,cuotas={}))
        self.assertEqual(p.ventana[-1][1],7000)

    def test_limite_efectivo_inferior_se_respeta(self):
        p=Presupuesto();p.registrar(SimpleNamespace(tokens_total=10,cuotas={'x-ratelimit-limit-tokens':'1000','x-ratelimit-remaining-tokens':'999'}))
        with self.assertRaises(ErrorLimiteGroq):p.comprobar('x','y',None)

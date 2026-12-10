"""Geografía, facetas y separación efectiva de permisos locales/remotos."""
import unittest
from types import SimpleNamespace
from memoria_economica.rag.motor.geografia import resolver
from memoria_economica.rag.motor.contexto import Contexto
from memoria_economica.rag.recuperacion.avanzada import expandir

FILAS=[{'territorio_id':k,'nombre':v} for k,v in [('ESP','Spain'),('WLD','World'),('EUROSTAT:EA','Euro area'),('EUROSTAT:EA20','Euro area - 20 countries'),('EUROSTAT:EU27_2020','European Union'),('EAS','East Asia & Pacific'),('OWID:OWID_EUR','Europe'),('OWID:OWID_ASI','Asia')]]

class TestFase4(unittest.TestCase):
    def test_europa_no_es_ue_ni_zona_euro(self):
        ts,unknown=resolver('Compara España, Europa, Asia y la zona euro',FILAS)
        self.assertEqual(ts,['EUROSTAT:EA','ESP']);self.assertEqual(unknown,['asia','europa'])
    def test_ea20_no_duplica_ea(self):
        ts,u=resolver('España y zona euro de 20 países',FILAS)
        self.assertEqual(ts,['EUROSTAT:EA20','ESP']);self.assertEqual(u,[])
    def test_region_compuesta_no_se_confunde_con_continente(self):
        self.assertEqual(resolver('Asia oriental y Pacífico',FILAS),(['EAS'],[]))
    def test_fuente_no_es_territorio(self):
        self.assertEqual(resolver('PIB de España según el Banco Mundial',FILAS),(['ESP'],[]))
        self.assertEqual(resolver('PIB mundial según el Banco de España',FILAS),(['WLD'],[]))
    def test_decadas_no_se_trasladan_a_otro_periodo(self):
        from memoria_economica.rag.motor.contexto import decada_incompatible
        self.assertTrue(decada_incompatible('Inflación de los años setenta','La inflación del periodo 2009–2019 descendió.'))
        self.assertFalse(decada_incompatible('Inflación de los años setenta','The deterioration since 1972 reflects higher energy costs.'))
        self.assertFalse(decada_incompatible('Inflación de los años setenta','Energy costs increased.'))
    def test_no_presentar_actualidad_de_documento_antiguo_como_presente(self):
        from memoria_economica.rag.motor.local import deictico_sin_anclaje
        self.assertTrue(deictico_sin_anclaje('La crisis actual es profunda.','Compara 1929 y 2008.'))
        self.assertFalse(deictico_sin_anclaje('La crisis de 2008 fue profunda.','Compara 1929 y 2008.'))
    def test_objetivo_no_demuestra_efecto_logrado(self):
        from memoria_economica.rag.motor.local import objetivo_como_resultado
        self.assertTrue(objetivo_como_resultado(SimpleNamespace(texto='Corrigió la inflación.',cita_literal='The plan was adopted to correct inflation.')))
        self.assertFalse(objetivo_como_resultado(SimpleNamespace(texto='Buscaba corregir la inflación.',cita_literal='The plan was adopted to correct inflation.')))
    def test_comparacion_no_se_apoya_solo_en_un_episodio(self):
        from memoria_economica.rag.motor.local import comparacion_sin_periodos
        q='Compara las crisis de 1929 y 2008.'
        self.assertEqual(comparacion_sin_periodos(q,[(0,SimpleNamespace(cita_literal='In 1929 and 1930 Japan changed policy.'))]),['2008'])
        self.assertEqual(comparacion_sin_periodos(q,[(0,SimpleNamespace(cita_literal='In 1929 and 2008 the policies differed.'))]),[])
    def test_mixta_conserva_datos_y_declara_explicacion_no_validada(self):
        from memoria_economica.rag.motor.local import MotorLocal
        from memoria_economica.rag.motor.esquemas import Plan
        m=MotorLocal.__new__(MotorLocal)
        m.cliente=SimpleNamespace(modelo='qwen3.5:4b')
        m.conversaciones=SimpleNamespace(repetida=lambda *a:None,anterior=lambda *a:None,guardar=lambda *a:None)
        p=Plan(intencion='mixta',pregunta_resuelta='Consulta sintética',territorios=['ESP'],indicadores=['pib_real'],desde='2019',hasta='2023',acontecimientos=[],fuentes=[],operacion='serie',frecuencia='A',incluir_previsiones=False,documentos=[],tabla=True,grafico=False,aclaracion=None,idioma='es')
        m.interpretar_local=lambda *a:p
        m.cuantitativo=SimpleNamespace(ejecutar=lambda p:{'texto':['Valor de prueba: 100 EUR [O1].'],'faltantes':[],'observaciones':[{'evidencia_id':'O1','valor_decimal':'100'}],'calculos':[],'tablas':[],'graficos':[],'limitaciones':[]})
        m.contexto=SimpleNamespace(recuperar=lambda p:([],{'busquedas':0}),locales=[])
        r=m.preguntar('conversacion','solicitud','Consulta sintética')
        self.assertEqual(r.estado,'parcial');self.assertIn('100 EUR',r.respuesta)
        self.assertIn('Explicación documental: No dispongo de evidencia suficiente para responder',r.respuesta)
        self.assertEqual(r.evidencias_cuantitativas[0]['valor_decimal'],'100')
    def test_permiso_local_no_habilita_groq(self):
        c=Contexto.__new__(Contexto);d={'groq_extractos':False,'llm_local_extractos':True}
        c.destino='local';self.assertTrue(c.autorizado(d))
        c.destino='groq';self.assertFalse(c.autorizado(d))
    def test_revocacion_local_explicita(self):
        c=Contexto.__new__(Contexto);c.destino='local'
        self.assertFalse(c.autorizado({'groq_extractos':True,'llm_local_extractos':False}))
    def test_facetas_generales_no_contienen_respuestas(self):
        o={'conceptos':[{'id':'a','alias':['episodio alfa'],'terminos':['Alpha crisis']},{'id':'b','alias':['episodio beta'],'terminos':['Beta crisis']}]}
        qs,ids=expandir('Compara causas y políticas del episodio alfa y episodio beta',o)
        self.assertEqual(ids,['a','b']);self.assertEqual(len(qs),4)
        self.assertIn('Alpha crisis causes factors origins policy measures response comparison differences',qs)
    def test_interpretacion_no_confunde_operaciones(self):
        from memoria_economica.rag.motor.local import MotorLocal
        m=MotorLocal.__new__(MotorLocal)
        m.catalogo=SimpleNamespace(alias={'desempleo':{'desempleo'}},fuentes_solicitadas=lambda *a:[])
        m.q=SimpleNamespace(_db=SimpleNamespace(execute=lambda *a:FILAS))
        for texto,operacion in [('variación porcentual','porcentual'),('variación absoluta','absoluta'),('variación en puntos porcentuales','puntos_porcentuales'),('crecimiento acumulado','acumulado'),('CAGR','cagr')]:
            p=m.interpretar_local(f'Calcula {texto} del desempleo en España entre 2010 y 2015')
            self.assertEqual(p.operacion,operacion);self.assertIsNone(p.aclaracion)
        self.assertEqual(m.interpretar_local('Calcula la variación del desempleo de España entre 2010 y 2015').intencion,'ambigua')
    def test_composicion_variable_y_constante_no_se_confunden(self):
        from memoria_economica.rag.motor.geografia import descripcion_agregado
        texto=descripcion_agregado('EUROSTAT:EA','2000','2023')
        self.assertIn('2001: se incorpora Grecia',texto);self.assertIn('2023: se incorpora Croacia',texto)
        self.assertNotIn('Bulgaria',texto)
        fijo=descripcion_agregado('EUROSTAT:EA20','2000','2023')
        self.assertIn('composición constante',fijo);self.assertIn('Croacia',fijo);self.assertNotIn('Cambios en el intervalo',fijo)
    def test_equivalencia_eurostat_territorial_exige_codigo_y_moneda(self):
        from memoria_economica.rag.almacenamiento.calculos import unidades_eurostat_equivalentes
        a={'fuente_id':'eurostat_pib_pc','codigo_original':'nama_10_pc','dimensiones_json':'{"unit":"CLV20_EUR_HAB"}',
            'unidad':'Chain linked volumes (2020), euro per capita','magnitud':'moneda_por_persona','moneda_iso':'EUR','escala_decimal':0,
            'precios':'encadenados','anio_base':None,'ajuste_ppa':'desconocido','anio_ppa':None,'unidad_id':'territorio_a'}
        b=a|{'unidad_id':'territorio_b'};self.assertTrue(unidades_eurostat_equivalentes(a,b))
        for cambio in [{'moneda_iso':'USD'},{'dimensiones_json':'{"unit":"CLV15_EUR_HAB"}'},{'anio_base':2015},{'fuente_id':'otro'},{'escala_decimal':6},{'ajuste_ppa':'si'}]:
            self.assertFalse(unidades_eurostat_equivalentes(a,b|cambio))

if __name__=='__main__':unittest.main()

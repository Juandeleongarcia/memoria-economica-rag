"""Contratos del plan bilingüe: no red, modelos ni respuestas económicas."""
import unittest
from memoria_economica.rag.recuperacion.bilingue import PlanificadorBilingue,expresion_or,variantes

class TestFase8(unittest.TestCase):
    def test_decadas_no_sustituyen_fecha_editorial_ni_inventan_siglo(self):
        from memoria_economica.rag.recuperacion.bilingue import periodos_textuales
        self.assertEqual(periodos_textuales('European finance in the 1920s'),[(1920,1929)])
        self.assertIn((1920,1929),periodos_textuales('Finanzas en los años veinte'))
        self.assertEqual(periodos_textuales('Sin periodo mencionado'),[])

    def test_abreviatura_estadounidense_es_ancla_no_pais_nuevo(self):
        from memoria_economica.rag.motor.esquemas import Borrador
        from memoria_economica.rag.motor.validacion import validar
        source='The U.S. financial system faced tighter conditions.'
        draft=Borrador.model_validate({'afirmaciones':[{'texto':'El sistema financiero de Estados Unidos afrontó condiciones más restrictivas.','cita_literal':source,'evidencia_id':'D1','causal':False}],'aspectos_sin_evidencia':[]})
        valid,rejected=validar(draft,[{'evidencia_id':'D1','texto':source}])
        self.assertEqual(len(valid),1);self.assertEqual(rejected,[])

    def setUp(self):
        self.p=PlanificadorBilingue.__new__(PlanificadorBilingue)
        self.p.lexico={'barco':['ship','boat'],'puerto':['port'],'trabajo':['work','labor']}
        self.p.alias=[];self.p.config={'revision':'sintetica'}

    def test_expansion_general_singular_plural_y_ingles(self):
        plan=self.p.plan('Barcos y puertos de trabajo')
        allterms=' '.join(' '.join(g) for g in plan['grupos'])
        self.assertIn('ship',allterms);self.assertIn('port',allterms)
        self.assertEqual(self.p.plan('ships ports')['consultas'][0],'ships ports')

    def test_separacion_de_periodos_no_introduce_hechos(self):
        plan=self.p.plan('Compara el trabajo en 1980 y 2000')
        self.assertEqual(plan['anos_explicitos'],['1980','2000'])
        focused=plan['consultas'][-2:]
        self.assertIn('1980',focused[0]);self.assertNotIn('2000',focused[0])
        self.assertIn('2000',focused[1]);self.assertNotIn('1980',focused[1])

    def test_fts_es_literal_no_sql_ni_operadores_inyectados(self):
        expr=expresion_or([['a" OR NEAR(b)'],['barco','ship']])
        self.assertIn('"a"" OR NEAR(b)"',expr)
        self.assertIn(' OR ',expr);self.assertNotIn(' AND ',expr)

    def test_fronteras_y_no_ampliar_consulta_vacia(self):
        for q in ('','   ','x\x00y','x'*1601):
            with self.assertRaises(ValueError):self.p.plan(q)
        self.assertIn('puerto',variantes('puertos'))

class TestSeleccionPermisos(unittest.TestCase):
    def elegir(self, units, permiso, maximo=3200):
        from types import SimpleNamespace
        from unittest.mock import patch
        from memoria_economica.rag.recuperacion.seleccion_conceptual import elegir_por_conceptos
        class Policy:
            def documento(self,*args):return permiso
            def disponible(self,*args):return True
        with patch('memoria_economica.rag.recuperacion.jerarquica.elegibles',return_value={1:{}}):
            return elegir_por_conceptos(units,'consulta',{'grupos':[]},SimpleNamespace(),Policy(),maximo)

    def unidad(self, fid, texto):
        return {'fragmento_id':str(fid)+':0','original_id':fid,'documento_id':1,'texto':texto,
                'referencia':{'titulo':'Título','archivo_sha256':'abc','fuente_id':'f'}}

    def test_revocacion_y_saldo_incierto_impiden_contexto(self):
        allowed={'recuperacion_textual':True,'local_extractos':True,'groq_extractos':False,
                 'llm_local_extractos':True,'max_caracteres_por_consulta':100}
        unit=self.unidad(1,'Texto literal permitido')
        self.assertEqual(self.elegir([unit],allowed),[unit])
        for override in ({'llm_local_extractos':False},{'local_extractos':False},{'saldo_previo_no_certificado':True}):
            self.assertEqual(self.elegir([unit],allowed|override),[])

    def test_limites_y_un_fragmento_por_original_sin_transformarlo(self):
        allowed={'recuperacion_textual':True,'local_extractos':True,'groq_extractos':True,
                 'max_caracteres_por_consulta':100}
        first=self.unidad(1,'Texto literal de una fuente')
        duplicate=self.unidad(1,'Otra ventana del mismo original')
        other=self.unidad(2,'Contenido distinto de otro pasaje')
        self.assertEqual(self.elegir([first,duplicate,other],allowed,maximo=30),[first])
        self.assertEqual(self.elegir([first],allowed|{'max_caracteres_por_consulta':5}),[])

if __name__=='__main__':unittest.main()

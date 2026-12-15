"""Contratos del plan bilingüe: no red, modelos ni respuestas económicas."""
import unittest
from memoria_economica.rag.recuperacion.bilingue import PlanificadorBilingue,expresion_or,variantes

class TestFase8(unittest.TestCase):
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

if __name__=='__main__':unittest.main()

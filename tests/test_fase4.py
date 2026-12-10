"""Geografía, facetas y separación efectiva de permisos locales/remotos."""
import unittest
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

if __name__=='__main__':unittest.main()

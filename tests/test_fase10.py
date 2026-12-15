import unittest
from memoria_economica.rag.motor.hibrido import conservar_literal
from memoria_economica.rag.recuperacion.hibrida import facetas

class TestHibrido(unittest.TestCase):
    def test_cita_no_certifica_parafrasis_ni_negacion(self):
        ev=[{'evidencia_id':'D1','texto':'El programa no redujo el desempleo.'}]
        self.assertEqual(conservar_literal('El programa redujo el desempleo. [D1]',ev),'')
        self.assertEqual(conservar_literal('El programa no redujo el desempleo. [D1]',ev),'El programa no redujo el desempleo. [D1]')
        self.assertEqual(conservar_literal('El programa no redujo el desempleo. [D2]',ev),'')
    def test_aspectos_y_periodos_sin_hechos_inventados(self):
        f=facetas('Compara causas y políticas en 1980 y 2000')
        self.assertTrue(any(x[0]=='causas' for x in f));self.assertTrue(any(x[0]=='políticas' for x in f))
        self.assertTrue(all('1929' not in q for _,q in f))
        self.assertTrue(any(x[0]=='1980' for x in f));self.assertTrue(any(x[0]=='2000' for x in f))
if __name__=='__main__':unittest.main()

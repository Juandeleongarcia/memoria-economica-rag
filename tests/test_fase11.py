import unittest
from types import SimpleNamespace
from memoria_economica.rag.motor.esquemas import Borrador
from memoria_economica.rag.motor.validacion import validar
from memoria_economica.rag.motor.local import MotorLocal
class TestCorrecciones(unittest.TestCase):
 def test_conservar_oracion_sin_perdonar_cifra(self):
  ev=[{'evidencia_id':'D1','texto':'El programa comenzó en 2000.'}]
  b=Borrador.model_validate({'afirmaciones':[{'texto':'El programa comenzó en 2000. Su coste fue 999 euros.','evidencia_id':'D1','cita_literal':ev[0]['texto'],'causal':False}],'aspectos_sin_evidencia':[]})
  self.assertFalse(validar(b,ev)[0]);good,bad=validar(b,ev,por_oraciones=True)
  self.assertEqual(good[0][1].texto,'El programa comenzó en 2000.');self.assertTrue(bad)
 def test_no_conservar_dependencia_tras_rechazo(self):
  ev=[{'evidencia_id':'D1','texto':'El programa comenzó en 2000.'}]
  b=Borrador.model_validate({'afirmaciones':[{'texto':'El programa comenzó en 1990. Esto comenzó en 2000.','evidencia_id':'D1','cita_literal':ev[0]['texto'],'causal':False}],'aspectos_sin_evidencia':[]})
  self.assertFalse(validar(b,ev,por_oraciones=True)[0])
 def test_no_separar_condicion_o_negacion(self):
  ev=[{'evidencia_id':'D1','texto':'El programa comenzó en 2000.'}]
  b=Borrador.model_validate({'afirmaciones':[{'texto':'El programa comenzó en 2000. Sin embargo, no costó 999 euros.','evidencia_id':'D1','cita_literal':ev[0]['texto'],'causal':False}],'aspectos_sin_evidencia':[]})
  good,bad=validar(b,ev,por_oraciones=True)
  self.assertFalse(good);self.assertTrue(any(x['motivo']=='no_separar_condicion_o_negacion' for x in bad))
 def test_ano_explicito_no_se_amplia_en_mixta(self):
  m=MotorLocal.__new__(MotorLocal);m.catalogo=SimpleNamespace(alias={'pib real':{'pib_real'}},fuentes_solicitadas=lambda *a:[])
  m.q=SimpleNamespace(_db=SimpleNamespace(execute=lambda *a:[{'territorio_id':'ESP','nombre':'Spain'}]))
  p=m.interpretar_local('Compara el PIB real de España en 2020 y explica el impacto de la pandemia')
  self.assertEqual((p.desde,p.hasta),('2020','2020'))
if __name__=='__main__':unittest.main()

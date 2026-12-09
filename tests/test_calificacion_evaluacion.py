"""El evaluador nunca convierte suficiente, cifras sueltas o gráficos ausentes en calidad plena."""
import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('calificador',Path(__file__).resolve().parents[1]/'scripts/calificar_evaluacion.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class TestCalificacion(unittest.TestCase):
    def fixture(self):
        return ({'pregunta':'PIB de España','territorios':['ESP']},
            {'tipo':'numerica','observaciones':[{'observacion_id':'1'}],'calculo_esperado':None},
            {'respuesta':{'estado':'suficiente','evidencias_cuantitativas':[{'observacion_id':'1'}]}},
            {'errores_deterministas':[],'celdas_contrastadas':1,'celdas_correctas':1})

    def test_suficiente_no_acredita_por_si_solo(self):
        c,g,r,s=self.fixture();r['respuesta']['evidencias_cuantitativas']=[]
        self.assertFalse(module.criterio_numerico(c,g,r,s))

    def test_celdas_exactas_y_oraculo_si_se_pide_calculo(self):
        c,g,r,s=self.fixture();self.assertTrue(module.criterio_numerico(c,g,r,s))
        g['calculo_esperado']='3';s['calculo_contra_oraculo']=False
        self.assertFalse(module.criterio_numerico(c,g,r,s))

    def test_grafico_solicitado_pero_ausente_no_acredita(self):
        c,g,r,s=self.fixture();c['pregunta']='Ponlo en un gráfico'
        self.assertFalse(module.criterio_numerico(c,g,r,s))

    def test_un_oraculo_no_acredita_mixta_o_dos_paises(self):
        c,g,r,s=self.fixture();g['tipo']='mixta'
        self.assertFalse(module.criterio_numerico(c,g,r,s))
        g['tipo']='numerica';c['territorios']=['ESP','FRA']
        self.assertFalse(module.criterio_numerico(c,g,r,s))

    def test_observacion_adicional_fuera_del_oraculo_no_acredita(self):
        c,g,r,s=self.fixture();r['respuesta']['evidencias_cuantitativas'].append({'observacion_id':'2'})
        self.assertFalse(module.criterio_numerico(c,g,r,s))

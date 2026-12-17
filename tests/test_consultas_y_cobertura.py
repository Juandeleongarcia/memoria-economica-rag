"""Regresiones funcionales sin modelos: geografía, cobertura real y síntesis."""
import unittest
from types import SimpleNamespace
from memoria_economica.rag.motor.geografia import resolver
from memoria_economica.rag.motor.local import comparacion_sin_periodos
from memoria_economica.rag.motor.facetas import aspectos,entidades_comparadas
from memoria_economica.llm.ollama import SintesisContextual
from memoria_economica.rag.recuperacion.federada import contexto


class TestFase24(unittest.TestCase):
    def test_paises_espanoles_generales_y_codigos_disponibles(self):
        rows=[{'territorio_id':iso,'nombre':name} for iso,name in [('KAZ','Kazakhstan'),('KOR','Korea, Rep.'),('NLD','Netherlands'),('CZE','Czechia'),('CIV',"Cote d'Ivoire")]]
        for name,iso in [('Kazajistán','KAZ'),('Corea del Sur','KOR'),('Países Bajos','NLD'),('Chequia','CZE'),('Costa de Marfil','CIV')]:
            self.assertEqual(resolver('Datos de '+name,rows)[0],[iso])
        self.assertEqual(resolver('Datos de Kazajistán',[])[0],[])

    def test_mencion_de_otro_periodo_no_acredita_comparacion(self):
        q='Compara las crisis de 1920 y 1990'
        ev=[{'evidencia_id':'D1','aspectos_recuperacion':['periodo:1920'],'partes_solicitadas':['periodo:1920','periodo:1990']},
            {'evidencia_id':'D2','aspectos_recuperacion':['periodo:1990'],'partes_solicitadas':['periodo:1920','periodo:1990']}]
        a=SimpleNamespace(evidencia_id='D2',cita_literal='La crisis de 1990 fue distinta de 1920')
        self.assertEqual(comparacion_sin_periodos(q,[(0,a)],ev),['1920'])
        b=SimpleNamespace(evidencia_id='D1',cita_literal='La contracción de 1920')
        self.assertEqual(comparacion_sin_periodos(q,[(0,a),(1,b)],ev),[])

    def test_facetas_separan_periodos_y_entidades(self):
        periodos=[a for a in aspectos('Compara las crisis de 1920 y 1990') if a['id'].startswith('periodo:')]
        self.assertEqual(len(periodos),2);self.assertNotEqual(periodos[0]['consulta'],periodos[1]['consulta'])
        self.assertEqual(len(entidades_comparadas('¿Qué diferencias existen entre la institución A y la institución B?')),2)

    def test_sintesis_seis_ideas_sin_cortar_parrafos(self):
        r=SintesisContextual(afirmaciones=[{'texto':'Explicación respaldada '+str(i),'pasaje_id':'P1'} for i in range(6)],faltantes=[])
        self.assertEqual(len(r.afirmaciones),6)

    def test_comparacion_reparte_contexto_entre_ambas_partes(self):
        parts=[{'id':'periodo:'+y,'alias':[y]} for y in ['1920','1990']];rows=[]
        for i,(year,topic) in enumerate([('1990','inversión y crédito'),('1990','comercio exterior'),('1920','producción industrial'),('1920','política fiscal')],1):
            text=f'En {year} el documento describe {topic} y explica sus efectos sobre el empleo y la actividad de las empresas de aquel período histórico.'
            rows.append({'fragmento_id':i,'documento_id':i,'texto':text,'referencia':{'titulo':'Estudio '+year,'archivo_sha256':str(i),'fuente_id':str(i)},'_aspectos':['periodo:'+year],'_rangos_aspectos':{'periodo:'+year:i}})
        policy=SimpleNamespace(documento=lambda *a:{'groq_extractos':False,'llm_local_extractos':True,'recuperacion_textual':True,'max_caracteres_por_consulta':1800},disponible=lambda *a:True)
        ev=contexto('Compara 1920 y 1990',rows,SimpleNamespace(policy=policy),SimpleNamespace(encode=lambda *a,**k:[1]),prioridades=parts)
        self.assertEqual(len(ev),4)
        self.assertEqual(sum('periodo:1920' in e['aspectos_recuperacion'] for e in ev),2)
        self.assertEqual(sum('periodo:1990' in e['aspectos_recuperacion'] for e in ev),2)


if __name__=='__main__':unittest.main()

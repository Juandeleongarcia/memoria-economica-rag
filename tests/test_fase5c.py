"""Regresiones de diversidad, citas compactadas e interpretación; cero generación."""
import unittest
import json
import httpx
from types import SimpleNamespace
from pydantic import ValidationError
from memoria_economica.rag.recuperacion.cobertura import elegir,ventana,episodios,enriquecer
from memoria_economica.rag.recuperacion.avanzada import expandir
from memoria_economica.rag.recuperacion.lexico import normalizar
from memoria_economica.rag.motor.pasajes import seleccionar
from memoria_economica.rag.motor.local import MotorLocal,comparacion_sin_periodos,recomendacion_como_hecho
from memoria_economica.rag.motor.periodos import ventana_abierta
from memoria_economica.rag.motor.validacion import numeros,validar,entidad_fecha_incompatible
from memoria_economica.rag.motor.esquemas import Borrador
from memoria_economica.llm.ollama import SintesisLocal,ClienteOllama


class TestFase5C(unittest.TestCase):
    def test_tercer_pasaje_relevante_misma_obra_no_se_descarta(self):
        rows=[{'documento_id':1,'texto':t,'score_reranker':5-i} for i,t in enumerate([
            'Una introducción general al continente.', 'Las inversiones se concentran en ciertos sectores.',
            'Regional integration and industrial development require larger markets.'])]
        result=elegir('Integración regional y desarrollo industrial',rows,3)
        self.assertIn(rows[2],result)
        self.assertEqual(len(result),3)

    def test_diversidad_no_sustituye_pertinencia(self):
        rows=[{'documento_id':i,'texto':t,'score_reranker':s} for i,t,s in [
            (1,'The oil shock of 1973 raised import costs.',7),
            (1,'Import prices in 1973 increased.',6),
            (2,'In 1979 inflation and wages adjusted differently.',6)]]
        result=elegir('Diferencias entre las crisis de 1973 y 1979',rows,2)
        self.assertTrue(any('1973' in r['texto'] for r in result))
        self.assertTrue(any('1979' in r['texto'] for r in result))

    def test_no_repite_el_mismo_texto(self):
        rows=[{'documento_id':i,'texto':'El comercio exterior cambió durante el periodo.','score_reranker':1} for i in [1,2]]
        self.assertEqual(len(elegir('comercio',rows,3)),1)

    def test_ventana_y_antecedente_son_literales(self):
        raw='El comercio exterior se liberalizó. Esta reforma permitió ampliar el intercambio y la inversión. Otra política fue posterior.'
        text,a,b=ventana(raw,'reforma comercio inversión',200)
        self.assertEqual(text,raw[a:b]);self.assertIn('El comercio',text)

    def test_compactacion_cubre_ambos_episodios(self):
        ev=[{'id':'D1','titulo':'Informe','texto':'En 1973 el petróleo se encareció y afectó a las importaciones. Se modificaron las políticas económicas.'},
            {'id':'D2','titulo':'Informe','texto':'En 1979 el aumento del petróleo tuvo otra transmisión salarial. La respuesta monetaria fue distinta.'}]
        ps,meta=seleccionar('Compara 1973 y 1979',ev,300)
        self.assertEqual({p['evidencia_id'] for p in ps.values()},{'D1','D2'})
        for p in ps.values():self.assertIn(p['texto'],next(e['texto'] for e in ev if e['id']==p['evidencia_id']))
        self.assertLessEqual(meta['caracteres'],300)

    def test_titulo_no_se_convierte_en_cita(self):
        ps,_=seleccionar('crisis de 2008',[{'id':'D1','titulo':'Crisis de 2008','texto':'El informe describe problemas bancarios y de crédito durante el periodo.'}],200)
        self.assertTrue(all('2008' not in p['texto'] for p in ps.values()))

    def test_consultas_redundantes_se_ejecutan_una_vez(self):
        qs,_=expandir('¿Cómo cambió la banca?',{'conceptos':[]})
        self.assertEqual(len({normalizar(q) for q in qs}),len(qs));self.assertEqual(len(qs),1)

    def test_comparacion_separa_acontecimientos(self):
        qs,_=expandir('¿Qué diferencias hubo entre las crisis del petróleo de 1973 y 1979?',{'conceptos':[]})
        self.assertTrue(any('1973' in q and '1979' not in q for q in qs))
        self.assertTrue(any('1979' in q and '1973' not in q for q in qs))
        self.assertLessEqual(len(qs),4)

    def test_nombres_documentados_cubren_periodos_sin_inventar_fecha(self):
        q='Compara las crisis de 1929 y 2008.'
        claims=[(0,SimpleNamespace(cita_literal='The Great Depression and the 2008 financial crisis required monetary measures.'))]
        self.assertEqual(comparacion_sin_periodos(q,claims),[])
        self.assertEqual(comparacion_sin_periodos(q,[(0,SimpleNamespace(cita_literal='The Great Depression changed monetary policy.'))]),['2008'])

    def test_no_asigna_a_1971_la_devaluacion_de_1967(self):
        quote='La libra esterlina se devaluó en 1967 y arrastró a la peseta. En 1971 se declaró la inconvertibilidad del dólar en oro.'
        self.assertTrue(entidad_fecha_incompatible('En 1971 se devaluó la libra.',quote))
        self.assertFalse(entidad_fecha_incompatible('En 1971 se declaró la inconvertibilidad del dólar.',quote))
        self.assertFalse(entidad_fecha_incompatible('La libra cambió en 1967 y el dólar en 1971.',quote))

    def test_compactacion_no_funde_cronologias_ni_recomendacion_posterior(self):
        raw='En 1967 se devaluaron la libra y la peseta. En 1971 terminó la convertibilidad del dólar en oro.'
        ps,_=seleccionar('Bretton Woods',[{'id':'D1','titulo':'Informe','texto':raw}],500)
        self.assertFalse(any('1967' in p['texto'] and '1971' in p['texto'] for p in ps.values()))
        ps,_=seleccionar('Políticas de la Gran Depresión',[{'id':'D1','titulo':'Informe','texto':'The policy lesson is that free capital flows should be maintained during the present crisis.'}],500)
        self.assertFalse(ps)

    def test_normaliza_solo_anio_abreviado(self):
        self.assertIn('1974',numeros('The period 1973-74.'))
        self.assertNotIn('1978',numeros('The period 1973-74.'))
        self.assertNotIn('2040',numeros('A cost of 20-40 units.'))
        self.assertIn('2009',numeros('The period 2007-2009.'))
        self.assertNotIn('2008',numeros('The period 2007-2009.'))

    def test_formato_estable_y_limite_de_afirmaciones(self):
        result=SintesisLocal.model_validate({'afirmaciones':[{'texto':'Una afirmación.','pasaje_id':'P1'}],'faltantes':[]})
        self.assertEqual(result.afirmaciones[0].pasaje_id,'P1')
        with self.assertRaises(ValidationError):SintesisLocal.model_validate({'afirmaciones':[{'texto':'x','pasaje_id':'P1'}]*3,'faltantes':[]})

    def test_cita_y_numero_falso_siguen_bloqueados(self):
        b=Borrador(afirmaciones=[{'texto':'La tasa fue 7 en 2008.','evidencia_id':'D1','cita_literal':'La tasa fue 5 en 2008.','causal':False}],aspectos_sin_evidencia=[])
        approved,rejected=validar(b,[{'evidencia_id':'D1','texto':'La tasa fue 5 en 2008.'}])
        self.assertFalse(approved);self.assertEqual(rejected[0]['motivo'],'cifra_no_respaldada_por_cita')

    def test_recomendacion_no_es_un_hecho_demostrado(self):
        self.assertTrue(recomendacion_como_hecho(SimpleNamespace(texto='La inversión genera integración regional.',cita_literal='Investment should spur regional integration.')))
        self.assertFalse(recomendacion_como_hecho(SimpleNamespace(texto='El informe recomienda orientar la inversión para favorecer la integración.',cita_literal='Investment should spur regional integration.')))
        self.assertTrue(recomendacion_como_hecho(SimpleNamespace(texto='Se recurrió a nuevas formas de contratación.',cita_literal='Podría ser conveniente recurrir a nuevas formas de contratación.')))

    def test_decodificador_no_puede_inventar_pasajes_y_conserva_afirmacion_valida(self):
        def responder(request):
            body=json.loads(request.content)
            allowed=body['format']['$defs']['Seleccion']['properties']['pasaje_id']['enum']
            self.assertEqual(allowed,['P1'])
            # Un servidor simulado que incumple el enum no debe publicar P999.
            return httpx.Response(200,json={'message':{'content':json.dumps({'afirmaciones':[
                {'texto':'El comercio aumentó.','pasaje_id':'P1'}, {'texto':'Afirmación sin referencia real.','pasaje_id':'P999'}],'faltantes':[]})},
                'done_reason':'stop','prompt_eval_count':10,'eval_count':20})
        # Este contrato estable no debe depender de la variante activa del experimento.
        c=ClienteOllama({'presupuesto_caracteres':3600,'presupuesto_multiaspecto_caracteres':3600,
                        'preservar_fragmentos':True,'sintesis_ampliada':False,'sintesis_adaptativa':False})
        c.http.close();c.http=httpx.Client(base_url='http://127.0.0.1:11434',transport=httpx.MockTransport(responder),trust_env=False)
        self.addCleanup(c.cerrar)
        result=c.generar_local('Explica el comercio',[{'id':'D1','titulo':'Informe sintético','texto':'El comercio aumentó durante el periodo descrito en este informe.'}],Borrador)
        self.assertEqual(len(result.afirmaciones),1);self.assertEqual(result.afirmaciones[0].evidencia_id,'D1')
        self.assertTrue(result.aspectos_sin_evidencia);self.assertEqual(c.ultima_metrica['referencias_invalidas_descartadas'],1)

    def test_periodo_abierto_es_explicito_no_duracion_pandemia(self):
        years,note=ventana_abierta('PIB durante la pandemia y recuperación posterior')
        self.assertEqual(years,['2019','2023']);self.assertIn('no fija la duración',note)

    def test_fuente_unica_explicita_para_ventana_inferida_sin_cambiar_calculos(self):
        m=MotorLocal.__new__(MotorLocal)
        m.catalogo=SimpleNamespace(alias={'pib real':{'pib_real'}},fuentes_solicitadas=lambda *a:[])
        m.q=SimpleNamespace(_db=SimpleNamespace(execute=lambda *a:[{'territorio_id':'DEU','nombre':'Germany'}]))
        m.cuantitativo=SimpleNamespace(seleccionar=lambda *a:({'frecuencia':'A','dimensiones_json':'{"unit":"CLV20_MEUR"}'},'definición sintética'))
        p=m.interpretar_local('¿Cómo evolucionó el PIB real de Alemania durante la pandemia y recuperación posterior?')
        self.assertEqual(p.fuentes,['Eurostat']);self.assertEqual((p.desde,p.hasta),('2019','2023'))
        self.assertIn('única serie anual',m._intervalo_interpretado)

    def test_ambiguedad_regional_no_oculta_datos_del_mundo(self):
        m=MotorLocal.__new__(MotorLocal)
        m.catalogo=SimpleNamespace(alias={'crecimiento del pib real':{'pib_crecimiento'}},fuentes_solicitadas=lambda *a:[])
        rows=[{'territorio_id':'WLD','nombre':'World'},{'territorio_id':'EAS','nombre':'East Asia & Pacific'}]
        m.q=SimpleNamespace(_db=SimpleNamespace(execute=lambda *a:rows))
        p=m.interpretar_local('Compara el crecimiento del PIB real del mundo, Europa y Asia entre 2019 y 2023')
        self.assertEqual(p.territorios,['WLD']);self.assertIsNone(p.aclaracion)
        self.assertEqual(p.operacion,'serie');self.assertIn('Respuesta parcial',m._nota_ambito)


if __name__=='__main__':unittest.main()

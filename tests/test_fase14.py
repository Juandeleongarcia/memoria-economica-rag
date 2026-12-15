"""Regresiones de segmentación y conservación; no certifican calidad del LLM."""
import unittest
import hashlib
from types import SimpleNamespace
from memoria_economica.rag.recuperacion.cobertura import oraciones
from memoria_economica.rag.motor.pasajes import conservar
from memoria_economica.rag.motor.local import MotorLocal,causalidad_categorica_sin_cita


class TestContextoFiel(unittest.TestCase):
    def test_siglas_abreviaturas_y_decimales(self):
        text='Dr. J. M. Keynes worked with the U.S. Treasury. Output fell 3.14 percent. See Fig. 2 and pp. 10–12. Another sentence.'
        parts=[text[a:b] for a,b in oraciones(text)]
        self.assertIn('Dr. J. M. Keynes worked with the U.S. Treasury.',parts)
        self.assertIn('Output fell 3.14 percent.',parts)
        self.assertIn('See Fig. 2 and pp. 10–12.',parts)
        self.assertEqual(''.join(parts).replace(' ',''),text.replace(' ',''))

    def test_referencia_permanece_con_oracion(self):
        text='La producción creció.[12] después cambió el comercio. Otra oración.'
        parts=[text[a:b] for a,b in oraciones(text)]
        self.assertEqual(parts[0],'La producción creció.[12]')
        self.assertEqual(parts[1],'después cambió el comercio.')

    def test_siglas_compuestas_y_notas_parenteticas(self):
        text='EE.UU. modificó su política. (12) La entidad S.A. continuó operando.¹ La tasa fue 1.25 por ciento.'
        parts=[text[a:b] for a,b in oraciones(text)]
        self.assertEqual(parts,['EE.UU. modificó su política. (12)','La entidad S.A. continuó operando.¹','La tasa fue 1.25 por ciento.'])

    def test_no_descartar_roles_por_anios_distintos(self):
        text='Negotiations started in 1942. In 1944 the IMF was created. It provided financial assistance for temporary deficits.'
        ev=[{'id':'D1','titulo':'Documento fixture','texto':text}]
        passages,diag=conservar('What did the institution do?',ev,3600)
        self.assertEqual(passages['P1']['texto'],text)
        self.assertEqual(diag['evidencias_omitidas'],[])

    def test_presupuesto_no_corta_siglas(self):
        text='The U.S. Treasury provided financial assistance. The programme continued for several years.'
        passages,_=conservar('financial assistance',[{'id':'D1','titulo':'Fixture','texto':text}],60)
        self.assertEqual(passages['P1']['texto'],'The U.S. Treasury provided financial assistance.')

    def motor(self):
        m=MotorLocal.__new__(MotorLocal)
        m.catalogo=SimpleNamespace(alias={'pib real':{'pib_real'}},fuentes_solicitadas=lambda *a:[])
        m.q=SimpleNamespace(_db=SimpleNamespace(execute=lambda *a:[{'territorio_id':'FRA','nombre':'France'}]))
        return m

    def test_cambios_documentales_no_piden_operacion_numerica(self):
        p=self.motor().interpretar_local('Compara el PIB real de Francia en 2000 y 2005 y explica los cambios institucionales de la crisis')
        self.assertIsNone(p.aclaracion)
        self.assertEqual(p.operacion,'comparar')
        self.assertEqual(p.intencion,'mixta')

    def test_cambio_numerico_sigue_pidiendo_tipo(self):
        p=self.motor().interpretar_local('Calcula el cambio del PIB real de Francia en 2000 y 2005 y explica la crisis')
        self.assertIsNotNone(p.aclaracion)

    def test_wrought_no_es_ausencia_de_causalidad(self):
        a=SimpleNamespace(texto='Los daños causados por la inundación fueron extensos.',cita_literal='The flood wrought extensive damage.')
        self.assertFalse(causalidad_categorica_sin_cita(a))

    def test_recuperacion_federada_respeta_revocacion_sin_llm(self):
        import numpy as np
        from memoria_economica.rag.recuperacion.federada import recuperar
        rows={};decisions={};reserved=[]
        for i in (1,2):
            text=('Economic institutions changed the allocation of resources and the incentives for investment. '*2).strip()+str(i)
            # Final de oración completo; el sufijo distingue dos documentos fixture.
            text=text[:-1]+(' First case.' if i==1 else ' Second case.')
            rows[i]={'fragmento_id':i,'documento_id':i,'texto':text,'sha256_texto':hashlib.sha256(text.encode()).hexdigest(),
                     'referencia':{'archivo_sha256':str(i),'documento_id':i,'fuente_id':str(i),'titulo':'Fixture '+str(i)}}
            decisions[str(i)]={'archivo_sha256':str(i),'documento_id':i,'fuente_id':str(i),'titulo':'Fixture '+str(i),
                'groq_extractos':False,'llm_local_extractos':True,'recuperacion_textual':True,'local_extractos':True,
                'max_caracteres_por_consulta':1800,'palabras_obra':10000}
        policy=SimpleNamespace(documentos=decisions,recargar=lambda:None,documento=lambda sha,*a:decisions.get(sha),
                               disponible=lambda *a:True,reservar=lambda ev:reserved.extend(ev))
        index=lambda i:SimpleNamespace(ntotal=1,search=lambda *a:(np.array([[.9]]),np.array([[i]])))
        db=lambda i:SimpleNamespace(execute=lambda *a:[(i,)])
        r=SimpleNamespace(_vectorial=lambda:None,_mapa_fragmentos={1:1},documentos={1:{}},indice=index(1),
            modelo=SimpleNamespace(consulta=lambda q:np.zeros((1,384)),tokenizador=SimpleNamespace(encode=lambda text,**k:text.split())),
            db=db(1),_filas=lambda ids:{i:rows[i] for i in ids})
        c=SimpleNamespace(policy=policy,index=index(2),rows={2:rows[2]},db=db(2),plan=SimpleNamespace(plan=lambda q:{'grupos':[['economic']]}))
        ev,_=recuperar('economic institutions',r,c)
        self.assertEqual({e['fragmento_id'] for e in ev},{1,2})
        self.assertEqual(len(reserved),2)
        decisions['2']['llm_local_extractos']=False;reserved.clear()
        ev,_=recuperar('economic institutions',r,c)
        self.assertEqual([e['fragmento_id'] for e in ev],[1])
        self.assertEqual(len(reserved),1)


if __name__=='__main__':unittest.main()

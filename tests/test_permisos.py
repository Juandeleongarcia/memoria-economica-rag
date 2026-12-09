"""Regresiones de salida documental: originales sintéticos, cero red/credenciales."""
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from memoria_economica.rag.motor.permisos import PoliticaPermisos,PermisoDenegado,narrativo_propio
from memoria_economica.rag.motor.contexto import Contexto
from memoria_economica.rag.motor.motor import MotorRAG,territorio_del_plan
from memoria_economica.rag.motor.esquemas import Borrador,Respuesta,Plan,Revision
from memoria_economica.rag.motor.conversaciones import Conversaciones
from memoria_economica.rag.motor.cuotas import Presupuesto
from memoria_economica.llm.cliente import ResultadoGroq
from memoria_economica.llm.errores import ErrorSolicitudGroq
from memoria_economica.rag.recuperacion.buscador import Filtros,admite,Recuperador,fuentes_sin_recuperacion
from memoria_economica.rag.motor.validacion import invierte_paridad
from memoria_economica.backend.app import crear_app
from memoria_economica.rag.motor.servicio import ServicioRAG
from fastapi.testclient import TestClient

RAIZ=Path(__file__).resolve().parents[1]
tempfile.tempdir=str(RAIZ/'.cache')
TEXTO='La crisis sintética redujo la actividad de las empresas. El documento atribuye este descenso a una contracción del crédito interno.'
SHA='a'*64


def decision(**cambios):
    return dict(archivo_sha256=SHA,documento_id=1,fuente_id='ficticia',titulo='Obra sintética',
        institucion='Titular sintético',url_original='https://example.org/obra',licencia='Permiso sintético',condicion='Atribución sintética',justificacion='Revisión sintética',
        groq_extractos=True,local_extractos=True,recuperacion_textual=True,max_caracteres_por_consulta=1800,
        palabras_obra=1000,max_palabras_acumuladas=None,fraccion_maxima=None,perfil_verificado='ficticio')|cambios


class TestPermisos(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.ruta=Path(self.tmp.name)/'permisos.json';self.libro=Path(self.tmp.name)/'cuotas.sqlite3'
        self.guardar(decision());self.p=PoliticaPermisos(self.ruta,self.libro)
        self.f={'documento_id':1,'fragmento_id':1,'texto':TEXTO,'sha256_texto':hashlib.sha256(TEXTO.encode()).hexdigest(),
            'referencia':{'archivo_sha256':SHA,'documento_id':1,'fuente_id':'ficticia','titulo':'Obra sintética','autor':'Autor sintético'}}
        self.rec=SimpleNamespace(_filas=lambda ids:{1:self.f} if 1 in ids else {})
        self.e={'id':'D1','texto':TEXTO}

    def guardar(self,d,version=2):
        self.ruta.write_text(json.dumps({'version':version,'documentos':{SHA:d}}),encoding='utf-8')

    def motor(self,cliente):
        m=MotorRAG.__new__(MotorRAG);m.cliente=cliente;m.recuperador=self.rec
        m.contexto=SimpleNamespace(politica=self.p);m.presupuesto=Presupuesto();m._pendientes={};m._solicitud=('c','s','h')
        return m

    def cliente(self,accion=None):
        class Cliente:
            llamadas=0
            def generar(s,*a,**kw):
                s.llamadas+=1
                if accion:accion(s)
                return ResultadoGroq('',Borrador(afirmaciones=[],aspectos_sin_evidencia=[]),'openai/gpt-oss-120b',.1,10,10,20,{})
        return Cliente()

    def llamar(self,m,etapa='generacion'):
        return m._llamar(etapa,{'pregunta':'Consulta sintética','evidencias':[self.e]},'Instrucciones',Borrador,{'llamadas':[],'reintentos':0})

    def test_literal_canonico_no_confia_en_metadatos_payload(self):
        e=self.e|{'titulo':'Título falsificado','fuente':'otra','permiso':True}
        c=self.p.validar_salida([e],self.rec)[0]
        self.assertEqual(c['titulo'],'Obra sintética');self.assertEqual(c['fuente'],'ficticia')
        self.assertIn('Atribución sintética',c['condiciones']);self.assertEqual(c['texto'],TEXTO)

    def test_sha_no_revisado_no_se_autoriza_por_flag(self):
        self.f['referencia']['archivo_sha256']='b'*64
        with self.assertRaises(PermisoDenegado):self.p.validar_salida([self.e|{'permiso':True}],self.rec)

    def test_identidad_documento_no_se_suplanta(self):
        self.f['documento_id']=2
        with self.assertRaises(PermisoDenegado):self.p.validar_salida([self.e],self.rec)

    def test_fuente_no_se_suplanta(self):
        self.f['referencia']['fuente_id']='otra'
        with self.assertRaises(PermisoDenegado):self.p.validar_salida([self.e],self.rec)

    def test_texto_transformado_no_se_envia(self):
        with self.assertRaises(PermisoDenegado):self.p.validar_salida([self.e|{'texto':TEXTO.replace('redujo','incrementó')}],self.rec)

    def test_corrupcion_original_bloquea(self):
        self.f['sha256_texto']='b'*64
        with self.assertRaises(PermisoDenegado):self.p.validar_salida([self.e],self.rec)

    def test_entero_booleano_o_version_heredada_no_autorizan(self):
        self.guardar(decision(groq_extractos=1))
        with self.assertRaises(PermisoDenegado):self.p.recargar()
        self.guardar(decision(),version=1)
        with self.assertRaises(PermisoDenegado):self.p.recargar()

    def test_documento_bloqueado_no_alcanza_sdk(self):
        self.guardar(decision(groq_extractos=False));c=self.cliente()
        with self.assertRaises(PermisoDenegado):self.llamar(self.motor(c))
        self.assertEqual(c.llamadas,0)

    def test_revocacion_entre_generacion_y_revision(self):
        c=self.cliente();m=self.motor(c);self.llamar(m)
        self.guardar(decision(groq_extractos=False))
        with self.assertRaises(PermisoDenegado):self.llamar(m,'validacion')
        self.assertEqual(c.llamadas,1)

    def test_revocacion_tambien_invalida_cache_etapa(self):
        c=self.cliente();m=self.motor(c);self.llamar(m)
        self.guardar(decision(groq_extractos=False))
        with self.assertRaises(PermisoDenegado):self.llamar(m)
        self.assertEqual(c.llamadas,1)

    def test_checkpoint_remoto_revocado_entre_procesos(self):
        from memoria_economica.evaluacion.checkpoints import instalar
        c=self.cliente();first=self.motor(c);a=instalar(first,Path(self.tmp.name)/'etapas');a['id']='sintetica'
        self.llamar(first)
        self.guardar(decision(groq_extractos=False))
        second=self.motor(c);a=instalar(second,Path(self.tmp.name)/'etapas');a['id']='sintetica'
        with self.assertRaises(PermisoDenegado):self.llamar(second)
        self.assertEqual(c.llamadas,1)

    def test_reparacion_no_reenvia_contexto_revocado(self):
        def accion(c):
            self.guardar(decision(groq_extractos=False))
            e=ErrorSolicitudGroq('Error sintético');e.codigo='json_validate_failed';raise e
        c=self.cliente(accion)
        with self.assertRaises(PermisoDenegado):self.llamar(self.motor(c))
        self.assertEqual(c.llamadas,1)

    def test_limite_acumulado_persistente_y_repeticion_idempotente(self):
        d=decision(max_palabras_acumuladas=5)
        self.p.reservar([(d,'uno dos tres')]);self.p.reservar([(d,'uno dos tres')])
        nueva=PoliticaPermisos(self.ruta,self.libro)
        with self.assertRaises(PermisoDenegado):nueva.reservar([(d,'cuatro cinco seis')])
        nueva.reservar([(d,'cuatro cinco')])

    def test_reserva_multidocumento_es_atomica(self):
        d=decision(max_palabras_acumuladas=3)
        with self.assertRaises(PermisoDenegado):self.p.reservar([(d,'uno dos'),(d,'tres cuatro')])
        self.p.reservar([(d,'cinco seis siete')])

    def test_porcentaje_y_limite_absoluto_se_aplican_juntos(self):
        d=decision(max_palabras_acumuladas=400,palabras_obra=20,fraccion_maxima=.1)
        with self.assertRaises(PermisoDenegado):self.p.reservar([(d,'uno dos tres')])

    def test_no_tablas_copyright_ni_citas_de_terceros(self):
        for t in (TEXTO+' “Tercero”',TEXTO+' Copyright',TEXTO+'\nSource: otra obra',TEXTO+'\t1\t2'):
            self.assertFalse(narrativo_propio(t))

    def test_limite_por_consulta_es_conjunto(self):
        self.guardar(decision(max_caracteres_por_consulta=len(TEXTO)+1))
        with self.assertRaises(PermisoDenegado):self.p.validar_salida([self.e,self.e],self.rec)

    def test_local_permitido_nunca_forma_contexto_remoto(self):
        self.guardar(decision(groq_extractos=False));self.p.recargar()
        candidato=self.f|{'referencia':self.f['referencia']}
        rec=SimpleNamespace(buscar=lambda *a,**kw:{'resultados':[candidato],'tiempos_ms':{}})
        with patch('memoria_economica.rag.motor.contexto.PoliticaPermisos',return_value=self.p):c=Contexto(rec,config={"activo":False})
        plan=SimpleNamespace(pregunta_resuelta='crisis crédito',territorios=[],documentos=[])
        remotas,_=c.recuperar(plan)
        self.assertFalse(remotas);self.assertEqual(c.locales[0]['texto'],TEXTO)
        self.assertFalse(c.locales[0]['enviado_a_groq'])

    def test_sin_permiso_local_solo_bibliografia(self):
        self.guardar(decision(groq_extractos=False,local_extractos=False));self.p.recargar()
        rec=SimpleNamespace(buscar=lambda *a,**kw:{'resultados':[self.f],'tiempos_ms':{}})
        with patch('memoria_economica.rag.motor.contexto.PoliticaPermisos',return_value=self.p):c=Contexto(rec,config={"activo":False})
        c.recuperar(SimpleNamespace(pregunta_resuelta='crisis',territorios=[],documentos=[]))
        self.assertNotIn('texto',c.locales[0]);self.assertEqual(c.locales[0]['tipo'],'referencia_bibliografica')

    def test_clasificacion_autorizada_global_y_control_individual(self):
        from test_motor import plan
        extras={hashlib.sha256(str(i).encode()).hexdigest():decision(fuente_id='fuente_'+str(i),documento_id=i+2) for i in range(200)}
        self.p.documentos.update(extras);calls=[]
        def avanzada(*a,**kw):
            calls.append(kw['filtros'].fuentes)
            # Un buscador defectuoso no puede autorizar una identidad falsa.
            falsa=self.f|{'documento_id':9999,'fragmento_id':99}
            return {'resultados':[falsa,self.f],'tiempos_ms':{}}
        rec=SimpleNamespace(buscar=lambda *a,**k:{'resultados':[],'tiempos_ms':{}},buscar_avanzado=avanzada)
        with patch.object(self.p,'recargar'),patch('memoria_economica.rag.motor.contexto.PoliticaPermisos',return_value=self.p):
            c=Contexto(rec,config={'activo':True,'top_k_contexto':3,'max_caracteres_extracto':900})
            evidencias,_=c.recuperar(plan(pregunta_resuelta='crisis crédito'))
        self.assertEqual(len(calls),1);self.assertEqual(len(calls[0]),201)
        self.assertEqual([e['fragmento_id'] for e in evidencias],[1])

    def test_exclusion_antes_de_recuperar_texto(self):
        self.guardar(decision(groq_extractos=False,local_extractos=False,recuperacion_textual=False));self.p.recargar()
        def buscar(*a,**kw):
            self.assertIn(1,kw['filtros'].documentos_excluidos)
            return {'resultados':[],'tiempos_ms':{}}
        with patch('memoria_economica.rag.motor.contexto.PoliticaPermisos',return_value=self.p):c=Contexto(SimpleNamespace(buscar=buscar),config={"activo":False})
        c.recuperar(SimpleNamespace(pregunta_resuelta='Obra sintética',territorios=[],documentos=[]))
        self.assertFalse(admite({'documento_id':1},Filtros(documentos_excluidos=(1,)))[0])

    def test_respuestas_antiguas_no_necesitan_nuevo_campo(self):
        r=Respuesta(conversacion_id='c',consulta_id='q',pregunta='p',respuesta='r',estado='insuficiente')
        self.assertEqual(Respuesta.model_validate_json(r.model_dump_json()).evidencias_locales,[])

    def test_alias_mundial_no_acepta_territorios_inventados(self):
        self.assertEqual(territorio_del_plan('global'),'WLD')
        self.assertEqual(territorio_del_plan('Zorvania'),'Zorvania')

    def test_preseleccion_descarta_cuota_agotada_sin_restaurarla(self):
        d=decision(max_palabras_acumuladas=3)
        self.p.reservar([(d,'uno dos tres')])
        self.assertTrue(self.p.disponible(d,['uno dos tres']))
        self.assertFalse(self.p.disponible(d,['cuatro']))

    def test_saldo_historico_no_certificado_no_se_reinicia(self):
        d=decision(saldo_previo_no_certificado=True);self.guardar(d)
        self.assertFalse(self.p.disponible(d,[TEXTO]))
        with self.assertRaises(PermisoDenegado):self.p.validar_salida([self.e],self.rec,reservar=True)

    def test_inversion_detectada_en_comparacion_real(self):
        cita='La paridad de la moneda se fija al oro, directa o indirectamente a través del dólar.'
        self.assertTrue(invierte_paridad('Se fija la paridad al dólar, directa o indirectamente a través del oro.',cita))
        self.assertFalse(invierte_paridad('Se fija la paridad al oro, directa o indirectamente a través del dólar.',cita))

    def test_revision_ausente_denegacion_por_defecto(self):
        self.ruta.unlink()
        with self.assertRaises(PermisoDenegado):self.p.validar_salida([self.e],self.rec)

    def test_mas_de_cuatro_extractos_no_alcanzan_sdk(self):
        with self.assertRaises(PermisoDenegado):self.p.validar_salida([self.e]*5,self.rec)

    def test_no_envia_una_obra_breve_completa(self):
        self.guardar(decision(palabras_obra=5))
        with self.assertRaises(PermisoDenegado):self.p.validar_salida([self.e],self.rec)

    def test_busqueda_local_no_llama_llm(self):
        self.guardar(decision(groq_extractos=False));self.p.recargar()
        rec=SimpleNamespace(buscar=lambda *a,**kw:{'resultados':[self.f],'tiempos_ms':{}})
        with patch('memoria_economica.rag.motor.contexto.PoliticaPermisos',return_value=self.p):c=Contexto(rec,config={"activo":False})
        m=MotorRAG.__new__(MotorRAG);m.contexto=c
        # No hay cliente LLM: la ruta debe funcionar igualmente sin llamarlo.
        r=m.buscar_local('crisis crédito')
        self.assertEqual(r['llamadas_groq'],0);self.assertEqual(r['resultados'][0]['texto'],TEXTO)

    def test_turno_completo_no_filtra_tarjetas_locales_a_ninguna_etapa(self):
        sha2='b'*64;privado='Este pasaje solo admite consulta privada local. Contiene una explicación sintética de restricciones comerciales en el territorio de prueba.'
        datos={'version':2,'documentos':{SHA:decision(),sha2:decision(archivo_sha256=sha2,documento_id=2,fuente_id='privada',groq_extractos=False)}}
        self.ruta.write_text(json.dumps(datos),encoding='utf-8');self.p.recargar()
        f2={'documento_id':2,'fragmento_id':2,'texto':privado,'sha256_texto':hashlib.sha256(privado.encode()).hexdigest(),
            'referencia':{'archivo_sha256':sha2,'documento_id':2,'fuente_id':'privada','titulo':'Obra privada'}}
        rec=SimpleNamespace(buscar=lambda *a,**kw:{'resultados':[f2,self.f],'tiempos_ms':{}},_filas=self.rec._filas)
        with patch('memoria_economica.rag.motor.contexto.PoliticaPermisos',return_value=self.p):contexto=Contexto(rec,config={"activo":False})
        enviados=[]
        class Cliente:
            def generar(s,texto,**kw):
                enviados.append(texto)
                if kw['esquema'] is Plan:
                    valor=Plan(intencion='historica',pregunta_resuelta='¿Qué explica la obra?',territorios=[],indicadores=[],desde=None,hasta=None,acontecimientos=[],fuentes=[],operacion='ninguna',frecuencia=None,incluir_previsiones=False,documentos=[],tabla=False,grafico=False,aclaracion=None,idioma='es')
                elif kw['esquema'] is Borrador:
                    valor=Borrador(afirmaciones=[dict(texto='La crisis sintética redujo la actividad de las empresas.',evidencia_id='D1',cita_literal='La crisis sintética redujo la actividad de las empresas.',causal=False)],aspectos_sin_evidencia=[])
                else:valor=Revision(juicios=[dict(indice=0,respaldada=True,causalidad_respaldada=True,motivo='respaldada')],responde_pregunta=True)
                return ResultadoGroq('',valor,'openai/gpt-oss-120b',.1,10,10,20,{})
        m=self.motor(Cliente());m.contexto=contexto;m.recuperador=rec
        m.catalogo=SimpleNamespace(contexto=lambda p:{},fuentes_solicitadas=lambda *a:[],fuentes_resueltas=lambda *a:[])
        m.conversaciones=Conversaciones(Path(self.tmp.name)/'historial.sqlite3');self.addCleanup(m.conversaciones.cerrar)
        cid=m.conversaciones.nueva()['conversacion_id'];r=m.preguntar(cid,'solicitud-sintetica','¿Qué explica la obra?')
        self.assertEqual(r.estado,'suficiente');self.assertEqual(len(enviados),3)
        self.assertEqual(r.evidencias_locales[0]['texto'],privado)
        self.assertTrue(all(privado not in t and 'Obra privada' not in t for t in enviados))
        self.assertNotIn(privado,json.dumps(m.conversaciones.anterior(cid)))

    def test_buscador_general_excluye_antes_de_cargar_fragmentos(self):
        r=Recuperador.__new__(Recuperador);r.db=sqlite3.connect(':memory:');self.addCleanup(r.db.close)
        r.data_version=r.db.execute('PRAGMA data_version').fetchone()[0]
        r.documentos={1:{'fuente_id':'bloqueada'}}
        with patch('memoria_economica.rag.recuperacion.buscador.fuentes_sin_recuperacion',return_value={'bloqueada'}):
            self.assertEqual(r._elegibles(Filtros()),({},{}))

    def test_exclusion_legal_no_es_autorizacion_para_otras_fuentes(self):
        self.guardar(decision(groq_extractos=False,local_extractos=False,recuperacion_textual=False))
        self.assertEqual(fuentes_sin_recuperacion(self.ruta),{'ficticia'})


class TestAPILocal(unittest.TestCase):
    def test_ruta_local_y_aislamiento_de_tarjetas(self):
        class Motor:
            def __init__(s):s.conversaciones=s
            def buscar_local(s,p):return {'resultados':[{'tipo':'referencia_bibliografica'}],'llamadas_groq':0}
            def recuperar(s,cid,qid):
                if cid!='00000000-0000-0000-0000-000000000001':raise KeyError()
                return Respuesta(conversacion_id=cid,consulta_id=qid,pregunta='p',respuesta='r',estado='insuficiente',evidencias_locales=[{'tipo':'referencia_bibliografica','enviado_a_groq':False}])
            def cerrar(s):pass
        with TestClient(crear_app(ServicioRAG(Motor))) as c:
            r=c.post('/api/busqueda-local',json={'pregunta':'crisis crédito'})
            self.assertEqual(r.status_code,200);self.assertEqual(r.json()['llamadas_groq'],0)
            cid='00000000-0000-0000-0000-000000000001';qid='00000000-0000-0000-0000-000000000002'
            ruta=f'/api/conversaciones/{cid}/consultas/{qid}/evidencias-locales'
            self.assertFalse(c.get(ruta).json()['evidencias_locales'][0]['enviado_a_groq'])
            self.assertEqual(c.get(ruta.replace(cid,qid)).status_code,404)


if __name__=='__main__':unittest.main()

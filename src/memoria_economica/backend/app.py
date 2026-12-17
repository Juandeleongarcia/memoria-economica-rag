"""API local del RAG. Sin carga de claves/modelos durante el import."""
from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field
from typing import Literal
from memoria_economica.rag.recuperacion.buscador import Filtros
from .explorador import publico
from .web import registrar_web
from memoria_economica.rag.motor.esquemas import PreguntaAPI, Respuesta
from memoria_economica.rag.motor.servicio import ServicioRAG, ServicioOcupado, ServicioNoDisponible


class EstadoServicio(BaseModel):
    model_config=ConfigDict(extra='forbid')
    estado: str
    servicio: str
    rag_disponible: bool


class BusquedaLocal(BaseModel):
    model_config=ConfigDict(extra='forbid')
    pregunta: str = Field(min_length=1,max_length=1600)
    idioma: Literal['es','en']|None=None
    territorio: str|None=Field(default=None,max_length=100)
    fuente: str|None=Field(default=None,max_length=150)
    desde: int|None=Field(default=None,ge=1900,le=2099)
    hasta: int|None=Field(default=None,ge=1900,le=2099)


def crear_app(servicio=None) -> FastAPI:
    servicio=servicio or ServicioRAG()

    @asynccontextmanager
    async def ciclo(app):
        yield
        servicio.cerrar()

    aplicacion=FastAPI(title='La memoria económica',description='RAG local con evidencia verificable. Abra una conversación antes de preguntar; la preparación inicial carga los recursos una sola vez.',
        version='0.2.0',docs_url=None,redoc_url=None,openapi_url='/api/openapi.json',lifespan=ciclo)
    aplicacion.state.servicio=servicio

    @aplicacion.exception_handler(RequestValidationError)
    async def entrada_invalida(request,error):
        # FastAPI incluye input por defecto: podría reflejar credenciales pegadas por error.
        return JSONResponse({'detail':'Entrada no válida: revise campos, UUID y límites de longitud.'},status_code=422)

    @aplicacion.middleware('http')
    async def acceso_local(request:Request, call_next):
        host=request.url.hostname
        origen=request.headers.get('origin')
        cliente=request.client.host if request.client else ''
        if host not in ('127.0.0.1','localhost','::1','testserver') or cliente not in ('127.0.0.1','::1','testclient'):
            return JSONResponse({'detail':'Servicio disponible únicamente en el equipo local.'},status_code=403)
        if origen:
            esperado=f'{request.url.scheme}://{request.headers.get("host","")}'
            if origen!=esperado:
                return JSONResponse({'detail':'Origen no autorizado.'},status_code=403)
        if request.headers.get('transfer-encoding'):
            return JSONResponse({'detail':'Se requiere Content-Length; no se aceptan cuerpos chunked.'},status_code=411)
        longitud=request.headers.get('content-length','0')
        if not longitud.isdigit() or int(longitud)>12000:
            return JSONResponse({'detail':'Cuerpo demasiado grande.'},status_code=413)
        respuesta=await call_next(request)
        respuesta.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; font-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        respuesta.headers['X-Content-Type-Options']='nosniff'
        respuesta.headers['Referrer-Policy']='no-referrer'
        respuesta.headers['Permissions-Policy']='camera=(), microphone=(), geolocation=()'
        if request.url.path.startswith('/api/'):respuesta.headers['Cache-Control']='no-store'
        return respuesta

    @aplicacion.exception_handler(ServicioOcupado)
    async def ocupado(request,error):return JSONResponse({'detail':'Motor ocupado; reintente más tarde.'},status_code=429,headers={'Retry-After':'5'})

    @aplicacion.exception_handler(ServicioNoDisponible)
    async def no_disponible(request,error):return JSONResponse({'detail':'Motor no disponible. Compruebe los recursos locales y la configuración sin compartir secretos.'},status_code=503)

    def ejecutar(metodo,*args,publicar=False):
        try:return servicio.ejecutar(metodo,*args,publicar=True) if publicar else servicio.ejecutar(metodo,*args)
        except KeyError:raise HTTPException(404,'Recurso inexistente en esta conversación') from None
        except ValueError:raise HTTPException(409,'Solicitud incompatible con el estado o identificador reutilizado') from None

    @aplicacion.get('/api/salud',response_model=EstadoServicio,tags=['sistema'])
    def salud():return EstadoServicio(estado='ok',servicio='memoria-economica',rag_disponible=servicio.preparado)

    @aplicacion.get('/api/estado',tags=['sistema'])
    def estado():return {'preparado':servicio.preparado,'error':servicio.error,'ambito':'solo equipo local','preparacion':'POST /api/preparar o crear conversación; carga única por proceso'}

    @aplicacion.post('/api/preparar',tags=['sistema'])
    def preparar():return ejecutar('preparar')

    @aplicacion.get('/api/recursos',tags=['sistema'])
    def recursos():return ejecutar('estado')

    @aplicacion.post('/api/conversaciones',status_code=201,tags=['conversaciones'])
    def nueva():return ejecutar('conversaciones.nueva')

    @aplicacion.get('/api/conversaciones/{cid}',tags=['conversaciones'])
    def historial(cid:UUID):return {'turnos':ejecutar('conversaciones.historial',str(cid))}

    @aplicacion.delete('/api/conversaciones/{cid}',tags=['conversaciones'])
    def borrar(cid:UUID):
        ejecutar('conversaciones.borrar',str(cid));return {'eliminada':True}

    @aplicacion.post('/api/preguntas',response_model=Respuesta,tags=['consultas'])
    def preguntar(entrada:PreguntaAPI):return ejecutar('preguntar',str(entrada.conversacion_id),str(entrada.solicitud_id),entrada.pregunta,publicar=True)

    @aplicacion.post('/api/busqueda-local',tags=['consultas'])
    def busqueda_local(entrada:BusquedaLocal):
        if entrada.desde and entrada.hasta and entrada.desde>entrada.hasta:raise HTTPException(422,'Intervalo invertido')
        if not any((entrada.idioma,entrada.territorio,entrada.fuente,entrada.desde,entrada.hasta)):return publico(ejecutar('buscar_local',entrada.pregunta))
        filtros=Filtros(idiomas=(entrada.idioma,) if entrada.idioma else (),territorios=(entrada.territorio,) if entrada.territorio else (),fuentes=(entrada.fuente,) if entrada.fuente else (),desde=entrada.desde,hasta=entrada.hasta)
        return publico(ejecutar('buscar_local',entrada.pregunta,filtros))

    def consulta(cid,qid):return ejecutar('conversaciones.recuperar',str(cid),str(qid),publicar=True)

    @aplicacion.get('/api/conversaciones/{cid}/consultas/{qid}',response_model=Respuesta,tags=['consultas'])
    def resultado(cid:UUID,qid:UUID):return consulta(cid,qid)

    @aplicacion.get('/api/conversaciones/{cid}/consultas/{qid}/referencias',tags=['consultas'])
    def referencias(cid:UUID,qid:UUID):return {'referencias':consulta(cid,qid).referencias}

    @aplicacion.get('/api/conversaciones/{cid}/consultas/{qid}/evidencias-locales',tags=['consultas'])
    def locales(cid:UUID,qid:UUID):return {'evidencias_locales':consulta(cid,qid).evidencias_locales,'ambito':'Consulta privada local; no enviadas a Groq ni usadas para generar la respuesta.'}

    @aplicacion.get('/api/conversaciones/{cid}/consultas/{qid}/tablas',tags=['consultas'])
    def tablas(cid:UUID,qid:UUID):return {'tablas':consulta(cid,qid).tablas}

    @aplicacion.get('/api/conversaciones/{cid}/consultas/{qid}/graficos',tags=['consultas'])
    def graficos(cid:UUID,qid:UUID):return {'graficos':consulta(cid,qid).graficos}

    registrar_web(aplicacion,ejecutar,consulta)
    return aplicacion


app=crear_app()

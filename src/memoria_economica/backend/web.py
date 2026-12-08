"""Recursos web permitidos y endpoints de lectura independientes del LLM."""
from typing import Annotated,Literal
from uuid import UUID
from fastapi import HTTPException,Query
from fastapi.responses import FileResponse,Response
from pydantic import BaseModel,ConfigDict,Field
from ..rag.ingesta.adquisicion import RAIZ
from ..rag.almacenamiento.consultas import EvidenciaInsuficiente,SeleccionAmbigua
from ..rag.almacenamiento.calculos import SeriesIncompatibles
from .explorador import Explorador,proyecto,tabla_csv


class ConsultaSeries(BaseModel):
    model_config=ConfigDict(extra='forbid')
    serie_ids:list[Annotated[str,Field(pattern=r'^[1-9][0-9]{0,18}$')]]=Field(min_length=1,max_length=4)
    desde:int=Field(ge=1900,le=2099)
    hasta:int=Field(ge=1900,le=2099)
    incluir_previsiones:bool=False


def registrar_web(app,ejecutar,consulta):
    # Lista fija: nunca montar repositorio, datos, modelos ni rutas arbitrarias.
    recursos={'app.css':'css/app.css','app.js':'js/app.js','core.js':'js/core.js',
        'plotly.min.js':'assets/vendor/plotly-basic.min.js','plotly-es.js':'assets/vendor/plotly-locale-es.js','logo.svg':'assets/logo.svg'}

    def archivo_frontend(relativo):
        raiz=(RAIZ/'frontend').resolve();archivo=raiz/relativo
        if not raiz.is_relative_to(RAIZ.resolve()) or archivo.is_symlink() or not archivo.resolve().is_relative_to(raiz):raise HTTPException(404,'Recurso no disponible')
        return archivo

    @app.get('/',include_in_schema=False)
    def inicio():return FileResponse(archivo_frontend('index.html'),media_type='text/html',headers={'Cache-Control':'no-cache'})

    @app.get('/favicon.ico',include_in_schema=False)
    def favicon():return Response(status_code=204)

    @app.get('/static/{nombre}',include_in_schema=False)
    def estatico(nombre:str):
        if nombre not in recursos:raise HTTPException(404,'Recurso no disponible')
        return FileResponse(archivo_frontend(recursos[nombre]),headers={'Cache-Control':'no-cache'})

    def leer(metodo,*args,**kwargs):
        e=Explorador()
        try:return getattr(e,metodo)(*args,**kwargs)
        except EvidenciaInsuficiente as ex:raise HTTPException(404,ex.detalle) from None
        except SeriesIncompatibles:raise HTTPException(409,'Las series tienen distintas unidades, definiciones, fuentes o metodologías; no pueden compararse.') from None
        except SeleccionAmbigua as ex:raise HTTPException(409,str(ex)) from None
        finally:e.cerrar()

    @app.get('/api/proyecto',tags=['proyecto'])
    def informacion():return proyecto()

    @app.get('/api/explorador/catalogo/{tipo}',tags=['explorador'])
    def catalogo(tipo:Literal['territorios','indicadores','fuentes'],q:str=Query(default='',max_length=120),territorio:str|None=Query(default=None,max_length=100),fuente:str|None=Query(default=None,max_length=150),limite:int=Query(default=50,ge=1,le=600),indicador:str|None=Query(default=None,max_length=200)):
        return leer('catalogo',tipo,q,territorio,fuente,min(limite,600 if tipo=='territorios' else 50),indicador)

    @app.get('/api/explorador/series',tags=['explorador'])
    def series(territorio:str=Query(max_length=100),indicador:str=Query(max_length=200),fuente:str|None=Query(default=None,max_length=150)):
        return leer('series',territorio,indicador,fuente)

    @app.get('/api/explorador/series/{serie_id}/disponibilidad',tags=['explorador'])
    def disponibilidad(serie_id:int,incluir_previsiones:bool=False):
        if not 0<serie_id<2**63:raise HTTPException(422,'Identificador de serie no válido')
        return leer('disponibilidad',serie_id,incluir_previsiones)

    @app.post('/api/explorador/consulta',tags=['explorador'])
    def datos(entrada:ConsultaSeries):
        ids=[int(s) for s in entrada.serie_ids]
        if any(s>=2**63 for s in ids):raise HTTPException(422,'Identificador de serie no válido')
        return leer('consultar',ids,entrada.desde,entrada.hasta,entrada.incluir_previsiones)

    @app.post('/api/explorador/csv',tags=['explorador'])
    def datos_csv(entrada:ConsultaSeries):
        r=datos(entrada)
        try:contenido=tabla_csv({'filas':[f for t in r['tablas'] for f in t['filas']]})
        except PermissionError:raise HTTPException(403,'Exportación no autorizada para esta fuente; puede consultarla de forma privada.') from None
        return Response(contenido,media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename="memoria-economica.csv"'})

    @app.get('/api/conversaciones',tags=['conversaciones'])
    def listar(papelera:bool=False):return {'conversaciones':ejecutar('conversaciones.listar',papelera)}

    @app.post('/api/conversaciones/{cid}/restaurar',tags=['conversaciones'])
    def restaurar(cid:UUID):return ejecutar('conversaciones.restaurar',str(cid))

    @app.get('/api/conversaciones/{cid}/consultas/{qid}/tablas/{indice}/csv',tags=['consultas'])
    def exportar_tabla(cid:UUID,qid:UUID,indice:int):
        r=consulta(cid,qid)
        if not 0<=indice<len(r.tablas):raise HTTPException(404,'Tabla no disponible')
        try:contenido=tabla_csv(r.tablas[indice])
        except PermissionError:raise HTTPException(403,'Esta tabla permite consulta privada; exportación pendiente de autorización.') from None
        return Response(contenido,media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename="tabla-economica.csv"'})

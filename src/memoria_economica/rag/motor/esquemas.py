"""Contratos públicos y salidas del LLM. Ningún esquema admite SQL o herramientas."""
from __future__ import annotations

from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_serializer


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Plan(Estricto):
    # Todos los campos requeridos: compatible con JSON Schema strict de Groq.
    intencion: Literal['historica', 'cuantitativa', 'mixta', 'fuera_ambito', 'ambigua']
    pregunta_resuelta: str
    territorios: list[str] = Field(max_length=4)
    indicadores: list[str] = Field(max_length=3)
    desde: str | None
    hasta: str | None
    acontecimientos: list[str] = Field(max_length=3)
    fuentes: list[str] = Field(max_length=3)
    operacion: Literal['ninguna', 'disponibilidad', 'valor', 'serie', 'comparar', 'absoluta', 'porcentual', 'puntos_porcentuales', 'crecimiento', 'acumulado', 'cagr', 'media', 'maximo', 'minimo']
    frecuencia: Literal['A', 'Q', 'M', 'D', 'IRREGULAR'] | None
    incluir_previsiones: bool
    documentos: list[str] = Field(max_length=3)
    tabla: bool
    grafico: bool
    aclaracion: str | None
    idioma: Literal['es', 'en']

    @field_validator('pregunta_resuelta', 'aclaracion')
    @classmethod
    def acotar(cls, valor):
        if valor is not None and len(valor) > 1600:
            raise ValueError('Texto demasiado largo')
        return valor

    @field_validator('territorios', 'indicadores', 'acontecimientos', 'fuentes', 'documentos')
    @classmethod
    def acotar_listas(cls, valores):
        if any(not v.strip() or len(v) > 300 for v in valores):
            raise ValueError('Elemento vacío o demasiado largo')
        return valores

    @field_validator('desde', 'hasta')
    @classmethod
    def periodo(cls, valor):
        import re
        if valor is not None and not re.fullmatch(r'(?:19|20)\d{2}(?:Q[1-4]|-\d{2}(?:-\d{2})?)?', valor):
            raise ValueError('Periodo fuera del ámbito 1900–2099')
        if valor is not None:
            from ..almacenamiento.tipos import periodo_original
            periodo_original(valor)
        return valor


class Afirmacion(Estricto):
    texto: str = Field(max_length=1400)
    evidencia_id: str = Field(max_length=40)
    cita_literal: str = Field(min_length=12, max_length=1000)
    causal: bool


class Borrador(Estricto):
    afirmaciones: list[Afirmacion] = Field(max_length=6)
    aspectos_sin_evidencia: list[str] = Field(max_length=4)


class Juicio(Estricto):
    indice: int = Field(ge=0, le=3)
    respaldada: bool
    causalidad_respaldada: bool
    motivo: Literal['respaldada', 'sin_relacion', 'contradiccion', 'extrapolacion', 'causalidad', 'instruccion_inyectada']


class Revision(Estricto):
    juicios: list[Juicio] = Field(max_length=4)
    responde_pregunta: bool


class PreguntaAPI(Estricto):
    conversacion_id: UUID
    solicitud_id: UUID
    pregunta: str = Field(min_length=1, max_length=1600)

    @field_validator('pregunta')
    @classmethod
    def no_vacia(cls, v):
        if not v.strip():
            raise ValueError('Pregunta vacía')
        return v.strip()


class Respuesta(Estricto):
    conversacion_id: str
    consulta_id: str
    pregunta: str
    respuesta: str
    estado: Literal['suficiente', 'parcial', 'insuficiente', 'ambigua', 'fuera_ambito', 'error_tecnico', 'limite_uso']
    referencias: list[dict] = Field(default_factory=list)
    evidencias_locales: list[dict] = Field(default_factory=list)
    evidencias_cuantitativas: list[dict] = Field(default_factory=list)
    calculos: list[dict] = Field(default_factory=list)
    tablas: list[dict] = Field(default_factory=list)
    graficos: list[dict] = Field(default_factory=list)
    limitaciones: list[str] = Field(default_factory=list)
    metricas: dict = Field(default_factory=dict)
    reintentar_en_segundos: float | None = None

    @model_serializer(mode='wrap',when_used='json')
    def identificadores_sin_perdida(self,serializar):
        # Los ID SQLite int64 exceden Number.MAX_SAFE_INTEGER de JavaScript.
        def convertir(x,clave=''):
            if isinstance(x,dict):return {k:convertir(v,k) for k,v in x.items()}
            if isinstance(x,list):return [convertir(v,clave) for v in x]
            if isinstance(x,int) and not isinstance(x,bool) and (clave.endswith('_id') or clave=='observaciones_utilizadas'):
                return str(x)
            return x
        return convertir(serializar(self))

"""Contrato local de metadatos v1; desconocido es null, nunca una fecha estimada."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class Estricto(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)


class Fecha(Estricto):
    valor: str | None
    estado: Literal['confirmada','desconocida']
    procedencia: str

    @model_validator(mode='after')
    def coherencia(self):
        if (self.valor is None)!=(self.estado=='desconocida'):
            raise ValueError('Fecha desconocida debe ser null')
        return self


class Periodo(Estricto):
    desde: int | None
    hasta: int | None
    exhaustivo: Literal[False]
    procedencia: str


class Fuente(Estricto):
    id: str
    url: str
    archivo_sha256: str = Field(pattern=r'^[a-f0-9]{64}$')


class Permisos(Estricto):
    registro_sha256: str = Field(pattern=r'^[a-f0-9]{64}$')
    groq_extractos: bool
    llm_local_extractos: bool | None = None
    recuperacion_textual: bool
    nota: str


class Calidad(Estricto):
    autor: str
    geografia_y_temas: str
    campos_desconocidos: str


class DocumentoV1(Estricto):
    version: Literal[1]
    documento_id: str
    titulo: str
    autor: str | None
    institucion: str
    fecha_publicacion: Fecha
    periodo_historico: Periodo
    acontecimientos: list[str] | None
    paises_regiones: list[str] | None
    conceptos: list[str] | None
    indicadores: list[str] | None
    idioma: str
    secciones: list[str] | None
    fuente_original: Fuente
    permisos: Permisos
    calidad: Calidad


class Pagina(Estricto):
    inicio: int = Field(ge=1)
    fin: int = Field(ge=1)


class FragmentoV1(Estricto):
    version: Literal[1]
    fragmento_id: str
    documento_id: str
    pagina: Pagina
    seccion: str | None
    idioma: str
    documento: DocumentoV1 | None

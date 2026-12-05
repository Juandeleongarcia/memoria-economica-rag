"""Aplicación FastAPI mínima, sin credenciales, corpus ni inicialización del RAG."""

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict


class EstadoServicio(BaseModel):
    """Contrato público de salud; no contiene configuración privada."""

    model_config = ConfigDict(extra="forbid")

    estado: Literal["ok"]
    servicio: Literal["memoria-economica"]
    rag_disponible: Literal[False]


def crear_app() -> FastAPI:
    """Construye una API mínima sin leer .env ni conectar con servicios externos."""
    aplicacion = FastAPI(
        title="La memoria económica",
        description="Backend inicial. Solo está implementada la comprobación de salud.",
        version="0.1.0",
        docs_url=None,
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )

    @aplicacion.get("/api/salud", response_model=EstadoServicio, tags=["sistema"])
    def salud() -> EstadoServicio:
        """Informa de que el servicio HTTP funciona; no certifica un RAG operativo."""
        return EstadoServicio(
            estado="ok", servicio="memoria-economica", rag_disponible=False,
        )

    return aplicacion


app = crear_app()

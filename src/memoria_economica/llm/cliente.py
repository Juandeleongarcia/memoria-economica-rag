"""Integración síncrona y modular, sin herramientas ni sustitución de modelo."""

from dataclasses import dataclass
import logging
from time import perf_counter
from typing import TypeVar

import groq
import httpx
from pydantic import BaseModel, ValidationError

from .configuracion import ConfiguracionGroq
from .errores import (
    ErrorAutenticacionGroq, ErrorConexionGroq, ErrorLimiteGroq,
    ErrorPermisosGroq, ErrorRespuestaGroq, ErrorServicioGroq,
    ErrorSolicitudGroq, ErrorTimeoutGroq,
)


T = TypeVar("T", bound=BaseModel)
CABECERAS_CUOTA = (
    "x-ratelimit-limit-requests", "x-ratelimit-limit-tokens",
    "x-ratelimit-remaining-requests", "x-ratelimit-remaining-tokens",
    "x-ratelimit-reset-requests", "x-ratelimit-reset-tokens", "retry-after",
)


@dataclass(frozen=True)
class ResultadoGroq:
    texto: str
    datos: BaseModel | None
    modelo: str
    segundos: float
    tokens_entrada: int
    tokens_salida: int
    tokens_total: int
    cuotas: dict[str, str]
    tokens_entrada_cache: int | None = None

    def metricas(self) -> dict:
        """Solo valores públicos, sin cabeceras de autorización ni SDK crudo."""
        return {
            "modelo": self.modelo, "latencia_segundos": self.segundos,
            "tokens_entrada": self.tokens_entrada, "tokens_salida": self.tokens_salida,
            "tokens_total": self.tokens_total, "cabeceras_cuota": self.cuotas,
            "tokens_entrada_cache": self.tokens_entrada_cache,
        }


class ClienteGroq:
    """Un modelo inmutable por instancia; cada método realiza una única petición.

    El backend ejecuta este cliente fuera del event loop, en el hilo propietario
    del motor. El SDK no reintenta ni cambia de modelo automáticamente.
    """

    def __init__(self, configuracion: ConfiguracionGroq, *, transporte: httpx.BaseTransport | None = None):
        for nombre in ("groq", "httpx", "httpcore"):
            logging.getLogger(nombre).setLevel(logging.CRITICAL + 1)
        self._configuracion = configuracion
        self._sdk = groq.Groq(
            api_key=configuracion.clave.get_secret_value(),
            base_url="https://api.groq.com", max_retries=0,
            timeout=httpx.Timeout(configuracion.timeout_segundos, connect=configuracion.conexion_segundos),
            http_client=httpx.Client(transport=transporte, trust_env=False, follow_redirects=False),
        )

    @property
    def modelo(self) -> str:
        return self._configuracion.modelo

    def cerrar(self):
        self._sdk.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.cerrar()

    def _traducir_error(self, error):
        # Nunca incluir str(error), respuesta HTTP cruda o request con Authorization.
        if isinstance(error, groq.AuthenticationError):
            return ErrorAutenticacionGroq("Groq rechazó la autenticación. Revisa la clave local sin compartirla.")
        if isinstance(error, groq.PermissionDeniedError):
            return ErrorPermisosGroq("La cuenta no tiene permiso para esta operación o modelo.")
        if isinstance(error, groq.APITimeoutError):
            return ErrorTimeoutGroq("Groq no respondió dentro del timeout configurado.")
        if isinstance(error, groq.APIConnectionError):
            return ErrorConexionGroq("No se pudo establecer conexión con Groq.")
        if isinstance(error, groq.RateLimitError):
            try:
                espera = float(error.response.headers.get("retry-after", ""))
                if not 0 <= espera <= 86400:
                    espera = None
            except ValueError:
                espera = None
            return ErrorLimiteGroq(espera)
        if isinstance(error, groq.APIStatusError) and error.status_code >= 500:
            return ErrorServicioGroq("El servicio Groq no está disponible temporalmente.")
        return ErrorSolicitudGroq("Groq rechazó la solicitud. Revisa modelo, parámetros y tamaño del contexto.")

    def _error_publico(self,error):
        traducido=self._traducir_error(error)
        traducido.http_status=getattr(error,'status_code',None)
        cuerpo=getattr(error,'body',None)
        cuerpo=cuerpo.get('error',cuerpo) if isinstance(cuerpo,dict) else {}
        codigo=cuerpo.get('code') if isinstance(cuerpo,dict) else None
        traducido.codigo=codigo if codigo in ('json_validate_failed','json_schema_invalid','context_length_exceeded','rate_limit_exceeded') else 'no_clasificado'
        return traducido

    def listar_modelos(self) -> dict:
        """Catálogo autenticado; visibilidad no garantiza permiso de inferencia."""
        try:
            respuesta = self._sdk.models.with_raw_response.list()
            modelos = respuesta.parse()
        except groq.APIError as error:
            raise self._error_publico(error) from None
        return {
            "http_status": respuesta.status_code,
            "modelos": [{"id": m.id, "activo": getattr(m, "active", None)} for m in modelos.data],
        }

    def generar(self, pregunta: str, *, instrucciones: str, esquema: type[T] | None = None) -> ResultadoGroq:
        if not pregunta.strip() or not instrucciones.strip():
            raise ErrorSolicitudGroq("La pregunta y las instrucciones no pueden estar vacías.")
        if len(pregunta) + len(instrucciones) > self._configuracion.max_caracteres_entrada:
            raise ErrorSolicitudGroq("La entrada excede el presupuesto local de caracteres.")
        formato = {}
        if esquema is not None:
            formato["response_format"] = {
                "type": "json_schema", "json_schema": {
                    "name": esquema.__name__, "strict": True, "schema": esquema.model_json_schema(),
                },
            }
        inicio = perf_counter()
        try:
            respuesta = self._sdk.chat.completions.with_raw_response.create(
                model=self.modelo,
                messages=[{"role": "system", "content": instrucciones}, {"role": "user", "content": pregunta}],
                temperature=self._configuracion.temperatura,
                max_completion_tokens=self._configuracion.max_tokens_salida,
                reasoning_effort=self._configuracion.razonamiento, include_reasoning=False,
                tool_choice="none", stream=False, n=1, store=False,
                service_tier="on_demand", **formato,
            )
            completado = respuesta.parse()
        except groq.APIError as error:
            raise self._error_publico(error) from None
        segundos = round(perf_counter() - inicio, 4)
        uso=completado.usage
        metricas_error={'modelo':self.modelo,'latencia_segundos':segundos,
            'tokens_entrada':uso.prompt_tokens if uso else 0,'tokens_salida':uso.completion_tokens if uso else 0,
            'tokens_total':uso.total_tokens if uso else 0,'cabeceras_cuota':{k:respuesta.headers[k] for k in CABECERAS_CUOTA if k in respuesta.headers}}
        if completado.model != self.modelo or len(completado.choices) != 1:
            raise ErrorRespuestaGroq("Groq devolvió un modelo o número de respuestas inesperado.")
        opcion = completado.choices[0]
        if opcion.finish_reason != "stop" or opcion.message.tool_calls or getattr(opcion.message, "function_call", None):
            raise ErrorRespuestaGroq("Respuesta incompleta o intento de herramienta no permitido.",metricas=metricas_error)
        texto = opcion.message.content
        if not texto or not texto.strip() or completado.usage is None:
            raise ErrorRespuestaGroq("Groq devolvió una respuesta vacía o sin métricas de consumo.")
        try:
            datos = esquema.model_validate_json(texto) if esquema is not None else None
        except (ValidationError, ValueError, TypeError) as error:
            detalle=[{'loc':list(e['loc']),'tipo':e['type']} for e in error.errors(include_input=False,include_context=False)] if isinstance(error,ValidationError) else None
            raise ErrorRespuestaGroq("La respuesta no cumple el esquema estructurado solicitado.",metricas=metricas_error,validacion=detalle) from None
        uso = completado.usage
        details=getattr(uso,'prompt_tokens_details',None)
        cached=details.get('cached_tokens') if isinstance(details,dict) else getattr(details,'cached_tokens',None)
        cached=cached if type(cached) is int and 0<=cached<=uso.prompt_tokens else None
        return ResultadoGroq(
            texto=texto, datos=datos, modelo=self.modelo, segundos=segundos,
            tokens_entrada=uso.prompt_tokens, tokens_salida=uso.completion_tokens,
            tokens_total=uso.total_tokens,
            cuotas={k: respuesta.headers[k] for k in CABECERAS_CUOTA if k in respuesta.headers},
            tokens_entrada_cache=cached,
        )

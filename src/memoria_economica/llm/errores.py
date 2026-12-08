"""Errores públicos con mensajes fijos: nunca incluyen respuestas o claves crudas."""


class ErrorGroq(Exception):
    """Base de los errores controlados de la integración."""


class ErrorConfiguracionGroq(ErrorGroq):
    pass


class ErrorAutenticacionGroq(ErrorGroq):
    pass


class ErrorPermisosGroq(ErrorGroq):
    pass


class ErrorConexionGroq(ErrorGroq):
    pass


class ErrorTimeoutGroq(ErrorConexionGroq):
    pass


class ErrorLimiteGroq(ErrorGroq):
    def __init__(self, reintentar_en_segundos: float | None = None):
        super().__init__("Límite de uso de Groq alcanzado. Espera antes de repetir la solicitud.")
        self.reintentar_en_segundos = reintentar_en_segundos


class ErrorSolicitudGroq(ErrorGroq):
    pass


class ErrorServicioGroq(ErrorGroq):
    pass


class ErrorRespuestaGroq(ErrorGroq):
    def __init__(self,mensaje,*,metricas=None,validacion=None):
        super().__init__(mensaje)
        self.metricas=metricas
        self.validacion=validacion

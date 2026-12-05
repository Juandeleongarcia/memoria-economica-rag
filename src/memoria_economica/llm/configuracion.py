"""Lectura explícita de configuración pública y de .env sin exportar la clave."""

from dataclasses import dataclass, field
from pathlib import Path
import tomllib

from dotenv import dotenv_values
from pydantic import SecretStr

from .errores import ErrorConfiguracionGroq


RAIZ_PROYECTO = Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class ConfiguracionGroq:
    modelo: str
    clave: SecretStr = field(repr=False)
    timeout_segundos: float = 30
    conexion_segundos: float = 10
    max_tokens_salida: int = 1024
    max_caracteres_entrada: int = 12000
    temperatura: float = 0
    razonamiento: str = "low"

    def __post_init__(self):
        if not self.modelo or not self.modelo.strip() or not self.clave.get_secret_value().strip():
            raise ErrorConfiguracionGroq("Modelo o credencial de Groq sin configurar.")
        if not 0 < self.conexion_segundos <= self.timeout_segundos <= 120:
            raise ErrorConfiguracionGroq("Timeout de Groq fuera del intervalo permitido.")
        if not 1 <= self.max_tokens_salida <= 4096 or not 1 <= self.max_caracteres_entrada <= 24000:
            raise ErrorConfiguracionGroq("Presupuesto de entrada o salida no válido.")
        if not 0 <= self.temperatura <= 1 or self.razonamiento not in {"low", "medium", "high"}:
            raise ErrorConfiguracionGroq("Parámetros de generación no válidos.")


def cargar_configuracion_groq(raiz: Path = RAIZ_PROYECTO) -> ConfiguracionGroq:
    """Lee el archivo explícito del TOML; sin búsqueda ni override del entorno."""
    try:
        with (raiz / "config" / "configuracion.toml").open("rb") as archivo:
            datos = tomllib.load(archivo)["llm"]
        if datos.get("proveedor") != "groq":
            raise ErrorConfiguracionGroq("El proveedor configurado debe ser Groq.")
        # UTF-8 con o sin BOM. Sin interpolación ni cambios en os.environ.
        ruta_env = (raiz / datos.get("archivo_env", ".env")).resolve()
        valores = dotenv_values(ruta_env, encoding="utf-8-sig", interpolate=False, verbose=False)
        clave = valores.get("GROQ_API_KEY")
        if not clave or not clave.strip():
            raise ErrorConfiguracionGroq("GROQ_API_KEY no tiene valor en el archivo privado configurado.")
        return ConfiguracionGroq(
            modelo=datos["modelo"], clave=SecretStr(clave.strip()),
            timeout_segundos=datos.get("timeout_segundos", 30),
            conexion_segundos=datos.get("conexion_segundos", 10),
            max_tokens_salida=datos.get("max_tokens_salida", 1024),
            max_caracteres_entrada=datos.get("max_caracteres_entrada", 12000),
            temperatura=datos.get("temperatura", 0), razonamiento=datos.get("razonamiento", "low"),
        )
    except ErrorConfiguracionGroq:
        raise
    except (OSError, UnicodeError, KeyError, TypeError, ValueError):
        raise ErrorConfiguracionGroq("No se pudo cargar la configuración de Groq. Revisa TOML y .env en UTF-8.") from None

"""Contratos locales y seguridad con credenciales ficticias y HTTP simulado."""

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import httpx
from pydantic import BaseModel, ConfigDict, SecretStr

from memoria_economica.llm import ClienteGroq, cargar_configuracion_groq
from memoria_economica.llm.configuracion import ConfiguracionGroq
from memoria_economica.llm.errores import (
    ErrorAutenticacionGroq, ErrorConfiguracionGroq, ErrorConexionGroq,
    ErrorLimiteGroq, ErrorPermisosGroq, ErrorRespuestaGroq,
    ErrorServicioGroq, ErrorSolicitudGroq, ErrorTimeoutGroq,
)


MODELO = "openai/gpt-oss-120b"
FICTICIA = "valor-ficticio-no-es-una-credencial"


class ObjetoPrueba(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: str
    anio: int


def respuesta(texto="Respuesta de prueba", modelo=MODELO, fin="stop"):
    return {
        "id": "prueba-local", "object": "chat.completion", "created": 0, "model": modelo,
        "choices": [{"index": 0, "finish_reason": fin, "message": {"role": "assistant", "content": texto}}],
        "usage": {"prompt_tokens": 20, "completion_tokens": 10, "total_tokens": 30},
    }


class TestClienteGroq(unittest.TestCase):
    def cliente(self, manejador, **opciones):
        return ClienteGroq(
            ConfiguracionGroq(modelo=MODELO, clave=SecretStr(FICTICIA), **opciones),
            transporte=httpx.MockTransport(manejador),
        )

    def test_modelo_unico_y_herramientas_desactivadas(self):
        peticiones = []

        def manejador(req):
            peticiones.append(json.loads(req.content))
            return httpx.Response(200, json=respuesta(), headers={
                "x-ratelimit-limit-requests": "1000", "x-ratelimit-limit-tokens": "8000",
                "authorization": FICTICIA,
            })

        with self.cliente(manejador) as cliente:
            resultado = cliente.generar("Pregunta", instrucciones="Responde en español.")
        payload = peticiones[0]
        self.assertEqual(len(peticiones), 1)
        self.assertEqual(payload["model"], MODELO)
        self.assertEqual(payload["tool_choice"], "none")
        self.assertEqual(payload["service_tier"], "on_demand")
        self.assertFalse(payload["store"])
        for campo in ("tools", "functions", "search_settings", "compound_custom"):
            self.assertNotIn(campo, payload)
        self.assertNotIn(FICTICIA, json.dumps(payload))
        self.assertNotIn(FICTICIA, str(resultado.metricas()))
        self.assertEqual(resultado.tokens_total, 30)

    def test_estructura_y_validacion_local(self):
        def manejador(req):
            payload = json.loads(req.content)
            self.assertTrue(payload["response_format"]["json_schema"]["strict"])
            return httpx.Response(200, json=respuesta('{"tipo":"cuantitativa","anio":2008}'))
        with self.cliente(manejador) as cliente:
            resultado = cliente.generar("Pregunta", instrucciones="Extrae JSON.", esquema=ObjetoPrueba)
        self.assertEqual(resultado.datos.anio, 2008)

    def test_estructura_invalida_no_se_acepta(self):
        with self.cliente(lambda req: httpx.Response(200, json=respuesta('{"dato":"incorrecto"}'))) as cliente:
            with self.assertRaises(ErrorRespuestaGroq):
                cliente.generar("Pregunta", instrucciones="JSON.", esquema=ObjetoPrueba)

    def test_http_errores_saneados_sin_reintentos(self):
        for codigo, clase in ((401, ErrorAutenticacionGroq), (403, ErrorPermisosGroq),
                              (429, ErrorLimiteGroq), (400, ErrorSolicitudGroq), (500, ErrorServicioGroq)):
            peticiones = []
            def manejador(req):
                peticiones.append(req)
                return httpx.Response(codigo, json={"error": {"message": FICTICIA}}, headers={"retry-after": "2"})
            with self.subTest(codigo=codigo), self.cliente(manejador) as cliente:
                with self.assertRaises(clase) as capturado:
                    cliente.generar("Pregunta", instrucciones="Responde.")
                self.assertNotIn(FICTICIA, str(capturado.exception))
                self.assertEqual(len(peticiones), 1)
                if codigo == 429:
                    self.assertEqual(capturado.exception.reintentar_en_segundos, 2)

    def test_conexion_y_timeout_saneados(self):
        for origen, destino in ((httpx.ConnectError, ErrorConexionGroq), (httpx.ReadTimeout, ErrorTimeoutGroq)):
            def manejador(req):
                raise origen(FICTICIA, request=req)
            with self.subTest(error=origen.__name__), self.cliente(manejador) as cliente:
                with self.assertRaises(destino) as capturado:
                    cliente.generar("Pregunta", instrucciones="Responde.")
                self.assertNotIn(FICTICIA, str(capturado.exception))

    def test_truncamiento_y_modelo_inesperado(self):
        for cuerpo in (respuesta(fin="length"), respuesta(modelo="otro-modelo")):
            with self.subTest(cuerpo=cuerpo["model"]), self.cliente(lambda req: httpx.Response(200, json=cuerpo)) as cliente:
                with self.assertRaises(ErrorRespuestaGroq):
                    cliente.generar("Pregunta", instrucciones="Responde.")

    def test_limite_local_impide_solicitud(self):
        with self.cliente(lambda req: self.fail("No debe existir petición"), max_caracteres_entrada=10) as cliente:
            with self.assertRaises(ErrorSolicitudGroq):
                cliente.generar("Entrada demasiado larga", instrucciones="Responde.")

    def test_configuracion_no_muestra_credencial(self):
        configuracion = ConfiguracionGroq(modelo=MODELO, clave=SecretStr(FICTICIA))
        self.assertNotIn(FICTICIA, repr(configuracion))

    def test_dotenv_bom_y_entorno_vacio_no_sobrescribe(self):
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta)
            (raiz / "config").mkdir()
            (raiz / "config/configuracion.toml").write_text(f'[llm]\nproveedor="groq"\nmodelo="{MODELO}"\n', encoding="utf-8")
            (raiz / ".env").write_text("GROQ_API_KEY=" + FICTICIA, encoding="utf-8-sig")
            with patch.dict(os.environ, {"GROQ_API_KEY": ""}):
                cargada = cargar_configuracion_groq(raiz)
                self.assertEqual(cargada.clave.get_secret_value(), FICTICIA)
                self.assertEqual(os.environ["GROQ_API_KEY"], "")

    def test_archivo_privado_explicito(self):
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta)
            (raiz / "config").mkdir()
            (raiz / "config/configuracion.toml").write_text(f'[llm]\nproveedor="groq"\nmodelo="{MODELO}"\narchivo_env="privado.env"\n', encoding="utf-8")
            (raiz / "privado.env").write_text("GROQ_API_KEY=" + FICTICIA, encoding="utf-8")
            self.assertEqual(cargar_configuracion_groq(raiz).clave.get_secret_value(), FICTICIA)

    def test_falta_credencial_no_se_suple_del_entorno(self):
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta)
            (raiz / "config").mkdir()
            (raiz / "config/configuracion.toml").write_text(f'[llm]\nproveedor="groq"\nmodelo="{MODELO}"\n', encoding="utf-8")
            with patch.dict(os.environ, {"GROQ_API_KEY": FICTICIA}):
                with self.assertRaises(ErrorConfiguracionGroq):
                    cargar_configuracion_groq(raiz)

    def test_signos_negativos_unicode_en_evidencias(self):
        from scripts.verificar_groq import comprobar_evidencias
        for signo in ("-", "–", "−"):
            self.assertTrue(comprobar_evidencias(f"Datos simulados: {signo}5,00 % [E1][C1]."))
        self.assertFalse(comprobar_evidencias("Datos simulados: 5 % [E1][C1]."))


if __name__ == "__main__":
    unittest.main()

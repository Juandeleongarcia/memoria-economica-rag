"""Preparación automática: errores comprensibles sin revelar respuestas remotas."""
import contextlib
import importlib.util
import io
from pathlib import Path
import unittest
from unittest.mock import patch

import httpx

spec=importlib.util.spec_from_file_location('lanzador_web',Path(__file__).resolve().parents[1]/'scripts/iniciar_app.py')
lanzador=importlib.util.module_from_spec(spec)
spec.loader.exec_module(lanzador)


class TestPreparacionLanzador(unittest.TestCase):
    def test_preparar_no_lee_respuesta_privada_y_no_reintenta_inferencias(self):
        response=httpx.Response(200,request=httpx.Request('POST','http://127.0.0.1:8000/api/preparar'),json={'privado':'no-publicar-marca'})
        output=io.StringIO()
        with patch('httpx.post',return_value=response) as post,contextlib.redirect_stdout(output):
            self.assertTrue(lanzador.preparar_motor('http://127.0.0.1:8000'))
        post.assert_called_once_with('http://127.0.0.1:8000/api/preparar',timeout=240,trust_env=False)
        self.assertNotIn('no-publicar-marca',output.getvalue())

    def test_error_de_preparacion_no_imprime_cuerpo_ni_excepcion(self):
        output=io.StringIO()
        with patch('httpx.post',side_effect=httpx.ConnectError('mensaje-privado-de-prueba')),contextlib.redirect_stdout(output):
            self.assertFalse(lanzador.preparar_motor('http://127.0.0.1:8000'))
        self.assertNotIn('mensaje-privado',output.getvalue())
        self.assertIn('reintentarlo',output.getvalue())

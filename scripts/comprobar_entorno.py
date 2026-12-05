"""Comprobaciones locales de infraestructura; no implementa ni ejecuta un RAG.

No lee .env, no usa credenciales reales y no descarga modelos ni datos.
"""

from __future__ import annotations

import argparse
import faulthandler
from datetime import datetime, timezone
from importlib.metadata import version
from importlib.util import find_spec
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import platform
import sqlite3
import sys
import tempfile


RAIZ = Path(__file__).resolve().parents[1]
TEMPORALES = RAIZ / ".cache" / "tmp"
PAQUETES = (
    "faiss-cpu", "fastapi", "fonttools", "groq", "httpx", "numpy", "openpyxl", "pandas", "pypdf",
    "pydantic", "python-dotenv", "sentence-transformers", "starlette", "torch", "uvicorn",
    "transformers", "scikit-learn", "scipy", "pip", "setuptools", "truststore",
)


def comprobar_sqlite() -> str:
    with sqlite3.connect(":memory:") as conexion:
        conexion.execute("CREATE TABLE prueba (id INTEGER PRIMARY KEY, valor TEXT)")
        conexion.execute("INSERT INTO prueba VALUES (?, ?)", (1, "local"))
        assert conexion.execute("SELECT valor FROM prueba WHERE id = ?", (1,)).fetchone() == ("local",)
        conexion.execute("CREATE VIRTUAL TABLE textos USING fts5(contenido)")
        conexion.executemany("INSERT INTO textos VALUES (?)", [("historia economica",), ("prueba lexical",)])
        filas = conexion.execute(
            "SELECT contenido, bm25(textos) FROM textos WHERE textos MATCH ?",
            ("historia",),
        ).fetchall()
        assert len(filas) == 1 and filas[0][0] == "historia economica"
    return f"SQLite {sqlite3.sqlite_version}: SQL parametrizado y FTS5 con MATCH/bm25 correctos"


def comprobar_faiss() -> str:
    import faiss
    import numpy as np

    vectores = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1]], dtype="float32")
    indice = faiss.IndexFlatIP(3)
    indice.add(vectores)
    serializado = faiss.serialize_index(indice)
    recuperado = faiss.deserialize_index(serializado)
    puntuaciones, posiciones = recuperado.search(vectores[[1]], 1)
    assert posiciones.tolist() == [[1]]
    assert np.isclose(puntuaciones[0, 0], 1.0)
    return "FAISS: vecino esperado y serialización en memoria correctos"


def comprobar_sentence_transformers() -> str:
    import numpy as np
    from sentence_transformers import SentenceTransformer
    from sentence_transformers.sentence_transformer.modules import BoW
    import torch

    # BoW crea un módulo sintético en memoria: no carga pesos preentrenados.
    modelo = SentenceTransformer(
        modules=[BoW(vocab=["crisis", "economia", "historia"])],
        device="cpu",
    )
    vectores = modelo.encode(
        ["crisis economia", "historia"], normalize_embeddings=True,
        convert_to_numpy=True, show_progress_bar=False,
    )
    assert vectores.shape == (2, 3)
    assert np.isfinite(vectores).all()
    assert np.allclose(np.linalg.norm(vectores, axis=1), 1)
    assert torch.version.cuda is None
    return "Sentence Transformers/PyTorch CPU: inferencia sintética correcta; E5-small no descargado ni probado"


def comprobar_fastapi() -> str:
    from fastapi.testclient import TestClient
    from memoria_economica.backend.app import crear_app

    with TestClient(crear_app()) as cliente:
        respuesta = cliente.get("/api/salud")
        assert respuesta.status_code == 200
        assert respuesta.headers["content-type"].startswith("application/json")
        assert respuesta.json() == {
            "estado": "ok", "servicio": "memoria-economica", "rag_disponible": False,
        }
        assert cliente.post("/api/salud").status_code == 405
        assert cliente.get("/api/no-existe").status_code == 404
        esquema = cliente.get("/api/openapi.json")
        assert esquema.status_code == 200
        assert set(esquema.json()["paths"]) == {"/api/salud"}
    assert find_spec("streamlit") is None
    return "FastAPI TestClient: salud JSON 200, errores 404/405 y OpenAPI correctos; Streamlit ausente; RAG no disponible"


def comprobar_groq() -> str:
    import httpx
    from pydantic import SecretStr
    from memoria_economica.llm import ClienteGroq
    from memoria_economica.llm.configuracion import ConfiguracionGroq

    peticiones = []

    def respuesta_simulada(peticion: httpx.Request) -> httpx.Response:
        peticiones.append(peticion.url.path)
        return httpx.Response(200, json={
            "id": "prueba-local", "object": "chat.completion", "created": 0,
            "model": "openai/gpt-oss-120b",
            "choices": [{"index": 0, "finish_reason": "stop", "message": {
                "role": "assistant", "content": "SDK local correcto",
            }}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
        })

    # La clave es deliberadamente ficticia. MockTransport evita conexiones reales.
    with ClienteGroq(
        ConfiguracionGroq(modelo="openai/gpt-oss-120b", clave=SecretStr("valor-ficticio-solo-prueba-local")),
        transporte=httpx.MockTransport(respuesta_simulada),
    ) as cliente:
        respuesta = cliente.generar("Prueba local", instrucciones="Responde en español.")
    assert respuesta.texto == "SDK local correcto"
    assert peticiones == ["/openai/v1/chat/completions"]
    return "Cliente modular Groq: respuesta simulada correcta; sin red ni credenciales reales; modelo único GPT-OSS 120B"


def comprobar_formatos() -> str:
    import pandas as pd
    from openpyxl import Workbook, load_workbook
    from pypdf import PdfReader, PdfWriter
    from dotenv import dotenv_values

    libro = Workbook()
    libro.active.append(["prueba", 7])
    memoria_excel = BytesIO()
    libro.save(memoria_excel)
    libro.close()
    memoria_excel.seek(0)
    lectura = load_workbook(memoria_excel, read_only=True, data_only=True)
    assert lectura.active["B1"].value == 7
    lectura.close()
    memoria_pdf = BytesIO()
    escritor = PdfWriter()
    escritor.add_blank_page(width=72, height=72)
    escritor.write(memoria_pdf)
    memoria_pdf.seek(0)
    assert len(PdfReader(memoria_pdf).pages) == 1
    assert pd.DataFrame({"valor": [1, 2]})["valor"].sum() == 3
    # Se lee una cadena sintética; nunca el archivo .env del usuario.
    assert dotenv_values(stream=StringIO("GROQ_API_KEY=\n"), interpolate=False)["GROQ_API_KEY"] == ""
    return "PDF, Excel, pandas y dotenv: operaciones sintéticas en memoria correctas"


def main() -> int:
    analizador = argparse.ArgumentParser(description=__doc__)
    analizador.add_argument("--informe", type=Path, help="Guardar informe JSON sin secretos")
    argumentos = analizador.parse_args()

    TEMPORALES.mkdir(parents=True, exist_ok=True)
    tempfile.tempdir = str(TEMPORALES)
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    os.environ["HF_HOME"] = str(RAIZ / ".cache" / "huggingface")
    os.environ["SENTENCE_TRANSFORMERS_HOME"] = str(RAIZ / ".cache" / "sentence_transformers")

    informe = {
        "fecha_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(), "plataforma": platform.platform(),
        "sqlite": sqlite3.sqlite_version,
        "versiones": {nombre: version(nombre) for nombre in PAQUETES},
        "comprobaciones": [],
        "limites": [
            "Esta comprobación no lee .env ni utiliza una clave real.",
            "Esta prueba no descarga fuentes ni modelos; el corpus real se audita por separado.",
            "E5-small no se comprueba; la API real de Groq tiene un informe separado.",
            "El RAG está pendiente; GPT-OSS 120B es el único LLM seleccionado.",
            "Frontend HTML/CSS/JavaScript y Plotly.js pendientes; no hay prueba de navegador.",
            "TestClient valida la API local; el arranque HTTP real se verifica por separado.",
        ],
    }
    for nombre, comprobacion in (
        ("sqlite_fts5", comprobar_sqlite), ("faiss", comprobar_faiss),
        ("sentence_transformers", comprobar_sentence_transformers),
        ("fastapi", comprobar_fastapi), ("groq_sdk_simulado", comprobar_groq),
        ("formatos_y_dotenv", comprobar_formatos),
    ):
        print(f"Comprobando {nombre}...", flush=True)
        faulthandler.dump_traceback_later(120)
        try:
            detalle = comprobacion()
            resultado = {"nombre": nombre, "correcto": True, "detalle": detalle}
        except Exception as error:
            # El tipo basta para el informe; no volcar objetos o variables privadas.
            resultado = {"nombre": nombre, "correcto": False, "error": type(error).__name__}
        finally:
            faulthandler.cancel_dump_traceback_later()
        informe["comprobaciones"].append(resultado)
        print(f"{'OK' if resultado['correcto'] else 'ERROR'} | {nombre} | {resultado.get('detalle', resultado.get('error'))}", flush=True)

    if argumentos.informe:
        destino = argumentos.informe.resolve()
        destino.relative_to(RAIZ)  # No escribir informes fuera del proyecto.
        if destino.suffix.lower() != ".json" or destino.parent != RAIZ / "docs":
            analizador.error("El informe debe ser un .json dentro de docs/.")
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return 0 if all(item["correcto"] for item in informe["comprobaciones"]) else 1


if __name__ == "__main__":
    sys.exit(main())

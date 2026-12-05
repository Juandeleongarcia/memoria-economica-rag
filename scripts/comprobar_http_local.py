"""Arranca Uvicorn temporalmente y comprueba salud HTTP real en localhost.

No lee .env, no carga el RAG y no utiliza servicios externos. Detiene el proceso
propio al terminar, incluso si falla la comprobación.
"""

from datetime import datetime, timezone
import json
from pathlib import Path
import socket
import subprocess
import sys
import time

import httpx


RAIZ = Path(__file__).resolve().parents[1]


def comprobar_http_local() -> dict:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as reserva:
        reserva.bind(("127.0.0.1", 0))
        puerto = reserva.getsockname()[1]

    proceso = subprocess.Popen(
        [
            sys.executable, "-B", "-m", "uvicorn",
            "memoria_economica.backend.app:app",
            "--host", "127.0.0.1", "--port", str(puerto),
            "--no-access-log", "--log-level", "error",
        ],
        cwd=RAIZ,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    try:
        limite = time.monotonic() + 20
        with httpx.Client(timeout=1, trust_env=False) as cliente:
            while time.monotonic() < limite:
                if proceso.poll() is not None:
                    raise RuntimeError("Uvicorn terminó antes de responder.")
                try:
                    respuesta = cliente.get(f"http://127.0.0.1:{puerto}/api/salud")
                except httpx.TransportError:
                    time.sleep(0.1)
                    continue
                assert respuesta.status_code == 200
                assert respuesta.json() == {
                    "estado": "ok", "servicio": "memoria-economica",
                    "rag_disponible": False,
                }
                return {
                    "fecha_utc": datetime.now(timezone.utc).isoformat(),
                    "correcto": True,
                    "prueba": "uvicorn_http_local",
                    "host": "127.0.0.1",
                    "ruta": "/api/salud",
                    "http_status": respuesta.status_code,
                    "respuesta": respuesta.json(),
                    "limite": "Solo salud HTTP; no valida frontend, Groq real ni RAG.",
                }
        raise TimeoutError("Uvicorn no respondió en el plazo de 20 segundos.")
    finally:
        proceso.terminate()
        try:
            proceso.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proceso.kill()
            proceso.wait(timeout=5)


if __name__ == "__main__":
    print(json.dumps(comprobar_http_local(), ensure_ascii=False, indent=2))

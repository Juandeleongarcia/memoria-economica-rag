"""Adquisición previa del corpus. Nunca se importa desde el backend conversacional."""
from __future__ import annotations

import hashlib
import gzip
import json
import re
import ssl
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from zipfile import ZipFile

import httpx
import truststore

from .validacion import ArchivoInvalido, texto_bytes, validar

RAIZ = Path(__file__).resolve().parents[4]
MAX_BYTES = 100 * 1024**2  # Salvaguarda de transporte; no limita el número de documentos.


def ahora() -> str:
    return datetime.now(timezone.utc).isoformat()


def huella(ruta: Path) -> str:
    digest = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(1024**2), b""):
            digest.update(bloque)
    return digest.hexdigest()


def guardar_json(ruta: Path, objeto: object) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_suffix(ruta.suffix + ".tmp")
    temporal.write_text(json.dumps(objeto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    temporal.replace(ruta)


def ruta_segura(base: Path, relativa: str) -> Path:
    destino = (base / relativa).resolve()
    if not destino.is_relative_to(base.resolve()):
        raise ValueError("Ruta fuera del directorio autorizado")
    return destino


class TextoPrincipal(HTMLParser):
    """Extrae un bloque semántico sin scripts; conserva párrafos, no resume."""

    def __init__(self, etiqueta: str):
        super().__init__(convert_charrefs=True)
        self.etiqueta,_,self.identificador = etiqueta.partition('#')
        self.pila: list[str] = []
        self.inicio: int | None = None
        self.omitidos = 0
        self.partes: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in {"meta", "link", "img", "input", "hr", "source", "wbr", "br"}:
            if tag == "br" and self.inicio is not None:
                self.partes.append("\n")
            return
        self.pila.append(tag)
        if self.inicio is None and tag == self.etiqueta and (not self.identificador or dict(attrs).get('id')==self.identificador):
            self.inicio = len(self.pila)
        if self.inicio is not None:
            if tag in {"script", "style", "nav", "noscript"}:
                self.omitidos += 1
            if not self.omitidos and tag in {"p", "div", "h1", "h2", "h3", "li", "tr"}:
                self.partes.append("\n")

    def handle_endtag(self, tag):
        if tag not in self.pila:
            return
        if self.inicio is not None:
            if tag in {"script", "style", "nav", "noscript"} and self.omitidos:
                self.omitidos -= 1
            if not self.omitidos and tag in {"p", "div", "li", "tr", "h1", "h2", "h3"}:
                self.partes.append("\n")
            if len(self.pila) == self.inicio and tag == self.etiqueta:
                self.inicio = None
        pos = len(self.pila) - 1 - self.pila[::-1].index(tag)
        self.pila = self.pila[:pos]

    def handle_data(self, data):
        if self.inicio is not None and not self.omitidos:
            self.partes.append(data)

    def texto(self) -> str:
        lineas = [re.sub(r"\s+", " ", x).strip() for x in "".join(self.partes).splitlines()]
        return "\n".join(x for x in lineas if x) + "\n"


def extraer_txt(html: str, etiqueta: str) -> str:
    parser = TextoPrincipal(etiqueta)
    parser.feed(html)
    texto = parser.texto()
    if len(texto) < 1000 or not re.search(r"[.!?]", texto):
        raise ArchivoInvalido("Bloque documental ausente o demasiado breve")
    return texto


def validar_catalogo(catalogo: dict) -> None:
    vistos = set()
    urls = set()
    for fuente in catalogo["fuentes"]:
        if fuente["id"] in vistos or fuente["url"] in urls:
            raise ValueError("Identificador o URL duplicados")
        vistos.add(fuente["id"])
        urls.add(fuente["url"])
        url = httpx.URL(fuente["url"])
        if url.scheme != "https" or url.username or url.password:
            raise ValueError("Solo HTTPS público sin credenciales")
        if not re.fullmatch(r"[a-z0-9_-]+", fuente["id"]):
            raise ValueError("Identificador de fuente inválido")
        if any(c in fuente["archivo"] for c in ("/", "\\", ":")) or fuente["archivo"] in {".", ".."}:
            raise ValueError("Nombre de archivo inseguro")
        licencia = catalogo["licencias"][fuente["licencia_id"]]
        if not licencia["url"] or not fuente["institucion"]:
            raise ValueError("Procedencia incompleta")


def registro_archivo(ruta: Path, formato: str, validacion: dict, papel: str,
                     padre: str | None = None) -> dict:
    return {"ruta_local": ruta.relative_to(RAIZ).as_posix(), "formato": formato,
            "bytes": ruta.stat().st_size, "sha256": huella(ruta),
            "papel": papel, "derivado_de_sha256": padre, "validacion": validacion}


def derivados(fuente: dict, original: Path) -> list[dict]:
    salida = []
    if fuente["formato"] == "RAR":
        permitidos=validar(original,"RAR")["miembros"]
        for nombre in fuente.get("miembros_extraer",[]):
            if nombre not in permitidos or not nombre.lower().endswith('.dta'):
                raise ArchivoInvalido("Miembro RAR no aprobado; nunca se ejecuta código del archivo")
            r=subprocess.run(['tar','-xOf',str(original),nombre],capture_output=True,timeout=90)
            if r.returncode or len(r.stdout)>256*1024**2:
                raise ArchivoInvalido("Miembro RAR corrupto o fuera de límite")
            destino=ruta_segura(original.parent/'extraidos',nombre)
            destino.parent.mkdir(parents=True,exist_ok=True);destino.write_bytes(r.stdout)
            salida.append(registro_archivo(destino,"DTA",validar(destino,"DTA"),"miembro_original_extraido",huella(original)))
    if fuente["formato"] == "GZ":
        destino = original.with_suffix("")
        with gzip.open(original,"rb") as f:
            destino.write_bytes(f.read(256*1024**2))
        salida.append(registro_archivo(destino,"CSV",validar(destino,"CSV"),
                      "miembro_original_extraido",huella(original)))
    if fuente["formato"] == "ZIP":
        carpeta = original.parent / "extraidos"
        carpeta.mkdir(exist_ok=True)
        with ZipFile(original) as z:
            for entry in z.infolist():
                extension=Path(entry.filename).suffix.lower()
                if entry.is_dir() or extension not in {'.csv','.xls','.xlsx'}:
                    continue
                destino = ruta_segura(carpeta, entry.filename)
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_bytes(z.read(entry))
                formato=extension[1:].upper()
                salida.append(registro_archivo(destino, formato, validar(destino, formato),
                              "miembro_original_extraido", huella(original)))
    if fuente.get("extraer_txt"):
        texto = extraer_txt(texto_bytes(original.read_bytes()), fuente["extraer_txt"])
        for termino in fuente.get("terminos_control", []):
            if termino.casefold() not in texto.casefold():
                raise ArchivoInvalido("Texto sin término de control documental")
        destino = ruta_segura(RAIZ / "data/processed/textos", fuente["id"] + ".txt")
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8")
        salida.append(registro_archivo(destino, "TXT", validar(destino, "TXT"),
                      "texto_extraido_html_sin_resumen", huella(original)))
    return salida


def adquirir(fuente: dict, catalogo: dict, anterior: dict | None,
             client: httpx.Client, actualizar: bool = False) -> dict:
    """Caché verificable, versiones inmutables y errores sin cabeceras/credenciales."""
    if anterior and anterior.get("estado") == "descargada" and not actualizar:
        claves_contenido = ("url", "formato", "perfil", "archivo", "extraer_txt", "terminos_control", "miembros_extraer")
        if all(anterior["contrato"].get(k) == fuente.get(k) for k in claves_contenido):
            archivos = anterior["archivos"]
            if all(ruta_segura(RAIZ, x["ruta_local"]).is_file() and
                   huella(ruta_segura(RAIZ, x["ruta_local"])) == x["sha256"] for x in archivos):
                return {**anterior, **fuente, "contrato": fuente,
                        "licencia": catalogo["licencias"][fuente["licencia_id"]],
                        "resultado_ejecucion": "cache_verificada", "verificado_utc": ahora()}
    registro = {**fuente, "contrato": fuente, "url_original": fuente["url"],
                "licencia": catalogo["licencias"][fuente["licencia_id"]],
                "publicar_datos_github": False, "archivos": [], "intento_utc": ahora()}
    carpeta = ruta_segura(RAIZ / "data/raw", f"{fuente['institucion_id']}/{fuente['tipo']}/{fuente['id']}")
    carpeta.mkdir(parents=True, exist_ok=True)
    temporal = carpeta / "descarga.part"
    for intento in range(3):
        try:
            inicio = time.perf_counter()
            with client.stream("GET", fuente["url"]) as response:
                registro.update(url_resuelta=str(response.url),
                                tipo_http=response.headers.get("content-type", "").split(";")[0])
                # No reintentar restricciones, rutas ausentes ni errores de cliente.
                response.raise_for_status()
                if response.headers.get("content-length") and int(response.headers["content-length"])>MAX_BYTES:
                    raise ArchivoInvalido("Tamaño declarado supera límite: no se descarga el archivo")
                tipo = response.headers.get("content-type", "").split(";")[0]
                if fuente["formato"] not in {"HTML"} and tipo == "text/html":
                    raise ArchivoInvalido("Respuesta HTML inesperada; no se guarda como datos")
                recibidos = 0
                with temporal.open("wb") as f:
                    for bloque in response.iter_bytes(65536):
                        recibidos += len(bloque)
                        if recibidos > MAX_BYTES:
                            raise ArchivoInvalido("Descarga supera límite de transporte")
                        f.write(bloque)
                if response.headers.get("content-length") and not response.headers.get("content-encoding"):
                    if recibidos != int(response.headers["content-length"]):
                        raise ArchivoInvalido("Descarga incompleta")
                registro.update(url_resuelta=str(response.url), tipo_http=tipo,
                                etag=response.headers.get("etag"),
                                ultima_modificacion_http=response.headers.get("last-modified"))
            resultado = validar(temporal, fuente["formato"], fuente.get("perfil", ""))
            if fuente.get("extraer_txt"):
                txt = extraer_txt(texto_bytes(temporal.read_bytes()), fuente["extraer_txt"])
                if any(t.casefold() not in txt.casefold() for t in fuente.get("terminos_control", [])):
                    raise ArchivoInvalido("Página sin contenido documental esperado")
            destino = carpeta / huella(temporal)[:16] / fuente["archivo"]
            destino.parent.mkdir(parents=True, exist_ok=True)
            if destino.exists():
                if huella(destino) != huella(temporal):
                    raise ArchivoInvalido("Conflicto de huellas; no se sobrescribe original")
                temporal.unlink()
            else:
                temporal.replace(destino)
            registro["archivos"] = [registro_archivo(destino, fuente["formato"], resultado, "original_descargado")]
            registro["archivos"].extend(derivados(fuente, destino))
            registro.update(estado="descargada", resultado_ejecucion="descarga_validada",
                            fecha_descarga_utc=ahora(), segundos=round(time.perf_counter() - inicio, 3))
            return registro
        except (httpx.HTTPError, ArchivoInvalido, OSError, ValueError) as error:
            temporal.unlink(missing_ok=True)
            status = error.response.status_code if isinstance(error, httpx.HTTPStatusError) else None
            registro.update(estado="fallida", tipo_error=type(error).__name__, estado_http=status,
                            motivo=str(error) if isinstance(error, ArchivoInvalido) else "Fallo HTTP/TLS/conexión; revisar origen sin eludir restricciones")
            transitorio = isinstance(error, (httpx.TimeoutException, httpx.NetworkError)) or status in {500, 502, 503, 504}
            if status == 429:
                registro["motivo"] = "Cuota de origen: detener y reintentar en otra ejecución"
            if not transitorio or intento == 2:
                if anterior and anterior.get("estado") == "descargada" and all(
                    ruta_segura(RAIZ, a["ruta_local"]).is_file() and
                    huella(ruta_segura(RAIZ, a["ruta_local"])) == a["sha256"]
                    for a in anterior["archivos"]
                ):
                    return {**anterior, "resultado_ejecucion": "actualizacion_fallida_original_conservado",
                            "ultimo_error": {k: registro[k] for k in ("intento_utc", "tipo_error", "estado_http", "motivo")}}
                return registro
            time.sleep(2**intento)
    raise RuntimeError("Estado de descarga inesperado")


def cliente_publico() -> httpx.Client:
    return httpx.Client(timeout=httpx.Timeout(90, connect=20), follow_redirects=True,
                        verify=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT),
                        headers={"User-Agent": "MemoriaEconomicaUAX/0.2 (adquisicion academica; sin LLM)",
                                 "Accept-Encoding": "identity"})


def adquirir_aislado(fuente: dict, licencias: dict, anterior: dict | None, actualizar: bool) -> dict:
    """Proceso aislado: parsers y registros PDF no comparten estado entre descargas."""
    with cliente_publico() as client:
        return adquirir(fuente, {"licencias": licencias}, anterior, client, actualizar)


def ejecutar(catalogo_path: Path, ids: set[str] | None = None, actualizar: bool = False,
             procesos: int = 1, lote: str | None = None) -> dict:
    catalogo = json.loads(catalogo_path.read_text(encoding="utf-8"))
    validar_catalogo(catalogo)
    manifiesto_path = RAIZ / "data/manifests/fuentes.json"
    anterior = json.loads(manifiesto_path.read_text(encoding="utf-8")) if manifiesto_path.exists() else {}
    registros = {r["id"]: r for r in anterior.get("fuentes", [])}
    ids_catalogo = {f["id"] for f in catalogo["fuentes"]}
    retiradas = anterior.get("retiradas_del_catalogo", []) + [
        r for r in registros.values() if r["id"] not in ids_catalogo]
    registros = {k: v for k, v in registros.items() if k in ids_catalogo}
    if procesos not in {1, 2, 3}:
        raise ValueError("Usar de uno a tres procesos; no saturar fuentes ni memoria")
    seleccion = [f for f in catalogo["fuentes"] if (ids is None or f["id"] in ids)
                 and (lote is None or f.get("lote") == lote)]
    if ids and ids - {f["id"] for f in seleccion}:
        raise ValueError("Identificador no incluido en el catálogo")
    def registrar(fuente, registro):
        previo = registros.get(fuente["id"])
        if previo and registro.get("resultado_ejecucion") != "cache_verificada":
            registro["historial_intentos"] = previo.get("historial_intentos", []) + [{
                k: previo.get(k) for k in ("url_original", "intento_utc", "estado", "tipo_error", "estado_http", "motivo")}]
        registros[fuente["id"]] = registro
        informe = {"version": 2, "generado_utc": ahora(), "fase": "adquisicion_previa_sin_RAG",
                   "catalogo_sha256": huella(catalogo_path), "fuentes": sorted(registros.values(), key=lambda r: r["id"]),
                   "retiradas_del_catalogo": retiradas}
        guardar_json(manifiesto_path, informe)
        print(f"{fuente['id']}: {registro['estado']} ({registro.get('resultado_ejecucion', registro.get('tipo_error'))})", flush=True)
        return informe
    if procesos == 1:
        with cliente_publico() as client:
            for fuente in seleccion:
                registrar(fuente, adquirir(fuente, catalogo, registros.get(fuente["id"]), client, actualizar))
                time.sleep(0.5)
    else:
        # Lotes pequeños con checkpoint por recurso; los originales ya válidos no se descargan otra vez.
        with ProcessPoolExecutor(max_workers=procesos) as pool:
            pendientes = {}
            for fuente in seleccion:
                fut = pool.submit(adquirir_aislado, fuente, catalogo["licencias"], registros.get(fuente["id"]), actualizar)
                pendientes[fut] = fuente
                time.sleep(0.5)
            for fut in as_completed(pendientes):
                fuente = pendientes[fut]
                try:
                    registro = fut.result()
                except Exception as error:
                    registro = {**fuente, "contrato": fuente, "url_original": fuente["url"],
                                "licencia": catalogo["licencias"][fuente["licencia_id"]],
                                "publicar_datos_github": False, "archivos": [], "estado": "fallida",
                                "tipo_error": type(error).__name__, "intento_utc": ahora(),
                                "motivo": "Error del procesador aislado; revisar formato local, sin volcar datos privados"}
                registrar(fuente, registro)
    return {"fuentes": sorted(registros.values(), key=lambda r: r["id"])}

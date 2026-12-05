"""Validación de originales públicos; no imputa ni normaliza observaciones."""
from __future__ import annotations

import csv
import io
import json
import logging
import math
import re
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from pypdf import PdfReader
from pypdf.errors import LimitReachedError, PdfReadError


class ArchivoInvalido(ValueError):
    """El contenido no coincide con el contrato declarado."""


def texto_bytes(datos: bytes) -> str:
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return datos.decode(encoding)
        except UnicodeDecodeError:
            pass
    raise ArchivoInvalido("Codificación textual no admitida")


def validar(ruta: Path, formato: str, perfil: str = "") -> dict:
    try:
        return _validar(ruta, formato, perfil)
    except (BadZipFile, InvalidFileException, PdfReadError, LimitReachedError, csv.Error) as error:
        raise ArchivoInvalido("Estructura corrupta o incompleta") from error


def _validar(ruta: Path, formato: str, perfil: str = "") -> dict:
    """Comprueba estructura y contenido útil sin confundir HTML con CSV/PDF."""
    datos = ruta.read_bytes()
    if not datos:
        raise ArchivoInvalido("Archivo vacío")
    if formato in {"CSV", "TXT", "JSON"}:
        texto = texto_bytes(datos)
        if re.search(r"<(?:!doctype\s+html|html|head|body)\b", texto[:1000], re.I):
            raise ArchivoInvalido("Se recibió HTML en lugar del formato solicitado")
    if formato == "PDF":
        if not datos.startswith(b"%PDF-"):
            raise ArchivoInvalido("Cabecera PDF ausente")
        reader = PdfReader(io.BytesIO(datos))
        if reader.is_encrypted:
            raise ArchivoInvalido("PDF cifrado: requiere revisión manual")
        # Los avisos de fuentes se resumen como metadatos, sin inundar la consola.
        avisos: list[str] = []
        class RegistroAvisos(logging.Handler):
            def emit(self, record):
                mensaje = record.getMessage()[:160]
                if mensaje not in avisos:
                    avisos.append(mensaje)
        logger = logging.getLogger("pypdf")
        handler = RegistroAvisos()
        handlers_anteriores, propagaba = logger.handlers[:], logger.propagate
        logger.handlers, logger.propagate = [handler], False
        errores_paginas = []
        try:
            textos = []
            for i, pagina in enumerate(reader.pages, start=1):
                try:
                    textos.append(pagina.extract_text() or "")
                except (PdfReadError, LimitReachedError, NotImplementedError) as error:
                    # Se mantienen los límites de seguridad del parser y el PDF original.
                    textos.append("")
                    errores_paginas.append({"pagina": i, "tipo": type(error).__name__})
        finally:
            logger.handlers, logger.propagate = handlers_anteriores, propagaba
        caracteres = sum(map(len, textos))
        if caracteres < 300:
            raise ArchivoInvalido("PDF sin texto útil; posible necesidad de OCR")
        return {"paginas": len(reader.pages), "caracteres_extraibles": caracteres,
                "paginas_sin_texto": sum(len(t.strip()) < 50 for t in textos),
                "paginas_error_extraccion": errores_paginas,
                "avisos_extraccion": avisos,
                "limite": "Texto extraíble no garantiza orden de lectura, tablas correctas ni ausencia de páginas escaneadas"}
    if formato == "XLSX":
        with ZipFile(ruta) as z:
            if sum(x.file_size for x in z.infolist()) > 256 * 1024**2:
                raise ArchivoInvalido("Libro descomprimido demasiado grande")
        book = load_workbook(io.BytesIO(datos), read_only=True, data_only=True)
        try:
            hojas = {s.title: {"filas": s.max_row, "columnas": s.max_column}
                     for s in book.worksheets}
            if not any((v["filas"] or 0) > 2 for v in hojas.values()):
                raise ArchivoInvalido("Libro sin registros")
            return {"hojas": hojas}
        finally:
            book.close()
    if formato == "ZIP":
        with ZipFile(ruta) as z:
            if len(z.infolist()) > 100 or sum(x.file_size for x in z.infolist()) > 256 * 1024**2:
                raise ArchivoInvalido("Archivo comprimido fuera de límites")
            if z.testzip() is not None:
                raise ArchivoInvalido("ZIP truncado o CRC incorrecto")
            for entry in z.infolist():
                nombre = entry.filename.replace("\\", "/")
                if nombre.startswith("/") or ".." in nombre.split("/") or ":" in nombre:
                    raise ArchivoInvalido("Ruta insegura dentro del ZIP")
                if entry.flag_bits & 1:
                    raise ArchivoInvalido("ZIP cifrado")
            if perfil == "banco_mundial_zip" and not any(
                x.filename.startswith("API_") and x.filename.endswith(".csv") for x in z.infolist()
            ):
                raise ArchivoInvalido("ZIP sin tabla de indicadores del Banco Mundial")
            return {"miembros": z.namelist()}
    if formato == "CSV":
        delimiter = ";" if texto.splitlines()[0].count(";") > texto.splitlines()[0].count(",") else ","
        filas = list(csv.reader(io.StringIO(texto), delimiter=delimiter))
        if len(filas) < 2 or max(map(len, filas)) < 2:
            raise ArchivoInvalido("CSV sin tabla útil")
        if perfil == "fred" and (filas[0][0] != "observation_date" or len(filas[0]) != 2):
            raise ArchivoInvalido("Contrato de FRED inesperado")
        if perfil == "ocde" and not {"REF_AREA", "TIME_PERIOD", "OBS_VALUE"}.issubset(filas[0]):
            raise ArchivoInvalido("Contrato SDMX CSV inesperado")
        return {"filas_fisicas": len(filas), "columnas_maximas": max(map(len, filas)), "separador": delimiter}
    if formato == "JSON":
        obj = json.loads(texto)
        if not isinstance(obj, (dict, list)) or not obj:
            raise ArchivoInvalido("JSON sin contenido")
        if perfil == "imf_serie":
            paises_validos = [p for p in obj.get("values", {}).values() if isinstance(p, dict)]
            if not any(isinstance(obs, dict) and any(
                isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
                for v in obs.values()) for p in paises_validos for obs in p.values()):
                raise ArchivoInvalido("FMI sin observaciones numéricas válidas")
        if perfil == "eurostat" and (obj.get("class") != "dataset" or not obj.get("value")):
            raise ArchivoInvalido("Eurostat sin observaciones")
        return {"claves": list(obj) if isinstance(obj, dict) else [], "registros_raiz": len(obj)}
    if formato == "TXT":
        if len(texto.strip()) < 300 or "\0" in texto:
            raise ArchivoInvalido("TXT sin texto útil")
        return {"caracteres": len(texto), "lineas": len(texto.splitlines())}
    if formato == "HTML":
        texto = texto_bytes(datos)
        if not re.search(r"<(?:html|!doctype)", texto, re.I):
            raise ArchivoInvalido("HTML inválido")
        if re.search(r"<title[^>]*>\s*(?:Access denied|Just a moment|Error|Content Not Found)", texto, re.I):
            raise ArchivoInvalido("Página de restricción o error; no se elude")
        return {"caracteres_html": len(texto)}
    raise ArchivoInvalido("Formato no admitido")

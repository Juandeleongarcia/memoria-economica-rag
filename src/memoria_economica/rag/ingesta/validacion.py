"""Validación de originales públicos; no imputa ni normaliza observaciones."""
from __future__ import annotations

import csv
import io
import gzip
import hashlib
import heapq
import json
import logging
import math
import re
import subprocess
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from pypdf import PdfReader
from pypdf.constants import UserAccessPermissions
from pypdf.errors import FileNotDecryptedError, LimitReachedError, PdfReadError


class ArchivoInvalido(ValueError):
    """El contenido no coincide con el contrato declarado."""


def caracterizar_texto(texto: str) -> dict:
    """Huellas de auditoría documental, sin embeddings ni recuperación RAG."""
    palabras = re.findall(r"\w+", texto.casefold())
    normalizado = " ".join(palabras)
    terminos = ("econom", "monetar", "fiscal", "inflation", "inflación", "debt", "deuda",
                "trade", "comercio", "growth", "crecimiento", "employment", "desempleo",
                "bank", "banc", "wage", "salario", "poverty", "pobreza", "inequal", "desigual",
                "productiv", "investment", "inversión", "energy", "energía", "crisis")
    encontrados = [t for t in terminos if t in normalizado]
    # Bottom-k de shingles de 8 palabras; solo para proponer revisión de similitud.
    muestras = (int.from_bytes(hashlib.blake2b(" ".join(palabras[i:i+8]).encode(), digest_size=8).digest(), "big")
                for i in range(max(0,len(palabras)-7)))
    sketch = heapq.nsmallest(128, set(muestras))
    return {"palabras": len(palabras), "sha256_texto_normalizado": hashlib.sha256(normalizado.encode()).hexdigest(),
            "sketch_shingles8": [f"{v:016x}" for v in sketch], "terminos_economicos_detectados": encontrados,
            "relevancia_lexica": len(encontrados)>=3,
            "nota_relevancia": "Indicio lexical, no verificación factual ni sustituto de selección editorial"}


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
        apertura_publica = False
        if reader.is_encrypted:
            # Algunos editores cifran documentos que abren sin contraseña y
            # autorizan copiar. No se prueban claves ni se ignoran permisos.
            permisos = reader.user_access_permissions
            if permisos is None or not permisos & UserAccessPermissions.EXTRACT or getattr(reader,'are_permissions_valid',None) is False:
                raise ArchivoInvalido("PDF cifrado sin permiso de copia verificable: revisión manual")
            try:
                len(reader.pages)  # Solo si el lector ya puede abrirlo sin clave.
            except FileNotDecryptedError as error:
                raise ArchivoInvalido("PDF requiere contraseña: no se descifra") from error
            apertura_publica = True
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
        caracterizacion = caracterizar_texto("\n".join(textos))
        return {"paginas": len(reader.pages), "caracteres_extraibles": caracteres,
                "pdf_cifrado_apertura_publica_copia_permitida": apertura_publica,
                "paginas_sin_texto": sum(len(t.strip()) < 50 for t in textos),
                "caracteres_por_pagina": [len(t.strip()) for t in textos],
                "paginas_texto_aprovechable": sum(len(t.strip())>=150 for t in textos),
                "requiere_ocr": caracteres<300 or sum(len(t.strip())>=150 for t in textos)<len(textos)*0.25,
                "texto_util": caracteres>=300,
                "paginas_error_extraccion": errores_paginas,
                "avisos_extraccion": avisos,
                "contenido": caracterizacion,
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
    if formato == 'XLS':
        import xlrd
        book=xlrd.open_workbook(file_contents=datos,on_demand=True)
        try:
            hojas={s.name:{'filas':s.nrows,'columnas':s.ncols} for s in book.sheets()}
            if not any(s['filas']>2 for s in hojas.values()):raise ArchivoInvalido('XLS sin datos')
            return {'hojas':hojas,'lector':'xlrd'}
        finally:book.release_resources()
    if formato == "DTA":
        import pandas as pd
        frame=pd.read_stata(ruta,convert_categoricals=False)
        if frame.empty:
            raise ArchivoInvalido("Stata sin registros")
        return {"filas":len(frame),"columnas":list(frame.columns)}
    if formato == "RAR":
        if not datos.startswith(b"Rar!"):
            raise ArchivoInvalido("Cabecera RAR ausente")
        r=subprocess.run(['tar','-tf',str(ruta)],capture_output=True,timeout=60)
        if r.returncode:
            raise ArchivoInvalido("Se requiere bsdtar con soporte RAR; no se instala automáticamente")
        miembros=[x.strip() for x in r.stdout.decode('utf-8').splitlines() if x.strip()]
        if len(miembros)>100:
            raise ArchivoInvalido("RAR fuera de límite de miembros")
        for n in miembros:
            if n.startswith(('/', '\\')) or '..' in n.replace('\\','/').split('/') or ':' in n:
                raise ArchivoInvalido("Nombre RAR inseguro")
        return {"miembros":miembros,"lector":"bsdtar local; solo se extraen a stdout miembros aprobados"}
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
        lector = csv.reader(io.StringIO(texto), delimiter=delimiter)
        cabecera = next(lector, [])
        cantidad, columnas = 1, len(cabecera)
        for fila in lector:
            cantidad += 1
            columnas = max(columnas,len(fila))
        if cantidad < 2 or columnas < (1 if perfil=='csv_lista' else 2):
            raise ArchivoInvalido("CSV sin tabla útil")
        if perfil == "fred" and (cabecera[0] != "observation_date" or len(cabecera) != 2):
            raise ArchivoInvalido("Contrato de FRED inesperado")
        if perfil == "ocde" and not {"REF_AREA", "TIME_PERIOD", "OBS_VALUE"}.issubset(cabecera):
            raise ArchivoInvalido("Contrato SDMX CSV inesperado")
        if perfil == "gmd" and not {"countryname","ISO3","year","nGDP","rGDP"}.issubset(cabecera):
            raise ArchivoInvalido("Contrato GMD inesperado")
        contratos={"wid":{"country","variable","percentile","year","value"},
                   "owid":{"Entity","Year"},
                   "ilostat":{"ref_area","indicator","time","obs_value"},
                   "ecb_csv":{"TIME_PERIOD","OBS_VALUE"}}
        if perfil in contratos and not contratos[perfil].issubset(cabecera):
            raise ArchivoInvalido("Contrato de columnas inesperado para la fuente")
        return {"filas_fisicas": cantidad, "columnas_maximas": columnas, "separador": delimiter}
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
        return {"caracteres": len(texto), "lineas": len(texto.splitlines()), "contenido": caracterizar_texto(texto)}
    if formato == "GZ":
        with gzip.open(ruta,"rb") as f:
            contenido=f.read(256*1024**2+1)
        if len(contenido)>256*1024**2:
            raise ArchivoInvalido("GZIP excede límite descomprimido")
        texto_bytes(contenido)
        return {"bytes_descomprimidos":len(contenido),"sha256_descomprimido":hashlib.sha256(contenido).hexdigest()}
    if formato == "HTML":
        texto = texto_bytes(datos)
        if not re.search(r"<(?:html|!doctype)", texto, re.I):
            raise ArchivoInvalido("HTML inválido")
        if re.search(r"<title[^>]*>\s*(?:Access denied|Just a moment|Error|Content Not Found)", texto, re.I):
            raise ArchivoInvalido("Página de restricción o error; no se elude")
        return {"caracteres_html": len(texto)}
    raise ArchivoInvalido("Formato no admitido")

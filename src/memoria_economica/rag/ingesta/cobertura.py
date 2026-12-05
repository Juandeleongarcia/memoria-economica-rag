"""Inspección reproducible de cobertura; no importa datos a SQLite ni crea índices."""
from __future__ import annotations

import csv
import io
import json
import math
from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from openpyxl import load_workbook

from .adquisicion import RAIZ, ahora, guardar_json, huella, ruta_segura
from .validacion import texto_bytes, validar
from .series_ampliadas import seleccionar, filas_csv, NOTAS


def numero(valor) -> bool:
    if valor is None or isinstance(valor, bool):
        return False
    try:
        return Decimal(str(valor)).is_finite()
    except InvalidOperation:
        return False


def contar_celdas(registros, indicador_ids: list[str], tipos: dict[str, str]) -> dict:
    """Cada entrada es (territorio, año, indicador, valor), sin ceros imputados."""
    territorios, anios, indicadores, claves = set(), set(), set(), set()
    conteo, duplicadas, anteriores, posteriores = 0, 0, 0, 0
    por_indicador = {}
    for registro in registros:
        territorio, anio, indicador, valor = registro[:4]
        if anio < 1900 or not numero(valor):
            continue
        clave = (territorio, registro[4] if len(registro) > 4 else anio, indicador)
        if clave in claves:
            duplicadas += 1
        claves.add(clave)
        territorios.add(territorio)
        anios.add(anio)
        indicadores.add(indicador)
        conteo += 1
        anteriores += int(anio < 1960)
        posteriores += int(anio > datetime.now().year)
        detalle = por_indicador.setdefault(indicador, {"celdas_no_nulas": 0, "desde": anio, "hasta": anio})
        detalle["celdas_no_nulas"] += 1
        detalle["desde"], detalle["hasta"] = min(anio, detalle["desde"]), max(anio, detalle["hasta"])
    return {"celdas_numericas_no_nulas": conteo, "duplicadas_clave_original": duplicadas,
            "antes_1960": anteriores, "despues_anio_actual": posteriores,
            "anios_distintos": len(anios), "desde": min(anios) if anios else None,
            "hasta": max(anios) if anios else None, "territorios": len(territorios),
            "codigos_territorios": sorted(territorios),
            "paises_o_economias_catalogo_bm": sum(tipos.get(t) == "economia" for t in territorios),
            "agregados_catalogo_bm": sum(tipos.get(t) == "agregado" for t in territorios),
            "otros_codigos_o_historicos": sorted(t for t in territorios if t not in tipos),
            "indicadores_con_datos": len(indicadores), "codigos_indicadores": sorted(indicadores),
            "por_indicador": por_indicador,
            "indicadores_catalogados": indicador_ids}


def registros_wb(ruta: Path):
    filas = list(csv.reader(io.StringIO(texto_bytes(ruta.read_bytes()))))
    pos = next(i for i, fila in enumerate(filas) if len(fila) > 3 and fila[1] == "Country Code")
    cabecera = filas[pos]
    columnas = [(i, int(c)) for i, c in enumerate(cabecera) if c.isdigit()]
    for fila in filas[pos + 1:]:
        if len(fila) < 4:
            continue
        for i, anio in columnas:
            if i < len(fila):
                yield fila[1], anio, fila[3], fila[i]


def registros_libro(ruta: Path, mpd: bool):
    libro = load_workbook(ruta, read_only=True, data_only=True)
    try:
        hoja = libro["Full data"] if mpd else libro["Sheet1"]
        filas = hoja.iter_rows(values_only=True)
        cabecera = next(filas)
        indices = {n: i for i, n in enumerate(cabecera)}
        if mpd:
            variables = ["gdppc", "pop"]
            territorio = "countrycode"
        else:
            # Cuenta variables originales, no afirma que todas sean indicadores macroeconómicos.
            variables = [n for n in cabecera if n not in {"year", "country", "iso", "ifs", "peg_type", "peg_base"}]
            territorio = "iso"
        for fila in filas:
            anio = fila[indices["year"]]
            if not isinstance(anio, (int, float)):
                continue
            for variable in variables:
                yield str(fila[indices[territorio]]), int(anio), variable, fila[indices[variable]]
    finally:
        libro.close()


def inspeccionar_serie(fuente: dict, tipos: dict, territorios: set[str] | None = None) -> dict | None:
    original = ruta_segura(RAIZ, fuente["archivos"][0]["ruta_local"])
    id = fuente["id"]
    if fuente.get("perfil") == "banco_mundial_zip":
        archivo = next(a for a in fuente["archivos"] if a["formato"] == "CSV" and Path(a["ruta_local"]).name.startswith("API_"))
        registros = registros_wb(ruta_segura(RAIZ, archivo["ruta_local"]))
    elif id in {"mpd_2023", "jst_r6"}:
        registros = registros_libro(original, id == "mpd_2023")
    elif fuente.get("perfil") == "imf_serie":
        obj = json.loads(original.read_text(encoding="utf-8"))
        registros = ((territorio, int(anio), indicador, valor)
                     for indicador, paises in obj["values"].items() if isinstance(paises, dict)
                     for territorio, valores in paises.items() if isinstance(valores, dict)
                     for anio, valor in valores.items())
    elif fuente.get("perfil") == "eurostat":
        obj = json.loads(original.read_text(encoding="utf-8"))
        dimensiones = obj["id"]
        sizes = obj["size"]
        codigos = {}
        for dim in ("geo", "time"):
            indices = obj["dimension"][dim]["category"]["index"]
            codigos[dim] = {i: k for k, i in indices.items()} if isinstance(indices, dict) else dict(enumerate(indices))
        valores = obj["value"]
        pares = valores.items() if isinstance(valores, dict) else enumerate(valores)
        registros_lista = []
        for offset, valor in pares:
            def posicion(dim):
                p = dimensiones.index(dim)
                return (int(offset) // math.prod(sizes[p+1:])) % sizes[p]
            periodo = codigos["time"][posicion("time")]
            registros_lista.append((codigos["geo"][posicion("geo")], int(periodo[:4]), id, valor))
        registros = iter(registros_lista)
    elif fuente.get("perfil") == "fred":
        filas = csv.DictReader(io.StringIO(texto_bytes(original.read_bytes())))
        code = fuente["indicadores"][0]
        registros = (("USA", int(fila["observation_date"][:4]), code, fila[code], fila["observation_date"]) for fila in filas)
    elif fuente.get("perfil") == "ocde":
        filas = list(csv.DictReader(io.StringIO(texto_bytes(original.read_bytes()))))
        registros = ((fila["REF_AREA"], int(fila["TIME_PERIOD"][:4]), "CPI", fila["OBS_VALUE"]) for fila in filas)
    elif id == "ine_paro":
        filas = csv.DictReader(io.StringIO(texto_bytes(original.read_bytes())), delimiter=";")
        registros = (("ESP" if fila["Comunidades y Ciudades Autónomas"] == "Total Nacional" else "INE:"+fila["Comunidades y Ciudades Autónomas"],
                      int(fila["Periodo"][:4]), "paro|sexo="+fila["Sexo"]+"|edad="+fila["Edad"],
                      fila["Total"].replace(",", "."), fila["Periodo"]) for fila in filas)
    else:
        registros = seleccionar(fuente, RAIZ)
        if registros is None:
            return None
    if territorios is not None:
        registros=(r for r in registros if r[0] in territorios)
    resultado = contar_celdas(registros, fuente["indicadores"], tipos)
    resultado['cuarentena_datos']=fuente.get('control_calidad',{}).get('cuarentena_datos',False)
    if resultado['cuarentena_datos']:
        resultado['motivo_cuarentena']=fuente['control_calidad']['motivo']
    nota = NOTAS.get(fuente.get('perfil')) or NOTAS.get(id)
    if nota:
        resultado['nota_clave'] = nota
    if fuente.get('perfil') == 'gmd':
        flags = Counter()
        for fila in filas_csv(original):
            if int(fila['year']) < 1900:
                continue
            if territorios is not None and fila['ISO3'] not in territorios:
                continue
            for variable in resultado['codigos_indicadores']:
                if numero(fila.get(variable)):
                    flags[str(fila.get('forecast_'+variable,'sin_columna'))] += 1
        resultado['celdas_por_flag_forecast_original'] = dict(flags)
        resultado['advertencia_forecast'] = 'Flags originales sin reinterpretación: mantenerlos en futura carga. El año por sí solo no distingue observación, estimación y previsión.'
    if fuente.get("perfil") == "fred" or id == "ine_paro":
        resultado["nota_clave"] = "La clave conserva fecha/trimestre original; la cobertura temporal se presenta por años. INE distingue estratos sexo/edad, no indicadores conceptuales diferentes. No se agregan tasas."
    if fuente.get("perfil") == "imf_serie":
        resultado["metadatos_indicador"] = {
            code: {k: v for k, v in meta.items() if k in {
                "label", "unit", "source", "dataset", "projection-year", "last-modified"}}
            for code, meta in obj["indicators"].items() if isinstance(meta, dict)}
    resultado["unidad_de_conteo"] = "Celdas originales con valor numérico desde 1900; no observaciones armonizadas ni sumables entre fuentes"
    return resultado


def auditar(revalidar: bool = False) -> dict:
    path = RAIZ / "data/manifests/fuentes.json"
    manifiesto = json.loads(path.read_text(encoding="utf-8"))
    fuentes = [f for f in manifiesto["fuentes"] if f["estado"] == "descargada"]
    tipos = {}
    fwb = next((f for f in fuentes if f["id"] == "wb_territorios"), None)
    if fwb:
        obj = json.loads((RAIZ / fwb["archivos"][0]["ruta_local"]).read_text(encoding="utf-8"))
        if obj[0]["pages"] != 1:
            raise ValueError("Catálogo BM incompleto: faltan páginas")
        tipos = {r["id"]: "agregado" if r["region"]["id"] == "NA" else "economia" for r in obj[1]}
    problemas = []
    archivos = {}
    series = {}
    eventos = {}
    for fuente in fuentes:
        for a in fuente["archivos"]:
            ruta = ruta_segura(RAIZ, a["ruta_local"])
            if not ruta.is_file() or huella(ruta) != a["sha256"]:
                problemas.append({"id": fuente["id"], "archivo": a["ruta_local"], "problema": "ausente_o_hash_distinto"})
                continue
            if revalidar:
                previa=a['validacion']
                a["validacion"] = validar(ruta, a["formato"], fuente.get("perfil", "") if a["papel"] == "original_descargado" else "")
                if a['papel']=='texto_alternativo_revisado':
                    # El hash ya se comprobó. Revalidar bytes no borra el acta de
                    # revisión ni sus localizadores de páginas del PDF original.
                    conservar={'alternativa_revisada','texto_util','requiere_ocr','motor','versiones_motor','paginas','paginas_texto_aprovechable','paginas_sin_texto','caracteres_por_pagina','revision_muestras','advertencia','paginas_excluidas_revision'}
                    a['validacion'].update({k:v for k,v in previa.items() if k in conservar})
            archivos[a["ruta_local"]] = a
        datos = inspeccionar_serie(fuente, tipos)
        if datos:
            series[fuente["id"]] = datos
        for evento in fuente["eventos"]:
            eventos.setdefault(evento, []).append(fuente["id"])
    if revalidar:
        manifiesto["ultima_revalidacion_utc"] = ahora()
        guardar_json(path, manifiesto)
    if problemas:
        raise ValueError("Originales modificados o ausentes: consultar manifiesto; no publicar estadísticas parciales")
    formatos = dict(sorted(Counter(a["formato"] for a in archivos.values()).items()))
    originales = [a for a in archivos.values() if a["papel"] == "original_descargado"]
    pdfs = [a for a in archivos.values() if a["formato"] == "PDF"]
    # Verificación inversa: no ignorar archivos huérfanos o versiones anteriores en disco.
    disco = [p for base in ("data/raw", "data/processed") for p in (RAIZ/base).rglob("*") if p.is_file() and p.name != ".gitkeep"]
    no_activos = [p.relative_to(RAIZ).as_posix() for p in disco if p.relative_to(RAIZ).as_posix() not in archivos]
    por_proveedor = {}
    for fuente in fuentes:
        if fuente["id"] not in series:
            continue
        if series[fuente['id']].get('cuarentena_datos'):
            continue
        grupo = por_proveedor.setdefault(fuente["institucion_id"], {"conjuntos":0,"codigos":set(),"variables":set(),"desde":9999,"hasta":0,"celdas":0})
        s = series[fuente["id"]]
        grupo["conjuntos"] += 1
        grupo["codigos"].update(s["codigos_territorios"])
        grupo["variables"].update(s["codigos_indicadores"])
        if s['desde'] is not None:
            grupo["desde"] = min(grupo["desde"], s["desde"])
            grupo["hasta"] = max(grupo["hasta"], s["hasta"])
        grupo["celdas"] += s["celdas_numericas_no_nulas"]
    for grupo in por_proveedor.values():
        grupo["territorios_o_agregados"] = len(grupo["codigos"])
        grupo["economias_bm"] = sum(tipos.get(c)=="economia" for c in grupo["codigos"])
        grupo["agregados_bm"] = sum(tipos.get(c)=="agregado" for c in grupo["codigos"])
        grupo["variables_originales"] = len(grupo.pop("variables"))
        grupo["codigos"] = sorted(grupo["codigos"])
    informe = {"fecha_utc": ahora(), "manifiesto_sha256": huella(path),
               "fuentes_registradas": len(manifiesto["fuentes"]), "descargadas": len(fuentes),
               "instituciones_con_descargas": sorted({f["institucion"] for f in fuentes}),
               "fallidas": [{"id": f["id"], "http": f.get("estado_http"), "motivo": f.get("motivo")} for f in manifiesto["fuentes"] if f["estado"] != "descargada"],
               "archivos_activos": len(archivos), "por_formato": formatos,
               "bytes_activos": sum(a["bytes"] for a in archivos.values()),
               "originales_http": len(originales),
               "bytes_originales_http": sum(a["bytes"] for a in originales),
               "bytes_fisicos_disco": sum(p.stat().st_size for p in disco),
               "archivos_fuera_manifiesto_activo": no_activos,
               "sha256_distintos": len({a["sha256"] for a in archivos.values()}),
               "paginas_pdf": sum(a["validacion"]["paginas"] for a in pdfs),
               "pdf_con_avisos": [a["ruta_local"] for a in pdfs if a["validacion"].get("avisos_extraccion")],
               "pdf_extraccion_parcial": [{"ruta":a["ruta_local"], "paginas":a["validacion"]["paginas_error_extraccion"]} for a in pdfs if a["validacion"].get("paginas_error_extraccion")],
               "documentos_historicos": sum(f["tipo"] == "documental" for f in fuentes),
               "documentos_metodologicos": sum(f["tipo"] == "documental_metodologica" for f in fuentes),
               "tablas_en_cuarentena": [f['id'] for f in fuentes if f.get('control_calidad',{}).get('cuarentena_datos')],
               "eventos_con_documentos": eventos, "series": series, "resumen_proveedores": por_proveedor,
               "limites": ["Cobertura temática catalogada no equivale a evaluación de recuperación o fidelidad.",
                           "No hay carga SQLite, fragmentación para RAG, embeddings ni índice FAISS real.",
                           "No sumar países, variables ni celdas entre fuentes: existen solapamientos, territorios históricos y definiciones incompatibles.",
                           "La cobertura temporal por fuente no es necesariamente continua por país/indicador.",
                           "Años WEO en horizonte de proyección no son observaciones realizadas; años previos pueden ser estimaciones."]}
    guardar_json(RAIZ/"docs/cobertura_fuentes.json", informe)
    return informe

"""Lectores de cobertura: conservan claves nativas, sin ETL ni armonización."""
from __future__ import annotations

import csv
from pathlib import Path

from openpyxl import load_workbook


def filas_csv(ruta: Path, separador: str = ','):
    with ruta.open(encoding='utf-8-sig', newline='') as flujo:
        yield from csv.DictReader(flujo, delimiter=separador)


def registros_csv(ruta: Path, perfil: str, indicadores: list[str], fuente_id: str = ''):
    for f in filas_csv(ruta, ';' if perfil == 'wid' else ','):
        if perfil == 'gmd':
            for variable, valor in f.items():
                if variable in {'countryname','ISO3','id','year','income_group',
                                'SovDebtCrisis','CurrencyCrisis','BankingCrisis'} or variable.startswith('forecast_'):
                    continue
                yield f['ISO3'], int(f['year']), variable, valor
        elif perfil == 'wid':
            if f['variable'] in indicadores:
                clave = (f['year'],f['percentile'],f.get('age'),f.get('pop'))
                yield f['country'], int(f['year']), f['variable'], f['value'], clave
        elif perfil == 'owid':
            for variable, valor in f.items():
                if variable not in {'Entity','Code','Year'}:
                    yield f['Code'] or 'OWID:'+f['Entity'], int(f['Year']), fuente_id+'|'+variable, valor
        elif perfil == 'ilostat':
            clave = (f['time'],f.get('source'),f.get('sex'),f.get('classif1'),f.get('classif2'))
            yield f['ref_area'], int(f['time'][:4]), f['indicator'], f['obs_value'], clave
        elif perfil == 'ecb_csv':
            variable = f.get('KEY') or '|'.join(f.get(k,'') for k in ('FREQ','CURRENCY','CURRENCY_DENOM'))
            yield 'ECB:EA', int(f['TIME_PERIOD'][:4]), variable, f['OBS_VALUE'], f['TIME_PERIOD']


def registros_etd(ruta: Path, historico: bool):
    if historico:
        import pandas as pd
        frame = pd.read_stata(ruta, convert_categoricals=False)
        for f in frame.to_dict('records'):
            for col in frame.columns[3:]:
                yield str(f['Country']), int(f['Year']), f['Variable']+'|'+col, f[col]
    else:
        libro = load_workbook(ruta, read_only=True, data_only=True)
        try:
            filas = libro['Data'].iter_rows(values_only=True)
            cabecera = next(filas)
            for fila in filas:
                if not isinstance(fila[3], (int,float)):
                    continue
                for i, sector in enumerate(cabecera[4:], start=4):
                    if sector and sector != 'War flag':
                        yield str(fila[1]), int(fila[3]), str(fila[2])+'|'+sector, fila[i]
        finally:
            libro.close()


def registros_hfs(ruta: Path):
    libro = load_workbook(ruta, read_only=True, data_only=True)
    try:
        filas = libro['Annual data 1800 onward'].iter_rows(values_only=True)
        next(filas); next(filas)
        cabecera = next(filas)
        anios = [(i,int(c)) for i,c in enumerate(cabecera) if isinstance(c,(int,float)) and 1800 <= c <= 2100]
        for ordinal, fila in enumerate(filas, start=4):
            # La etiqueta original y la fila conservan procedencias/variantes.
            variable = '|'.join(str(c or '') for c in fila[1:6])
            for i, anio in anios:
                yield str(fila[0]), anio, variable, fila[i], (anio,ordinal)
    finally:
        libro.close()


def registros_boe(ruta: Path):
    libro = load_workbook(ruta, read_only=True, data_only=True)
    try:
        hoja = libro['A1. Headline series']
        for fila in hoja.iter_rows(min_row=8, values_only=True):
            if not isinstance(fila[0], (int,float)) or not 1900 <= fila[0] <= 2100:
                continue
            for i, valor in enumerate(fila[1:], start=2):
                yield 'GBR', int(fila[0]), f'A1:columna_{i}', valor
    finally:
        libro.close()


def seleccionar(fuente: dict, raiz: Path):
    perfil, ident = fuente.get('perfil',''), fuente['id']
    original = raiz / fuente['archivos'][0]['ruta_local']
    if perfil in {'gmd','wid','owid','ilostat','ecb_csv'}:
        return registros_csv(original,perfil,fuente['indicadores'],ident)
    if ident in {'etd_2023','etd_historico_enlazado'}:
        if ident == 'etd_historico_enlazado':
            original = raiz / next(a['ruta_local'] for a in fuente['archivos'] if a['formato']=='DTA')
        return registros_etd(original, ident=='etd_historico_enlazado')
    if ident == 'hfs_general':
        return registros_hfs(original)
    if ident == 'boe_millennium':
        return registros_boe(original)
    return None


NOTAS = {
    'gmd': 'Excluye identificadores, forecast_* y tres dummies de crisis. Valores históricos pueden ser reconstrucciones o previsiones: consultar flags nativos antes de usarlos.',
    'wid': 'Solo cuatro variables seleccionadas, sin contar percentiles/edad/población como indicadores diferentes; no sumar percentiles.',
    'ilostat': 'Conserva fuente, sexo y clasificaciones en clave; no suma ocupaciones ni promedia remuneraciones.',
    'owid': 'Columnas originales de cada gráfico; agregados OWID y países no son intercambiables.',
    'ecb_csv': 'Fechas originales, cambios de EUR y tipo de depósito; ECB:EA no representa un país.',
    'hfs_general': 'Solo hoja anual desde 1800; estadísticas desde 1900. Series con variantes de unidad, escala y fuente, no conceptos macro independientes. No se audita hoja mensual.',
    'boe_millennium': 'Solo hoja A1 anual de síntesis; columnas por posición, unidades y definiciones originales en filas 4–7. No se afirma cobertura auditada del resto del libro.',
    'etd_historico_enlazado': 'Versión enlazada histórica: variables × sectores. No sumar versiones ETD ni confundir nivel y volumen.',
    'etd_2023': 'Versión estándar 1990–2018; variables × sectores. Total sectorial no se suma de nuevo.',
}

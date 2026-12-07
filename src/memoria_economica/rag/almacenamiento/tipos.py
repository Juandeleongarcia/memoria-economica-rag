"""Contratos de ingesta y valores exactos; sin red ni acceso al LLM."""
from __future__ import annotations

import calendar
import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation


def canonico(objeto) -> str:
    return json.dumps(objeto,ensure_ascii=False,sort_keys=True,separators=(',',':'),default=str)


def identidad(*partes) -> str:
    return hashlib.sha256(canonico(partes).encode()).hexdigest()


def entero_estable(*partes) -> int:
    return int(identidad(*partes)[:16],16)&((1<<63)-1)


def normalizar_nombre(texto: str) -> str:
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD',str(texto).casefold()) if not unicodedata.combining(c)).split())


class ValorInvalido(ValueError):pass

MARCADORES_AUSENTES={'','..','...','…','na','n/a','n.a.','no data','not available','unavailable','missing','nan','none','null',':','-','?'}


def decimal_original(valor,locale: str = 'en') -> tuple[str | None,str]:
    original='' if valor is None else str(valor)
    s=original.strip().replace('\u2212','-').replace('\u00a0','')
    if s.casefold() in MARCADORES_AUSENTES:return None,original
    if isinstance(valor,bool):raise ValorInvalido('Booleano fuera de una serie de eventos explícita')
    if locale=='es' and ',' in s:s=s.replace('.','').replace(',','.')
    try:
        d=Decimal(s)
        if not d.is_finite():raise ValorInvalido('Valor no finito')
    except InvalidOperation as e:raise ValorInvalido('No es decimal válido; conservar incidencia') from e
    return str(d),original


def periodo_original(texto,frecuencia: str = 'A') -> tuple[str,str,str,str]:
    s=str(texto).strip();f=frecuencia
    if f=='Q' and re.fullmatch(r'\d{4}\.\d',s):s=s[:4]+'Q'+s[-1]
    if re.fullmatch(r'\d{1,4}(?:\.0)?',s):
        y=int(Decimal(s));return str(y),f'{y:04}-01-01',f'{y:04}-12-31','A'
    q=re.fullmatch(r'(\d{4})[- .]?[QTqt](\d)',s)
    if q:
        y,n=map(int,q.groups())
        if n not in {1,2,3,4}:raise ValueError('Trimestre inválido')
        m=3*n;return s,f'{y:04}-{m-2:02}-01',f'{y:04}-{m:02}-{calendar.monthrange(y,m)[1]}','Q'
    m=re.fullmatch(r'(\d{4})[-M.](\d{1,2})',s)
    if m:
        y,n=map(int,m.groups())
        if not 1<=n<=12:raise ValueError('Mes inválido')
        return s,f'{y:04}-{n:02}-01',f'{y:04}-{n:02}-{calendar.monthrange(y,n)[1]}','M'
    d=re.fullmatch(r'(\d{4})-(\d{2})-(\d{2})',s)
    if d:
        from datetime import date
        fecha=date(*map(int,d.groups())).isoformat();return s,fecha,fecha,'D'
    raise ValueError('Periodo no reconocido: registrar y no suponer frecuencia')


def unidad(etiqueta: str,**atributos) -> dict:
    return {'etiqueta':str(etiqueta or 'Unidad no suministrada'),'magnitud':'otra',
        'moneda_iso':None,'escala_decimal':0,'precios':'desconocido','anio_base':None,
        'ajuste_ppa':'desconocido','anio_ppa':None,**atributos}


@dataclass(slots=True)
class Registro:
    territorio: str
    periodo: str
    codigo: str
    valor: object
    archivo: str
    localizador: dict
    nombre: str = ''
    nombre_territorio: str = ''
    frecuencia: str = 'A'
    unidad: dict = field(default_factory=lambda:unidad('No suministrada'))
    dimensiones: dict = field(default_factory=dict)
    estado: str = 'no_clasificado'
    flags: dict = field(default_factory=dict)
    ajuste: str = 'DESCONOCIDO'
    definicion: str = ''
    metadatos: dict = field(default_factory=dict)
    locale: str = 'en'

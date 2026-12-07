"""Ejemplos reales de consulta económica; no son preguntas conversacionales."""
from __future__ import annotations

import json
import time

from memoria_economica.rag.ingesta.adquisicion import RAIZ,ahora,guardar_json
from memoria_economica.rag.almacenamiento.consultas import Consultas,EvidenciaInsuficiente,SeleccionAmbigua,ABSTENCION
from memoria_economica.rag.almacenamiento.calculos import variacion,resumen,referencia,periodos_ausentes,SeriesIncompatibles


def ejecutar():
    resultados=[]
    with Consultas() as c:
        def ejemplo(nombre,funcion):
            t=time.perf_counter()
            try:resultado=funcion();estado='correcto'
            except EvidenciaInsuficiente as e:resultado={'abstencion':str(e),'detalle':e.detalle};estado='abstencion_esperada'
            except SeleccionAmbigua as e:resultado={'solicitar_seleccion':str(e)};estado='seleccion_explicita_esperada'
            resultados.append({'nombre':nombre,'estado':estado,'segundos':round(time.perf_counter()-t,6),'resultado':resultado})
        mpd=lambda t:c.seleccionar(t,'pib_pc_real',fuente='mpd_2023',frecuencia='A')
        ejemplo('España 1900: PIB real por habitante MPD, dólares internacionales de 2011',lambda:referencia(c.punto(mpd('España')['serie_id'],'1900')))
        ejemplo('España 1913–1950: variación absoluta',lambda:variacion(c.punto(mpd('ESP')['serie_id'],'1913'),c.punto(mpd('ESP')['serie_id'],'1950'),'absoluta'))
        ejemplo('España 1913–1950: CAGR de extremos',lambda:variacion(c.punto(mpd('ESP')['serie_id'],'1913'),c.punto(mpd('ESP')['serie_id'],'1950'),'cagr'))
        ejemplo('España 1913–1950: crecimiento acumulado de extremos',lambda:variacion(c.punto(mpd('ESP')['serie_id'],'1913'),c.punto(mpd('ESP')['serie_id'],'1950'),'acumulado'))
        ejemplo('Comparación España, EEUU y Reino Unido en 1950; misma edición MPD',lambda:{'filas':[referencia(r) for r in c.comparar([mpd(t)['serie_id'] for t in ['ESP','USA','GBR']],'1950')['filas']]})
        ejemplo('España 1900–1959: estadísticos y años sin información',lambda:{'resumen':resumen(c.serie(mpd('ESP')['serie_id'],'1900','1959')),'ausentes':periodos_ausentes(c.serie(mpd('ESP')['serie_id'],'1900','1959'),'1900','1959','A')})
        def paro():
            opciones=c.fuentes_disponibles('ESP','desempleo',fuente='ine_paro',frecuencia='Q')
            objetivo=[s for s in opciones if json.loads(s['dimensiones_json']).get('Sexo')=='Ambos sexos' and json.loads(s['dimensiones_json']).get('Edad')=='Total']
            if len(objetivo)!=1:raise SeleccionAmbigua('Consultar las dimensiones originales de INE; no seleccionar arbitrariamente un estrato')
            a=c.punto(objetivo[0]['serie_id'],'2020Q1');b=c.punto(objetivo[0]['serie_id'],'2020Q2');return variacion(a,b,'puntos_porcentuales')
        ejemplo('Paro en España: cambio 2020Q1–2020Q2 en puntos porcentuales, sexo Ambos sexos y edad Total',paro)
        def fred():
            s=c.seleccionar('USA','pib_nominal',fuente='fred_gdp',frecuencia='Q');a=c.punto(s['serie_id'],'2020Q1');b=c.punto(s['serie_id'],'2020Q2');return variacion(a,b,'porcentual')
        ejemplo('FRED: variación simple entre niveles de PIB SAAR 2020Q1–Q2, sin anualizar la tasa',fred)
        ejemplo('España 2026: ausencia real en la edición MPD',lambda:c.punto(mpd('ESP')['serie_id'],'2026'))
        ejemplo('Solicitud sin seleccionar institución: alternativas de PIB nominal',lambda:c.seleccionar('ESP','pib_nominal'))
        def prevision(permitir):
            s=c.seleccionar('ESP','pib_crecimiento',fuente='imf_ngdp_rpch',frecuencia='A');return referencia(c.punto(s['serie_id'],'2026',incluir_previsiones=permitir))
        ejemplo('WEO 2026: previsión excluida por defecto',lambda:prevision(False))
        ejemplo('WEO 2026: previsión solicitada explícitamente',lambda:prevision(True))
    informe={'fecha_utc':ahora(),'resultados':resultados,'alcance':'Datos reales locales; no hay llamadas a Groq, búsquedas, embeddings ni preguntas conversacionales. Los estados de origen y referencias se conservan; no se certifica causalidad.'}
    guardar_json(RAIZ/'data/processed/ejemplos_consultas_completos.json',informe)
    def publicable(x):
        if isinstance(x,list):return [publicable(v) for v in x]
        if isinstance(x,dict):return {k:publicable(v) for k,v in x.items() if k not in {'valor_decimal','valor_original'}}
        return x
    publico=publicable(informe);publico['redistribucion']='Sin series de valores originales. Cálculos y localizadores públicos; valores y referencias completos en data/processed, excluido de Git.'
    guardar_json(RAIZ/'docs/ejemplos_sqlite.json',publico)
    for r in resultados:
        v=r['resultado'];breve=v.get('resultado_decimal') if isinstance(v,dict) else None
        if breve is None and isinstance(v,dict):breve=v.get('valor_decimal') or v.get('abstencion') or v.get('solicitar_seleccion')
        print(json.dumps({'nombre':r['nombre'],'estado':r['estado'],'segundos':r['segundos'],'resultado':breve},ensure_ascii=False))
    return informe


if __name__=='__main__':ejecutar()

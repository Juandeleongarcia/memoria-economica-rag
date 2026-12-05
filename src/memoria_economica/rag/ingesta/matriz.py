"""Matriz descriptiva de cobertura: selección editorial, nunca garantía de respuesta."""
from __future__ import annotations

import json
import re
import subprocess
from collections import defaultdict

from .adquisicion import RAIZ, ahora, guardar_json

PERIODOS = [(1900,1913),(1914,1918),(1919,1928),(1929,1939),(1940,1959),(1960,1972),
            (1973,1989),(1990,2007),(2008,2012),(2013,2019),(2020,2022),(2023,2026)]
REGIONES = ["España","Europa","EEUU","China","Japón","India","África","América Latina","Mundo"]
TEMAS = ["actividad","precios","empleo_salarios","finanzas_publicas","politica_monetaria",
         "sistema_financiero","comercio","desarrollo","desigualdad_pobreza","energia","poblacion","guerras_reconstruccion"]


def etiquetas(f: dict) -> tuple[list[str], list[str], tuple[int,int]]:
    if f.get("matriz"):
        m=f["matriz"]
        return m["regiones"],m["temas"],tuple(m["periodo"])
    geo=f.get("cobertura_geografica_declarada","").casefold()
    regiones=[]
    pares={"España":["españa"],"Europa":["europa","zona euro","ue y"],"EEUU":["eeuu","estados unidos"],
           "China":["china"],"Japón":["japón"],"India":["india"],"África":["áfrica"],
           "América Latina":["américa latina","latinoam"],"Mundo":["mund","internacional"]}
    for r,terminos in pares.items():
        if any(t in geo for t in terminos):regiones.append(r)
    anios=[int(x) for x in re.findall(r"\b(?:18|19|20)\d{2}\b",f.get("cobertura_temporal_declarada",""))]
    # Un alcance desconocido no rellena de forma artificial los 126 años.
    periodo=(min(anios),max(anios)) if anios else (0,0)
    eventos=" ".join(f.get("eventos",[]))
    temas=["actividad"]
    mapa={"politica_monetaria":["patron_oro","bretton","estanflacion","petroleo","deuda_europea","japon"],
          "sistema_financiero":["crisis","gran_depresion","deuda","banc"],"comercio":["globalizacion","integracion"],
          "guerras_reconstruccion":["guerra","reconstruccion"],"precios":["estanflacion","petroleo","japon"],
          "finanzas_publicas":["deuda","covid"],"desarrollo":["globalizacion","india","reconstruccion"],
          "energia":["petroleo"]}
    for tema,terminos in mapa.items():
        if any(t in eventos for t in terminos):temas.append(tema)
    return regiones,temas,periodo


def construir(fuentes: list[dict]) -> dict:
    docs=[]; hashes=set(); obras=set()
    for f in fuentes:
        if f.get("estado")!="descargada" or f.get("tipo")!="documental" or not f.get("archivos"):continue
        a=f["archivos"][0];obra=f.get("obra_id",f["id"])
        if a["sha256"] in hashes or obra in obras:continue
        hashes.add(a["sha256"]);obras.add(obra)
        regiones,temas,periodo=etiquetas(f)
        textual=next((x for x in f['archivos'] if x['formato'] in {'TXT','PDF'}),None)
        v=textual['validacion'] if textual else {}
        apto=bool(textual) and v.get('texto_util',v.get('caracteres',v.get('caracteres_extraibles',0))>=300) and not v.get('requiere_ocr',False) and not f.get('control_calidad',{}).get('excluir_texto',False)
        docs.append({"id":f["id"],"regiones":regiones,"temas":temas,"periodo":periodo,
                     "apto_textual":apto,
                     "seleccion":"Metadatos editoriales/título/alcance; no prueba de todas las afirmaciones"})
    geografica=[];tematica=[]
    for inicio,fin in PERIODOS:
        for region in REGIONES:
            ids=[d["id"] for d in docs if d['apto_textual'] and region in d["regiones"] and d["periodo"][0]<=fin and d["periodo"][1]>=inicio]
            geografica.append({"region":region,"desde":inicio,"hasta":fin,"documentos":len(ids),"ids":ids,
                               "lectura":"sin_documentos" if not ids else "incipiente" if len(ids)<3 else "varias_fuentes"})
        for tema in TEMAS:
            ids=[d["id"] for d in docs if d['apto_textual'] and tema in d["temas"] and d["periodo"][0]<=fin and d["periodo"][1]>=inicio]
            tematica.append({"tema":tema,"desde":inicio,"hasta":fin,"documentos":len(ids),"ids":ids})
    cruzada=[]
    for inicio,fin in PERIODOS:
        for region in REGIONES:
            for tema in TEMAS:
                ids=[d['id'] for d in docs if d['apto_textual'] and region in d['regiones'] and tema in d['temas'] and d['periodo'][0]<=fin and d['periodo'][1]>=inicio]
                cruzada.append({'region':region,'tema':tema,'desde':inicio,'hasta':fin,'documentos':len(ids),'ids':ids})
    return {"documentos_independientes":len(docs),"documentos_aptos_textualmente":sum(d['apto_textual'] for d in docs),"sin_periodo_explicito":[d['id'] for d in docs if d['periodo']==(0,0)],"geografica":geografica,"tematica":tematica,"cruzada_region_tema_periodo":cruzada,"documentos":docs,
            "limite":"Los recuentos se basan en alcance editorial, no certifican profundidad, consenso ni recuperación correcta. Mundo no sustituye evidencia específica de un país."}


def generar() -> dict:
    baseline=json.loads(subprocess.check_output(['git','show','509d9db:data/manifests/fuentes.json'],cwd=RAIZ))
    actual=json.loads((RAIZ/'data/manifests/fuentes.json').read_text(encoding='utf-8'))
    salida={"fecha_utc":ahora(),"baseline_commit":"509d9db","inicial":construir(baseline['fuentes']),"actual":construir(actual['fuentes'])}
    guardar_json(RAIZ/'docs/matriz_cobertura.json',salida)
    lineas=['# Matriz de cobertura documental','',salida['actual']['limite'],'',
            'Cada celda indica **inicial → actual** de documentos con texto suficiente. Los escaneos pendientes de OCR no rellenan celdas. Un periodo sin declarar tampoco. No son porcentajes de cobertura ni una evaluación RAG.','',
            '| Región | '+' | '.join(f'{a}–{b}' for a,b in PERIODOS)+' |',
            '|---|'+'---:|'*len(PERIODOS)]
    for region in REGIONES:
        celdas=[]
        for a,b in PERIODOS:
            antes=next(x['documentos'] for x in salida['inicial']['geografica'] if x['region']==region and x['desde']==a)
            despues=next(x['documentos'] for x in salida['actual']['geografica'] if x['region']==region and x['desde']==a)
            celdas.append(f'{antes} → {despues}')
        lineas.append('| '+region+' | '+' | '.join(celdas)+' |')
    lineas+=['','## Temas por periodo','',
             '| Tema | '+' | '.join(f'{a}–{b}' for a,b in PERIODOS)+' |',
             '|---|'+'---:|'*len(PERIODOS)]
    for tema in TEMAS:
        celdas=[]
        for a,b in PERIODOS:
            antes=next(x['documentos'] for x in salida['inicial']['tematica'] if x['tema']==tema and x['desde']==a)
            despues=next(x['documentos'] for x in salida['actual']['tematica'] if x['tema']==tema and x['desde']==a)
            celdas.append(f'{antes} → {despues}')
        lineas.append('| '+tema+' | '+' | '.join(celdas)+' |')
    cobertura_path=RAIZ/'docs/cobertura_fuentes.json'
    if cobertura_path.exists():
        cobertura=json.loads(cobertura_path.read_text(encoding='utf-8'))
        lineas+=['','## Cobertura cuantitativa medida','',
            'No sumar territorios ni variables entre proveedores. Las columnas/variantes nativas no son conceptos económicos independientes. Rangos discontinuos; GMD y WEO incluyen previsiones. HFS solo hoja anual y BoE solo A1.','',
            '| Proveedor | Conjuntos auditados | Territorios/códigos nativos | Variables/variantes | Rango desde 1900 |','|---|---:|---:|---:|---|']
        for p,g in cobertura['resumen_proveedores'].items():
            lineas.append(f"| {p} | {g['conjuntos']} | {g['territorios_o_agregados']} | {g['variables_originales']} | {g['desde']}–{g['hasta']} |")
    lineas+=['','El JSON incluye además el cruce región × tema × periodo con los identificadores de evidencia. Una celda vacía significa que no hay documentos etiquetados y aptos en ese cruce; no demuestra que la historia económica carezca de ese fenómeno.']
    (RAIZ/'docs/matriz_cobertura.md').write_text('\n'.join(lineas)+'\n',encoding='utf-8',newline='\n')
    return salida

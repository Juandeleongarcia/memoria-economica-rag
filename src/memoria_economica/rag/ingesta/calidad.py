"""Auditoría de texto y duplicación. No fragmenta, indexa ni utiliza un LLM."""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from itertools import combinations

from .adquisicion import RAIZ, ahora, guardar_json, huella
from .validacion import validar
from .documental import evidencia_textual, texto_apto


def auditar_calidad() -> dict:
    ruta = RAIZ/'data/manifests/fuentes.json'
    manifiesto = json.loads(ruta.read_text(encoding='utf-8'))
    documentos = []
    for f in manifiesto['fuentes']:
        if f['estado'] != 'descargada':
            continue
        for a in f['archivos']:
            if a['formato'] in {'PDF','TXT'} and 'contenido' not in a['validacion']:
                p = RAIZ/a['ruta_local']
                if huella(p) != a['sha256']:
                    raise ValueError('Hash de original distinto; detener auditoría')
                a['validacion'] = validar(p,a['formato'])
                print('Caracterización local:',f['id'],a['formato'],flush=True)
        if f['tipo'] != 'documental':
            continue
        a = evidencia_textual(f)
        if a is None:
            continue
        v = a['validacion']
        util = texto_apto(f,a)
        documentos.append({'id':f['id'],'obra_id':f.get('obra_id',f['id']),
            'sha256_original':f['archivos'][0]['sha256'],'formato_textual':a['formato'],
            'apto_textual':util,'requiere_ocr':v.get('requiere_ocr',False),
            'control_manual':f.get('control_calidad',{}),
            'parte_de_obra':f.get('parte_de_obra',False),
            'motor_texto':v.get('motor','pypdf o extracción HTML original'),
            'paginas':v.get('paginas',0),'paginas_sin_texto':v.get('paginas_sin_texto',0),
            'paginas_texto_aprovechable':v.get('paginas_texto_aprovechable',0),
            'errores':v.get('paginas_error_extraccion',[]),
            'contenido':v['contenido'],'institucion':f['institucion_id']})
    manifiesto['ultima_auditoria_textual_utc'] = ahora()
    guardar_json(ruta,manifiesto)
    exactos=defaultdict(list); textos=defaultdict(list)
    for d in documentos:
        exactos[d['sha256_original']].append(d['id'])
        if d['contenido']['palabras']>=100:
            textos[d['contenido']['sha256_texto_normalizado']].append(d['id'])
    similares=[]
    for a,b in combinations(documentos,2):
        sa,sb=(set(d['contenido']['sketch_shingles8']) for d in (a,b))
        if min(len(sa),len(sb))<64:
            continue
        coef=len(sa&sb)/len(sa|sb)
        if coef>=0.25:
            similares.append({'a':a['id'],'b':b['id'],'jaccard_sketch':round(coef,4),
                'estado':'revisar_alineacion_textual_antes_de_indexar'})
    # Una edición anual constituye una obra; capítulos y copias no aumentan el total.
    independientes=[];obras=set();hashes=set()
    for d in documentos:
        if d['parte_de_obra']:continue
        if d['obra_id'] in obras or d['sha256_original'] in hashes:
            continue
        obras.add(d['obra_id']);hashes.add(d['sha256_original']);independientes.append(d)
    resumen={'fecha_utc':ahora(),'manifiesto_sha256':huella(ruta),
        'documentos_independientes':len(independientes),
        'documentos_aptos_textualmente':sum(d['apto_textual'] for d in independientes),
        'partes_documentales_no_contadas_como_obras':[d['id'] for d in documentos if d['parte_de_obra']],
        'obras_por_institucion':dict(Counter(d['institucion'] for d in independientes)),
        'paginas_documentales':sum(d['paginas'] for d in independientes),
        'paginas_documentales_con_150_caracteres':sum(d['paginas_texto_aprovechable'] for d in independientes),
        'paginas_texto_en_documentos_aptos':sum(d['paginas_texto_aprovechable'] for d in independientes if d['apto_textual']),
        'paginas_sin_texto_50_caracteres':sum(d['paginas_sin_texto'] for d in independientes),
        'sin_texto_suficiente':[d['id'] for d in independientes if not d['apto_textual']],
        'con_extraccion_parcial':[d['id'] for d in independientes if d['errores'] or (d['paginas'] and d['paginas_sin_texto']>d['paginas']*0.25)],
        'sin_indicio_lexico_economico':[d['id'] for d in independientes if not d['contenido']['relevancia_lexica']],
        'duplicados_exactos_original':[v for v in exactos.values() if len(v)>1],
        'duplicados_texto_normalizado':[v for v in textos.values() if len(v)>1],
        'similitud_por_revisar':similares,'documentos':documentos,
        'limites':['Apto textual significa texto extraíble suficiente, no respuesta correcta ni tablas recuperadas.',
            'Shingles son huellas de auditoría, no embeddings. La similitud es una alerta aproximada; no certifica ausencia de plagio o repetición.',
            'La selección editorial y las palabras económicas son indicios de relevancia, no revisión factual exhaustiva de todas las páginas.',
            'OCR no instalado ni ejecutado; los escaneos se conservan y no se contarán como texto disponible.']}
    guardar_json(RAIZ/'docs/calidad_corpus.json',resumen)
    return resumen

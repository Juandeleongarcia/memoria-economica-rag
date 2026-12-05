"""Genera el estado documental desde auditorías locales ya calculadas."""
import json
from collections import Counter
from memoria_economica.rag.ingesta.adquisicion import RAIZ


def main():
    leer=lambda p:json.loads((RAIZ/p).read_text(encoding='utf-8'))
    r=leer('docs/cobertura_fuentes.json');q=leer('docs/calidad_corpus.json')
    m=leer('data/manifests/fuentes.json');inicial=leer('docs/historico/cobertura_fuentes_fase_85.json')
    exitos=[f for f in m['fuentes'] if f['estado']=='descargada']
    tipos=Counter(f['tipo'] for f in exitos)
    lineas=['# Adquisición real: estado verificado','',
        'Estado calculado el '+r['fecha_utc']+'. Adquisición previa exclusivamente: sin carga SQLite, embeddings, FAISS, motor RAG ni interfaz.','',
        '## Magnitudes y disponibilidad','',
        '| Medida | Resultado |','|---|---:|',
        f"| Recursos iniciales | {inicial['descargadas']} |",
        f"| Nuevos respecto a esa fase | {r['descargadas']-inicial['descargadas']} |",
        f"| Descargas HTTP válidas acumuladas | {r['descargadas']} |",
        f"| Candidatos / fallidos | {r['fuentes_registradas']} / {len(r['fallidas'])} |",
        f"| Obras históricas independientes conservadas | {q['documentos_independientes']} |",
        f"| Obras con texto utilizable según controles actuales | {q['documentos_aptos_textualmente']} |",
        f"| Partes no contadas como obras independientes | {len(q.get('partes_documentales_no_contadas_como_obras',[]))} |",
        f"| Documentos metodológicos adicionales | {r['documentos_metodologicos']} |",
        f"| Páginas PDF totales, incluidos métodos y escaneos | {r['paginas_pdf']} |",
        f"| Páginas PDF de obras históricas | {q['paginas_documentales']} |",
        f"| Páginas con ≥150 caracteres en obras aptas | {q['paginas_texto_en_documentos_aptos']} |",
        f"| Archivos físicos / SHA-256 distintos | {r['archivos_activos']} / {r['sha256_distintos']} |",
        f"| Bytes activos | {r['bytes_activos']:,} |",'',
        'Una descarga es un recurso HTTP: puede ser una tabla, metadatos, un artículo HTML o un libro completo. Sus miembros ZIP, TXT derivados y capítulos no son recursos ni obras independientes adicionales. Una descarga conservada tampoco es automáticamente evidencia disponible para RAG.','',
        'Las páginas aprovechables se estiman por extracción de texto y controles manuales documentados; no certifican orden de lectura, transcripción de tablas o fidelidad factual de cada página. Los artículos HTML/TXT no reciben páginas PDF ficticias.','',
        '## Tipos y formatos','',str(dict(tipos)),'',
        '| Formato | Archivos físicos |','|---|---:|']
    lineas += [f'| {k} | {v} |' for k,v in r['por_formato'].items()]
    lineas += ['','## Cobertura cuantitativa realmente medida','',
        '| Proveedor | Conjuntos | Territorios/códigos | Variables nativas | Rango |','|---|---:|---:|---:|---|']
    for k,g in r['resumen_proveedores'].items():
        lineas.append(f"| {k} | {g['conjuntos']} | {g['territorios_o_agregados']} | {g['variables_originales']} | {g['desde']}–{g['hasta']} |")
    lineas += ['','No sumar países, variables ni celdas entre fuentes. HFS cuenta variantes históricas de series, INE estratos, ETD variable × sector y BoE columnas de A1. GMD excluye identificadores, flags y tres dummies de crisis; conserva las banderas de previsión como metadatos. Los rangos no garantizan continuidad; GMD/WEO incluyen proyecciones hasta 2031. WID audita cuatro códigos y conserva percentil/edad/población.','',
        'Hay más de 100 códigos económicos nativos con datos (91 WDI y 77 GMD en el primer cierre de ampliación, entre otros), pero no se afirma que sean más de 100 conceptos económicos independientes tras armonizar. Esa correspondencia todavía está pendiente.','',
        'OWID incluye una serie de pobreza con umbral histórico de 1,90 dólares: no es el umbral vigente ni permite una comparación automática con otras bases de precios. En energía, nombres idénticos de columnas de gráficos diferentes se conservan con identificador de recurso para distinguir totales, valores por habitante, producción y precios.','',
        '## Calidad documental y deduplicación','',
        'Obras sin texto suficiente o excluidas manualmente: '+(', '.join('`'+x+'`' for x in q['sin_texto_suficiente']) or 'ninguna con los controles actuales')+'.','',
        'Los ocho problemas iniciales se han abordado con alternativas por página: siete OCR locales de Windows y una extracción pdfminer. La revisión es por muestras; no valida todas las cifras ni el orden de cada tabla. La página PDF 592 de CEPAL 1990 está excluida por OCR defectuoso. Véanse recuperacion_ocr.json y las validaciones alternativas del manifiesto.','',
        'Tablas en cuarentena, excluidas del resumen de indicadores disponibles: '+', '.join(r.get('tablas_en_cuarentena',[]))+'.','',
        f"Duplicados documentales exactos: {len(q['duplicados_exactos_original'])}; por texto normalizado: {len(q['duplicados_texto_normalizado'])}; alertas de similitud con umbral actual: {len(q['similitud_por_revisar'])}.",'',
        'Las huellas bottom-k de secuencias de ocho palabras solo proponen revisión de repetición; no son embeddings ni prueba de ausencia de duplicados sustanciales. Los informes de distintos años se consideran ediciones independientes. Los metadatos repetidos que cada ZIP WDI incluye se conservan por fidelidad al original y se excluyen del conteo de obras; no deben generar fragmentos duplicados en la fase posterior.','',
        'WDR 2020 conserva un error de extracción en su página PDF 77 (límite de pypdf). Esa página no será evidencia textual hasta resolverlo. Los avisos y páginas de bajo texto están en el manifiesto y en calidad_corpus.json.','',
        '## Fallos vigentes','',
        '| Recurso | HTTP | Motivo |','|---|---:|---|']
    lineas += [f"| `{f['id']}` | {f['http'] or '—'} | {f['motivo']} |" for f in r['fallidas']]
    lineas += ['','No se eluden 403 ni permisos de copia. Solo se aceptan PDF cifrados que el lector abre sin clave y permiten extracción; no se prueban contraseñas. No se reintentan inmediatamente los 429: los dos de India se recuperaron en otro lote, horas después. Una ruta alternativa tiene que ser una versión pública legítima del editor. NBER directo devolvió 403; sigue disponible una serie histórica NBER distribuida por FRED, no la base completa. AfDB estuvo bloqueado en la primera investigación; los informes africanos incorporados pertenecen a AEHN, UNCTAD y otras instituciones, no se atribuyen a AfDB.','',
        '## Reproducir la adquisición y las auditorías','',
        'Desde la raíz del proyecto con el entorno existente:','',
        '```powershell',
        '.\\.venv\\Scripts\\python.exe -B scripts\\adquirir_fuentes.py',
        '.\\.venv\\Scripts\\python.exe -B scripts\\adquirir_fuentes.py --descargar --lote NOMBRE --procesos 2',
        '.\\.venv\\Scripts\\python.exe -B scripts\\auditar_calidad.py',
        '.\\.venv\\Scripts\\python.exe -B scripts\\auditar_fuentes.py',
        '.\\.venv\\Scripts\\python.exe -B scripts\\matriz_cobertura.py',
        '.\\.venv\\Scripts\\python.exe -B scripts\\resumir_adquisicion.py','```','',
        'Ejecutar una sola adquisición CLI a la vez: el padre guarda el manifiesto por recurso finalizado. Dentro de ella se permiten 1–3 procesos aislados, sin compartir lectores PDF. Las auditorías que escriben el manifiesto deben ejecutarse después. `--ids` limita la selección y `--actualizar` conserva versiones anteriores por hash. Sin `--descargar` no hay red.','',
        'Los originales quedan en `data/raw/<institucion>/<tipo>/<id>/<sha_prefijo>/`. ZIP se valida por CRC/rutas/límites; ETD RAR se conserva y solo se lee a stdout el miembro DTA aprobado mediante bsdtar local: nunca se ejecutan scripts .do. Las respuestas disfrazadas de HTML y descargas >100 MiB se rechazan. Los originales no se sobrescriben.','',
        '## Procedencia, permisos y seguridad','',
        'El catálogo contiene URLs editoriales/de descarga, condiciones de uso y metodología; el manifiesto añade fechas, estado, tamaño, SHA-256, validaciones y derivados. Los registros de descubrimiento documentan selecciones en índices institucionales. Se conservan formatos nativos y diccionarios; las unidades y clasificaciones deben comprobarse antes de la carga relacional.','',
        'Acceso gratuito no equivale a permiso de redistribución. GMD permite estudio académico sin asumir autorización de rehosting; WID no se etiqueta con una licencia CC general no comprobada; OWID exige atender al proveedor original. Toda publicación de originales está deshabilitada. GitHub solo recibe código propio, catálogo, manifiesto y estadísticas, nunca documentos, tablas originales ni texto completo. `.env`, copias, entornos, modelos, cachés y datos están excluidos.','',
        '## Contexto, ampliación y carencias','',
        'Consultar [ampliación y criterios](ampliacion_corpus.md), [matriz histórica/geográfica/temática](matriz_cobertura.md), el cruce región × tema × periodo del JSON, [calidad documental](calidad_corpus.json) y [cobertura numérica](cobertura_fuentes.json). La fase inicial de 85 recursos se conserva en `historico/`.','',
        'El corpus todavía no garantiza responder cualquier pregunta entre 1900 y 2026. La posterior aplicación deberá abstenerse sin evidencia local suficiente y no buscar en la web. El único LLM continúa siendo `openai/gpt-oss-120b`. La evaluación extensa se mantiene para la aplicación final; aquí se prueban formatos, integridad y contratos de adquisición.']
    (RAIZ/'docs/adquisicion.md').write_text('\n'.join(lineas)+'\n',encoding='utf-8',newline='\n')
    print('Resumen generado desde las auditorías locales; sin red.')


if __name__=='__main__':main()

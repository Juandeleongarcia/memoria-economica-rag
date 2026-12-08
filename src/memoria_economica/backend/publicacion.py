"""Proyección para navegador: permisos actuales y campos permitidos, sin rutas."""
import re
from ..rag.motor.permisos import PoliticaPermisos
from .explorador import exportacion


def publicar_respuesta(respuesta):
    r=respuesta.model_copy(deep=True);p=PoliticaPermisos()
    revocada=False
    def tarjeta(e):
        nonlocal revocada
        ref=e.get('referencia',{});d=p.documento(ref.get('archivo_sha256'),int(ref.get('documento_id',0)),ref.get('fuente_id'))
        b={k:v for k,v in ref.items() if k in ('documento_id','fuente_id','archivo_sha256','autor','autor_estado','institucion','titulo','fecha_publicacion','url','pagina_inicio','pagina_fin','linea_inicio','linea_fin')}
        salida={'referencia':b,'tipo':'referencia_bibliografica','enviado_a_groq':e.get('enviado_a_groq',False)}
        if d:
            salida.update(licencia=d['licencia'],condicion=d['condicion'])
            if d['local_extractos'] and d['recuperacion_textual']:
                for k in ('texto','fragmento_id','offset_extracto_inicio','offset_extracto_fin','evidencia_id'):
                    if k in e:salida[k]=e[k]
                if 'texto' in salida:salida['tipo']='extracto_literal_privado'
            elif 'evidencia_id' in e:salida['evidencia_id']=e['evidencia_id'];revocada=True
        elif e.get('texto') and 'evidencia_id' in e:revocada=True
        return salida
    r.referencias=[tarjeta(e) if 'referencia' in e else e for e in r.referencias]
    r.evidencias_locales=[tarjeta(e) for e in r.evidencias_locales]
    if revocada:
        r.respuesta='Los permisos de una evidencia documental guardada han cambiado. Esta respuesta no se muestra; puedes repetir la consulta con los permisos actuales.'
        r.estado='error_tecnico'
    for tabla in r.tablas:
        fs={f.get('fuente_id') for f in tabla.get('filas',[])}
        tabla['exportable']=bool(fs) and all(exportacion(f) for f in fs)
    for grafico in r.graficos:
        fs={f.get('fuente_id') for f in grafico.get('puntos',[])}
        grafico['exportable']=bool(fs) and all(exportacion(f) for f in fs)
    # Algunas aclaraciones antiguas incluían opciones serializadas; conservar
    # explicación comprensible y remitir a los selectores del explorador.
    if r.estado=='ambigua' and re.search(r'\[\s*\{',r.respuesta):
        r.respuesta=r.respuesta.split('[',1)[0].split('Opciones:')[0].rstrip(': ') + '. Seleccione la definición exacta en el explorador o indique fuente, unidad y frecuencia.'
    return r

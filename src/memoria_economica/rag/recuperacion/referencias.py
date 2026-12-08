"""Presentación bibliográfica conservadora; conserva el catálogo/SQL originales."""
import json

INSTITUCIONES={'bde':'Banco de España','wb':'Banco Mundial','imf':'Fondo Monetario Internacional',
              'cepal':'Comisión Económica para América Latina y el Caribe, Naciones Unidas'}


def bibliografia(doc,revisadas):
    original=doc['institucion'];nombre=original
    licencia=any(s in original.casefold() for s in ('condiciones','copyright','cc by','aviso de cada'))
    if licencia and doc.get('institucion_id') in INSTITUCIONES:nombre=INSTITUCIONES[doc['institucion_id']]
    catalogo=json.loads(doc.get('autores_catalogo') or '[]')
    autores=catalogo or doc['metadata'].get('html_editorial',{}).get('autores',[])
    autor='; '.join(autores) if autores else doc['metadata'].get('cabecera_txt',{}).get('author')
    estado='catálogo o cabecera editorial explícita' if autor else 'no confirmado; metadato técnico PDF conservado en SQLite'
    revision=revisadas.get(doc['fuente_id']);aplicada=False
    titulo=doc['titulo'];fecha=doc['fecha_publicacion']
    if revision and revision['archivo_sha256']==doc['archivo_sha256']:
        autor=revision['autor'];titulo=revision['titulo'];fecha=revision.get('fecha_publicacion',fecha)
        estado='créditos contrastados en portada local, página '+str(revision['pagina']);aplicada=True
    return {'institucion':nombre,'institucion_original':original,'institucion_estado':'normalizada desde identificador de proveedor; original contenía aviso legal' if nombre!=original else 'catálogo',
        'autor':autor,'autor_estado':estado,'titulo':titulo,'titulo_catalogo':doc['titulo'],
        'fecha_publicacion':fecha,'revision_bibliografica_aplicada':aplicada}

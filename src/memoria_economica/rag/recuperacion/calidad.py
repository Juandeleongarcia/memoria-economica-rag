"""Prioridad contextual explicable, sin LLM ni garantía de suficiencia factual."""
import re
from .lexico import normalizar

ANCLAS={
 'primera_guerra_mundial':('primera guerra mundial','first world war','world war i'),
 'segunda_guerra_mundial':('segunda guerra mundial','second world war','world war ii'),
 'china':('china','chinese','chino','chinos'),
 'india':('india','indian'),
 'japon':('japon','japan','japanese','japones','japonesa'),
 'espana':('espana','spain','spanish','espanol','espanola'),
 'eeuu':('estados unidos','united states','eeuu','usa','u s','u s a'),
 'gran_depresion':('gran depresion','great depression','crisis de 1929'),
 'bretton_woods':('bretton woods',),
 'estabilizacion_1959':('plan de estabilizacion','stabilization plan','stabilisation plan'),
 'petroleo':('crisis del petroleo','oil crisis','oil shock','crisis petrolera'),
 'crisis_2008':('crisis financiera de 2008','crisis de 2008','global financial crisis','great recession','gran recesion','2008 financial crisis','financial crisis of 2008'),
 'deuda_latinoamericana':('deuda latinoamericana','latin american debt crisis','crisis de deuda latinoamericana','crisis latinoamericana de la deuda'),
 'patron_oro':('patron oro','gold standard'),
 'bce':('bce','ecb','banco central europeo','european central bank'),
 'europa':('europa','europe','european','europea','europeo','europeos','eurozona','zona del euro')
}


def contiene(texto,variantes):
    return contiene_normalizado(normalizar(texto),variantes)


def contiene_normalizado(texto,variantes):
    t=' '+texto+' ';return any(' '+v+' ' in t for v in variantes)


def rol_texto(texto,seccion='',normalizado=None):
    lineas=[s.strip() for s in texto.splitlines() if s.strip()]
    normalizadas=[normalizar(s) for s in lineas]
    marcas=('university press','unpublished','available on fraser','journal of','working paper','economic review')
    bibliograficas=sum(any(m in ns for m in marcas) or bool(re.match(r'^[A-ZÁÉÍÓÚ][\wÀ-ÿ-]+,\s+.{2,90}\b(?:18|19|20)\d{2}\b',s)) for s,ns in zip(lineas,normalizadas))
    titulo=normalizar(seccion)
    bibliografia=titulo in {'references','bibliografia','bibliography','further reading','referencias bibliograficas','indice','indices','table of contents','contents'}
    completo=normalizado if normalizado is not None else normalizar(texto)
    navegacion=sum(m in completo for m in ('download pdf','share','facebook','related essays','related people','essays in this time period'))
    catalogo=sum(bool(re.match(r'^\d{4}\s+[A-ZÁÉÍÓÚÑ][^:]{4,110}:',s)) for s in lineas)
    # Índices con localizadores de página: no son párrafos económicos.
    localizadores=sum(bool(re.search(r'\S.{12,}\s+\d{1,4}\s*$',s)) for s in lineas)
    indice_paginas=localizadores>=3 and localizadores>=len(lineas)*.6
    probable=bibliografia or indice_paginas or bibliograficas>=3 or catalogo>=3 or (navegacion>=3 and len(lineas)>=10)
    return 'referencias_o_navegacion_probables' if probable else 'contenido'


def priorizar(consulta,candidatos):
    q=normalizar(consulta);anclas={k:v for k,v in ANCLAS.items() if contiene_normalizado(q,v)}
    anios=set(re.findall(r'\b[12]\d{3}\b',consulta))
    for r in candidatos:
        cuerpo=[];contexto=[];faltan=[]
        nt=normalizar(r['texto']);nc=normalizar(r['referencia']['titulo']+' '+r.get('seccion',''))
        for nombre,variantes in anclas.items():
            if contiene_normalizado(nt,variantes):cuerpo.append(nombre)
            elif contiene_normalizado(nc,variantes):contexto.append(nombre)
            else:faltan.append(nombre)
        rol=rol_texto(r['texto'],r.get('seccion',''),normalizado=nt)
        anios_cuerpo=anios.intersection(re.findall(r'\b[12]\d{3}\b',r['texto']))
        anios_contexto=anios.intersection(re.findall(r'\b[12]\d{3}\b',r['referencia']['titulo']+' '+r.get('seccion','')))
        anios_faltantes=anios-anios_cuerpo-anios_contexto
        r['control_contextual']={'rol_probable':rol,'anclas_en_cuerpo':cuerpo,'anclas_en_contexto':contexto,'anclas_sin_mencionar':faltan,
            'anios_solicitados':sorted(anios),'anios_mencionados':sorted(anios_cuerpo|anios_contexto),'anios_sin_mencionar':sorted(anios_faltantes),
            'limite':'Mención literal o contexto editorial; no demuestra respaldo factual ni periodo correcto.'}
        r['prioridad_contextual']=[int(rol!='contenido'),len(faltan),len(anios_faltantes),len(contexto)]
    return sorted(candidatos,key=lambda r:(*r['prioridad_contextual'],-r['puntuacion_rrf'],r['fragmento_id'])),list(anclas)

"""Prioridad contextual explicable, sin LLM ni garantía de suficiencia factual."""
import re
from .lexico import normalizar

ANCLAS={
 'china':('china','chinese','chino','chinos'),
 'india':('india','indian'),
 'japon':('japon','japan','japanese','japones','japonesa'),
 'espana':('espana','spain','spanish','espanol','espanola'),
 'eeuu':('estados unidos','united states','eeuu','usa'),
 'gran_depresion':('gran depresion','great depression','crisis de 1929'),
 'bretton_woods':('bretton woods',),
 'estabilizacion_1959':('plan de estabilizacion','stabilization plan','stabilisation plan'),
 'petroleo':('crisis del petroleo','oil crisis','oil shock','crisis petrolera'),
 'crisis_2008':('crisis financiera de 2008','crisis de 2008','global financial crisis','great recession','gran recesion'),
 'deuda_latinoamericana':('deuda latinoamericana','latin american debt crisis','crisis de deuda latinoamericana','crisis latinoamericana de la deuda'),
 'patron_oro':('patron oro','gold standard'),
 'bce':('bce','ecb','banco central europeo','european central bank'),
 'europa':('europa','europe','european','europea','europeo','europeos','eurozona','zona del euro')
}


def contiene(texto,variantes):
    t=' '+normalizar(texto)+' '
    return any(' '+v+' ' in t for v in variantes)


def rol_texto(texto,seccion=''):
    lineas=[s.strip() for s in texto.splitlines() if s.strip()]
    marcas=('university press','unpublished','available on fraser','journal of','working paper','economic review')
    bibliograficas=sum(any(m in normalizar(s) for m in marcas) or bool(re.match(r'^[A-ZÁÉÍÓÚ][\wÀ-ÿ-]+,\s+.{2,90}\b(?:18|19|20)\d{2}\b',s)) for s in lineas)
    titulo=normalizar(seccion)
    bibliografia=titulo in {'references','bibliografia','bibliography','further reading','referencias bibliograficas'}
    navegacion=sum(m in normalizar(texto) for m in ('download pdf','share','facebook','related essays','related people','essays in this time period'))
    probable=bibliografia or bibliograficas>=3 or (navegacion>=3 and len(lineas)>=10)
    return 'referencias_o_navegacion_probables' if probable else 'contenido'


def priorizar(consulta,candidatos):
    anclas={k:v for k,v in ANCLAS.items() if contiene(consulta,v)}
    for r in candidatos:
        cuerpo=[];contexto=[];faltan=[]
        for nombre,variantes in anclas.items():
            if contiene(r['texto'],variantes):cuerpo.append(nombre)
            elif contiene(r['referencia']['titulo']+' '+r.get('seccion',''),variantes):contexto.append(nombre)
            else:faltan.append(nombre)
        rol=rol_texto(r['texto'],r.get('seccion',''))
        r['control_contextual']={'rol_probable':rol,'anclas_en_cuerpo':cuerpo,'anclas_en_contexto':contexto,'anclas_sin_mencionar':faltan,
            'limite':'Mención literal o contexto editorial; no demuestra respaldo factual ni periodo correcto.'}
        r['prioridad_contextual']=[int(rol!='contenido'),len(faltan),len(contexto)]
    return sorted(candidatos,key=lambda r:(*r['prioridad_contextual'],-r['puntuacion_rrf'],r['fragmento_id'])),list(anclas)

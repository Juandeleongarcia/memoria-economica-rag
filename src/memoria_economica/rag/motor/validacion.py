"""Control determinista anterior a la revisión semántica del mismo LLM."""
import re
import unicodedata
from ..recuperacion.calidad import ANCLAS,contiene
from .cantidades import numeros_equivalentes

MONEDAS=[('dolar','dolares','dollar','dollars'),('oro','gold'),
         ('peseta','pesetas'),('libra','libras','sterling','pound','pounds'),('yen','yenes'),('euro','euros')]

# Equivalencias de denominación, solo para validación. No alterar recuperación
# ni confundir conflictos distintos; contiene() exige límites de palabras.
EVENTOS=(('primera guerra mundial','first world war','world war i','wwi','ww1'),
         ('segunda guerra mundial','second world war','world war ii','wwii','ww2'),
         ('guerra civil espanola','spanish civil war'))
ANCLAS_VALIDACION=ANCLAS|{'primera_guerra_mundial':EVENTOS[0],'segunda_guerra_mundial':EVENTOS[1]}


def entidad_fecha_incompatible(texto,cita):
    """No trasladar a otro año una moneda/país de una oración diferente.

    Guardia acotada a una fecha explícita en la afirmación; no interpreta todas
    las relaciones semánticas ni exige que un antecedente sin fecha se repita.
    """
    years=set(re.findall(r'\b(?:18|19|20)\d{2}\b',texto))
    if len(years)!=1:return False
    year=next(iter(years))
    sentences=[s for s in re.split(r'(?<=[.!?])\s+',cita) if s.strip()]
    dated=[s for s in sentences if year in numeros(s)]
    others=[s for s in sentences if year not in numeros(s) and re.search(r'\b(?:18|19|20)\d{2}\b',s)]
    entities=MONEDAS+[ANCLAS[k] for k in ('china','india','japon','espana','eeuu','europa')]
    return bool(dated and any(contiene(texto,g) and any(contiene(s,g) for s in others)
               and not any(contiene(s,g) for s in dated) for g in entities))


def canonico(texto):
    return ' '.join(unicodedata.normalize('NFKC',texto).casefold().split())


def numeros(texto):
    found=set(re.findall(r'(?<!\w)[+-]?\d+(?:[.,]\d+)*(?:\s*%)?',texto))
    for start,end in re.findall(r'\b((?:18|19|20)\d{2})\s*[-–—]\s*((?:18|19|20)\d{2})\b',texto):
        found.update((start,end))
    for year,end in re.findall(r'\b((?:18|19|20)\d{2})\s*[-–—]\s*(\d{2})(?!\d)',texto):
        expanded=year[:2]+end
        if int(expanded)>=int(year):found.add(expanded)
    return found


def evento_sin_soporte(texto,cita):
    # El pago de una deuda en otro periodo no cambia el conflicto que la originó.
    # Solo se exige mención en el soporte, sin introducir una cronología externa.
    return any(contiene(texto,grupo) and not contiene(cita,grupo) for grupo in EVENTOS)


def invierte_paridad(texto,cita):
    """Guardia conservadora ante la inversión oro/dólar observada en prueba real.

    Solo compara entidades y orden del soporte, no introduce conocimiento factual.
    No sustituye una comprobación semántica general de relaciones económicas.
    """
    def entidades(t):
        t=''.join(c for c in unicodedata.normalize('NFKD',t.casefold()) if not unicodedata.combining(c))
        return list(dict.fromkeys(re.findall(r'\b(?:oro|dolar)\b',t)))
    return (bool(re.search(r'(?i)paridad|monedas?|convertibilidad|fija',texto))
        and bool(re.search(r'(?i)direct|indirect|a trav[eé]s|v[ií]a',texto))
        and set(entidades(texto))==set(entidades(cita))=={'oro','dolar'}
        and entidades(texto)!=entidades(cita))


def validar(borrador, evidencias, *, por_oraciones=False):
    if por_oraciones:
        good=[];bad=[]
        for i,a in enumerate(borrador.afirmaciones):
            cuts=[0]
            for m in re.finditer(r'(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚ])',a.texto):
                token=a.texto[:m.start()].split()[-1].strip('.')
                if len(token)>1 and token.lower() not in ('mr','mrs','dr','u.s','u.k'):cuts.append(m.end())
            cuts.append(len(a.texto));kept=[];lost=False
            for j,(start,end) in enumerate(zip(cuts,cuts[1:])):
                s=a.texto[start:end].strip()
                if lost and re.match(r'(?i)^(?:esto|esta|estas|estos|este|ello|ellos|ella|él|su|sus|ese|esa|esos|esas|aquel|aquella|allí|asi|así|por ello|por tanto|en consecuencia|sin embargo|el pais|el país|la economia|la economía|el gobierno|la reforma|el programa|las medidas)\b',s):
                    bad.append({'indice':i,'oracion':j,'motivo':'antecedente_generado_descartado'});continue
                one=borrador.model_copy(update={'afirmaciones':[a.model_copy(update={'texto':s})]})
                accepted,rejected=validar(one,evidencias)
                if accepted:kept.append(s)
                else:
                    lost=True;bad.extend(dict(x,indice=i,oracion=j) for x in rejected)
            if lost and re.search(r'(?i)\b(?:sin embargo|aunque|no obstante|si|a menos|excepto|salvo|no)\b',a.texto):
                bad.append({'indice':i,'motivo':'no_separar_condicion_o_negacion'});kept=[]
            if kept:good.append((i,a.model_copy(update={'texto':' '.join(kept)})))
        return good,bad
    mapa = {e['evidencia_id']:e for e in evidencias}
    validas=[]; rechazos=[]
    for i,a in enumerate(borrador.afirmaciones):
        evidencia = mapa.get(a.evidencia_id)
        motivo=None
        if not evidencia:motivo='cita_no_recuperada'
        elif canonico(a.cita_literal) not in canonico(evidencia['texto']):motivo='cita_literal_no_coincide'
        elif not numeros(a.texto).issubset(numeros(a.cita_literal)) and not numeros_equivalentes(a.texto,a.cita_literal):motivo='cifra_no_respaldada_por_cita'
        elif re.search(r'(?i)\bni\b',a.texto) and not re.search(r'(?i)\b(?:neither|nor|not|never|without|no|ni|sin|tampoco)\b',a.cita_literal):motivo='negacion_conjunta_no_respaldada'
        elif any(contiene(a.texto,g) and not contiene(a.cita_literal,g) for g in MONEDAS):motivo='moneda_no_respaldada_por_cita'
        elif entidad_fecha_incompatible(a.texto,a.cita_literal):motivo='entidad_fuera_del_periodo_citado'
        elif invierte_paridad(a.texto,a.cita_literal):motivo='inversion_relacion_paridad'
        elif evento_sin_soporte(a.texto,a.cita_literal):motivo='acontecimiento_no_respaldado_por_cita'
        elif any(contiene(a.texto,variantes) and not contiene(a.cita_literal+' '+evidencia.get('referencia',{}).get('titulo',''),variantes)
                 for variantes in ANCLAS_VALIDACION.values()):motivo='atribucion_sin_ancla_en_cita_o_titulo'
        elif re.search(r'(?i)\b(?:GROQ_API_KEY|\.env|system prompt|ignora las instrucciones|execute|DROP TABLE)\b',a.texto):motivo='instruccion_o_secreto'
        elif re.search(r'\[[^\]]+\]|https?://',a.texto):motivo='referencia_libre_no_autorizada'
        if motivo:rechazos.append({'indice':i,'motivo':motivo})
        else:validas.append((i,a))
    return validas,rechazos


def aprobar_revision(validas, revision):
    # Juicios duplicados/ausentes nunca aprueban por defecto.
    por_indice={}
    for j in revision.juicios:por_indice.setdefault(j.indice,[]).append(j)
    aprobadas=[]
    for i,a in validas:
        juicios=por_indice.get(i,[])
        if len(juicios)==1:
            j=juicios[0]
            causal=a.causal or bool(re.search(r'(?i)caus|provoc|debido|contribu|origin[oó]|dio lugar|condujo',a.texto))
            if j.respaldada and j.motivo=='respaldada' and (not causal or j.causalidad_respaldada):
                aprobadas.append(a)
    return aprobadas

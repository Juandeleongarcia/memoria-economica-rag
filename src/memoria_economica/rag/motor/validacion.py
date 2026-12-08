"""Control determinista anterior a la revisión semántica del mismo LLM."""
import re
import unicodedata
from ..recuperacion.calidad import ANCLAS,contiene


def canonico(texto):
    return ' '.join(unicodedata.normalize('NFKC',texto).casefold().split())


def numeros(texto):
    return set(re.findall(r'(?<!\w)[+-]?\d+(?:[.,]\d+)*(?:\s*%)?',texto))


def validar(borrador, evidencias):
    mapa = {e['evidencia_id']:e for e in evidencias}
    validas=[]; rechazos=[]
    for i,a in enumerate(borrador.afirmaciones):
        evidencia = mapa.get(a.evidencia_id)
        motivo=None
        if not evidencia:motivo='cita_no_recuperada'
        elif canonico(a.cita_literal) not in canonico(evidencia['texto']):motivo='cita_literal_no_coincide'
        elif not numeros(a.texto).issubset(numeros(a.cita_literal)):motivo='cifra_no_respaldada_por_cita'
        elif any(contiene(a.texto,variantes) and not contiene(a.cita_literal+' '+evidencia.get('referencia',{}).get('titulo',''),variantes)
                 for variantes in ANCLAS.values()):motivo='atribucion_sin_ancla_en_cita_o_titulo'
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

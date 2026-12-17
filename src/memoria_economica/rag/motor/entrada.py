"""Filtro conversacional conservador; lo no identificado sigue la ruta habitual."""
import re
from ..recuperacion.lexico import normalizar

ESPECIALIDAD=('Mi especialidad es la economía y la historia económica. '
              'Puedo ayudarte con acontecimientos, indicadores y comparaciones basados en las fuentes del proyecto.')
FUERA_AMBITO=('Esta pregunta está fuera de mi ámbito de conocimiento. '
              'Estoy especializado en economía e historia económica.')


def control_inicial(pregunta):
    """Devuelve tipo, estado y texto, o None. Nunca recupera ni llama a modelos.

    Solo reconoce mensajes completos o peticiones inequívocas. Una palabra ajena
    dentro de una pregunta económica no basta para rechazarla.
    """
    n=normalizar(pregunta)
    if re.fullmatch(r'(?:hola(?: buenas)?|buenos dias|buenas tardes|buenas noches|buenas|saludos|que tal)(?: como estas| que tal)?',n):
        return 'saludo','suficiente','¡Hola! ¿Qué te gustaría consultar sobre economía o historia económica?'
    if re.fullmatch(r'(?:muchas |muchisimas |mil )?gracias(?: por (?:tu ayuda|la ayuda|todo|la respuesta))?(?: adios| hasta luego)?|(?:perfecto|genial) gracias|muy amable',n):
        return 'agradecimiento','suficiente','¡De nada! Cuando quieras, podemos seguir explorando economía e historia económica.'
    if re.fullmatch(r'adios|hasta luego|hasta pronto|hasta manana|nos vemos|chao|chau|me despido',n):
        return 'despedida','suficiente','¡Hasta pronto! Aquí estaré para tu próxima consulta de historia económica.'
    if n in {'quien eres','que puedes hacer','para que sirves'}:
        return 'presentacion','suficiente',ESPECIALIDAD
    if n in {'ok','vale','de acuerdo','perfecto','entendido','si','no'}:
        return 'confirmacion','suficiente','De acuerdo. Dime qué tema, dato o comparación te interesa consultar.'
    if not n or n in {'ayuda','ayudame','puedes ayudarme','me puedes ayudar','necesito ayuda','explica','explicame','explicame eso','cuentame','cuentame algo','dime','datos','informacion','compara','comparar','que paso','que opinas','eso','esto','algo','mas','crisis','economia'}:
        return 'aclaracion','ambigua','¿Qué tema o acontecimiento quieres consultar? Si buscas un dato, indica el indicador, el país y el año o período.'
    # No es una lista cerrada de temas permitidos: las preguntas desconocidas pasan.
    economica=bool(re.search(r'\b(?:econom\w*|histor\w*|pib|inflacion|desempleo|deuda|fiscal\w*|monetar\w*|financier\w*|comerc\w*|crisis|recesion|salari\w*|empleo|industrial\w*|mercad\w*|reforma\w*|guerra\w*|inversion\w*|banco\w*|precio\w*|desarrollo)\b',n))
    # Intención, no nombres propios: identidad actual, autoría artística y
    # resultados deportivos. Una relación económica explícita tiene prioridad.
    # No se excluyen biografías históricas genéricas ("quién fue...").
    intencion_ajena=re.search(
        r'^(?:(?:hola|buenos dias|buenas tardes|por favor) )?'
        r'(?:(?:dime |puedes decirme )?(?:quien es\b|quien (?:escribio|compuso|canto|dirigio|protagonizo)\b)'
        r'|quien (?:gano|ganaron)\b.*\b(?:mundial|partido|liga|copa|torneo|campeonato)\b)',n)
    ajena=(not economica and intencion_ajena
           or re.search(r'^(?:cuentame|dime|hazme) un chiste\b|^(?:escribe|inventa) (?:un poema|una cancion|un cuento)\b',n)
           or (not economica and re.search(r'\b(?:que tiempo hace|va a llover|pronostico meteorologico|receta de cocina|como cocinar|dame una receta|me duele|tengo fiebre|que medicamento|escribe codigo|programa en python|quien gano el partido|resultado del partido|recomiendame una pelicula|cual es la capital de|cuanto mide|cuanto pesa|resuelve esta integral|deriva la funcion)\b',n)))
    if ajena:return 'fuera_ambito','fuera_ambito',FUERA_AMBITO
    return None

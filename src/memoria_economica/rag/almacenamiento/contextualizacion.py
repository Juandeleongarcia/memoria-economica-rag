"""Representación documental verificable: original, metadatos y búsqueda separados.

No usa LLM. No reescribe páginas canónicas ni inventa periodos o etiquetas.
Los padres son páginas con sección heredada solo de títulos observados.
"""
from collections import Counter
import hashlib
import re
from .estructura_documental import normalizar_busqueda

VERSION = 'contextual-5b-v2'


def identidad(*parts):
    return hashlib.sha256('\0'.join(map(str, parts)).encode()).hexdigest()


def margenes_repetidos(paginas):
    """Solo líneas idénticas en los márgenes de >=3 y >=60 % de páginas."""
    counts = Counter()
    for p in paginas:
        lines = [s.strip() for s in p['texto_limpio'].splitlines() if s.strip()]
        counts.update(set(lines[:1]+lines[-1:]))
    return {s for s, n in counts.items() if n >= max(3, len(paginas)*.6) and len(s) < 160}


def limpiar_busqueda(original, repetidos=(), vocabulario=()):
    """No altera la cita. Guion duro: unir solo si la palabra existe en la obra."""
    lines = [s for s in original.splitlines() if s.strip() not in repetidos]
    text = '\n'.join(lines).replace('\u00ad\n', '').replace('\u00ad', '')
    def unir(m):
        word = m[1]+m[2]
        return word if word.casefold() in vocabulario else m[0]
    text = re.sub(r'([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{2,})-\s*\n([a-záéíóúüñ]{2,})', unir, text)
    return normalizar_busqueda(text)


def _titulo(line):
    line = line.strip()
    if not 4 <= len(line) <= 150 or len(line.split()) > 22:
        return False
    # Una fila contable o entrada de índice con cifras al final no es una sección.
    if re.search(r'\b\d[\d,.]*\s*$', line) or re.search(r'\.{3,}|\t', line):
        return False
    return bool(re.match(r'^(?:chapter|cap[ií]tulo|section|secci[oó]n|\d{1,2}[.]\s)', line, re.I)
                or (line.isupper() and len(re.findall(r'[A-Za-zÁÉÍÓÚÑ]', line)) > 6))


def ventanas(texto, tokenizer, objetivo=240):
    """Párrafos y frases originales; respaldo acotado por tokens sin cortar palabras."""
    encoded = tokenizer.encode(texto, add_special_tokens=False)
    offsets = encoded.offsets
    start = 0
    while start < len(offsets):
        end = min(start+objetivo, len(offsets))
        a = offsets[start][0]
        if not texto[a:].strip():
            break
        b = offsets[end-1][1]
        if end < len(offsets):
            lo = offsets[min(end-1, start+int(objetivo*.6))][0]
            breaks = list(re.finditer(r'\n\s*\n|[.!?](?:\s|$)', texto[lo:b]))
            if breaks:
                b = lo+breaks[-1].end()
            else:
                # Retroceder hasta el límite de palabra, no al interior de un subtoken.
                while b > a and b < len(texto) and not texto[b].isspace():
                    b -= 1
        if b <= a:
            raise ValueError('Palabra mayor que el presupuesto: requiere revisión')
        yield a, b
        if end == len(offsets):
            break
        next_start = next((i for i in range(start+1, len(offsets)) if offsets[i][0] >= b), len(offsets))
        if next_start <= start:
            raise ValueError('Fragmentación sin progreso')
        start = next_start


def generar(paginas, documento, permiso, tokenizer):
    """JSONL jerárquico. Contexto editorial separado de menciones del pasaje."""
    repeated = margenes_repetidos(paginas)
    vocab = set(re.findall(r'\b[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{4,}\b',
                          '\n'.join(p['texto_limpio'] for p in paginas).casefold()))
    section = None
    previous_page = None
    def recortar(text, n):
        e = tokenizer.encode(text or '', add_special_tokens=False)
        return text[:e.offsets[n-1][1]] if len(e.ids) > n else (text or '')
    for p in paginas:
        # Una muestra con saltos no demuestra que continúe la misma sección.
        if previous_page is None or p['numero'] != previous_page+1:
            section = None
        previous_page = p['numero']
        raw = p['texto_limpio']
        parent = identidad(VERSION, documento['archivo_sha256'], documento['documento_id'], p['numero'], raw)
        headings = [(m.start(), m[0].strip()) for m in re.finditer(r'(?m)^.+$', raw)
                    if _titulo(m[0]) and m[0].strip() not in repeated]
        for ordinal, (a, b) in enumerate(ventanas(raw, tokenizer)):
            for position, title in headings:
                if position <= a:
                    section = title
            original = raw[a:b]
            search = limpiar_busqueda(original, repeated, vocab)
            if not search:
                continue
            years = sorted(set(re.findall(r'\b(?:18|19|20)\d{2}\b', search)))
            # Menciones literales, no periodos inferidos de publicación ni catálogo.
            terms = {'territorios': ['España', 'Spain', 'China', 'Japan', 'Japón', 'Europe', 'Europa',
                                     'United States', 'Estados Unidos', 'Germany', 'Alemania', 'France', 'Francia'],
                     'acontecimientos': ['Bretton Woods', 'Great Depression', 'Gran Depresión',
                                         'World War', 'Guerra Mundial', 'crisis', 'pandemia'],
                     'conceptos': ['inflación', 'inflation', 'unemployment', 'desempleo', 'comercio',
                                   'trade', 'inversión', 'investment', 'deuda', 'debt', 'petróleo', 'oil'],
                     'indicadores': ['GDP', 'PIB', 'CPI', 'IPC']}
            mentions = {k: [v for v in vs if re.search(r'(?<!\w)'+re.escape(v)+r'(?!\w)', search, re.I)]
                        for k, vs in terms.items()}
            kind = 'tabla_potencial' if sum(c.isdigit() for c in original)/max(1, len(original)) > .2 else 'narrativo'
            # No inflar embeddings con institución, licencia, URLs o etiquetas genéricas.
            header = recortar(documento['titulo'], 40)
            if section:
                header += '\n'+recortar(section, 28)
            embedding = 'passage: '+header+'\n'+search
            tokens = len(tokenizer.encode(embedding).ids)
            if tokens > 448:
                raise ValueError('Contexto excesivo: no truncar')
            yield {'version': VERSION, 'id': identidad(parent, a, b), 'parent_id': parent,
                   'documento_id': str(documento['documento_id']), 'ordinal': ordinal,
                   'pagina_inicio': p['numero'], 'pagina_fin': p['numero'],
                   'offset_inicio': a, 'offset_fin': b, 'texto_original': original,
                   'sha256_texto': identidad(original), 'texto_busqueda': search, 'entrada_e5': embedding,
                   'tokens': tokens, 'titulo': documento['titulo'], 'seccion': section,
                   'institucion': documento['institucion'], 'autor': documento['bibliografia'].get('autor'),
                   'idioma': documento['idioma'], 'fecha_publicacion': documento['fecha_publicacion'],
                   'anios_mencionados': years, 'periodo_historico_inferido': None, 'menciones': mentions,
                   'url': documento['url_original'], 'archivo_sha256': documento['archivo_sha256'],
                   'fuente_id': documento['fuente_id'], 'tipo': kind,
                   'extraccion': p['metodo_extraccion'],
                   'permisos': {k: permiso.get(k) for k in ('licencia', 'condicion', 'recuperacion_textual')} |
                               {'llm_local_extractos': permiso.get('llm_local_extractos', permiso.get('groq_extractos', False))},
                   'procedencia': 'Offsets del texto_limpio canónico de la página; original PDF intacto.',
                   'uso': 'Privado. Solo texto_original es citable; metadatos y entrada_e5 no son citas.'}

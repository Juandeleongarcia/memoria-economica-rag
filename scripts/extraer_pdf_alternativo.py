"""Extractor opcional pdfplumber/pdfminer, sin red. No carga SQLite ni genera índices.

Puede ejecutarse con el runtime documental de Codex, sin instalarlo en .venv.
Solo admite PDF locales del proyecto y salidas privadas data/processed/alternativo.
"""
import argparse
import hashlib
import json
from importlib.metadata import version
from pathlib import Path

import pdfplumber


def main():
    raiz=Path(__file__).resolve().parents[1]
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pdf',type=Path,required=True);p.add_argument('--id',required=True);a=p.parse_args()
    original=a.pdf.resolve()
    if not original.is_relative_to(raiz/'data/raw'):raise ValueError('Solo originales locales')
    sha=hashlib.sha256(original.read_bytes()).hexdigest()
    salida=(raiz/'data/processed/alternativo'/a.id/sha[:16]).resolve()
    if not salida.is_relative_to(raiz/'data/processed/alternativo'):raise ValueError('Ruta insegura')
    salida.mkdir(parents=True,exist_ok=True)
    with pdfplumber.open(original) as pdf:
        paginas=[{'pagina_pdf':n,'texto':pagina.extract_text() or ''} for n,pagina in enumerate(pdf.pages,start=1)]
    for pagina in paginas:pagina['caracteres']=len(pagina['texto'].strip())
    (salida/'completo.txt').write_text('\n\n'.join(f"[PÁGINA PDF {x['pagina_pdf']}]\n"+x['texto'] for x in paginas),encoding='utf-8',newline='\n')
    meta={'original_sha256':sha,'motor':'pdfplumber/pdfminer','versiones':{n:version(n) for n in ['pdfplumber','pdfminer.six']},'paginas':paginas}
    (salida/'paginas.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('Extracción alternativa completada:',len(paginas),'páginas; pendiente revisión de legibilidad.')


if __name__=='__main__':main()

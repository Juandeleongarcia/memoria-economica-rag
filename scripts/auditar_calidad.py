"""Verifica texto y similitud de los documentos locales, sin red ni modelos."""
import json
from memoria_economica.rag.ingesta.calidad import auditar_calidad

if __name__ == '__main__':
    informe=auditar_calidad()
    print(json.dumps({k:v for k,v in informe.items() if k!='documentos'},ensure_ascii=True,indent=2))

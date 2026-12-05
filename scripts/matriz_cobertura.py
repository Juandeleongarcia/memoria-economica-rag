"""Compara la matriz actual con la fase inicial de 85 recursos; sin red."""
from memoria_economica.rag.ingesta.matriz import generar

if __name__ == '__main__':
    r=generar()
    print('Documentos independientes iniciales:',r['inicial']['documentos_independientes'])
    print('Documentos independientes actuales:',r['actual']['documentos_independientes'])
    print('Matrices guardadas en docs/matriz_cobertura.json y docs/matriz_cobertura.md')

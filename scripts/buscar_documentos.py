"""Consulta documental local reproducible, sin Groq ni cálculos numéricos."""
import argparse
import json
import sys
from memoria_economica.rag.recuperacion.buscador import Recuperador,Filtros
from memoria_economica.rag.motor.contexto import Contexto


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('consulta')
    p.add_argument('--metodo',choices=['semantica','lexica','hibrida'],default='hibrida');p.add_argument('--top-k',type=int,default=5)
    p.add_argument('--idioma',action='append',default=[]);p.add_argument('--fuente',action='append',default=[])
    p.add_argument('--territorio',action='append',default=[]);p.add_argument('--tema',action='append',default=[])
    p.add_argument('--desde',type=int);p.add_argument('--hasta',type=int)
    a=p.parse_args();hay_filtro=any((a.idioma,a.fuente,a.territorio,a.tema,a.desde is not None,a.hasta is not None))
    filtros=Filtros(tuple(a.idioma),tuple(a.fuente),tuple(a.territorio),tuple(a.tema),a.desde,a.hasta) if hay_filtro else None
    with Recuperador() as r:
        resultado=r.buscar(a.consulta,a.metodo,a.top_k,filtros=filtros)
        contexto=Contexto(r)
        resultado['resultados']=[contexto.tarjeta_local(c,a.consulta) for c in resultado['resultados']]
        resultado['presentacion']='Bibliografía y, si está permitido, extracto literal privado. No se muestran fragmentos íntegros por defecto.'
    print(json.dumps(resultado,ensure_ascii=False,indent=2))


if __name__=='__main__':main()

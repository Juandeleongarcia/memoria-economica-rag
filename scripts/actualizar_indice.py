"""Generación local/reanudación E5 y publicación de un índice FAISS completo."""
import argparse
import json
from memoria_economica.rag.ingesta.adquisicion import RAIZ
from memoria_economica.rag.recuperacion.indice import actualizar,json_atomico


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reconstruir',action='store_true',help='Rehacer FAISS conservando los embeddings válidos')
    p.add_argument('--lote',type=int);p.add_argument('--hilos',type=int);args=p.parse_args()
    config=json.loads((RAIZ/'config/recuperacion.json').read_text(encoding='utf-8'))
    r=actualizar(lote=args.lote or config['lote_embeddings'],hilos=args.hilos or config['hilos_cpu'],reconstruir=args.reconstruir)
    json_atomico(RAIZ/'docs/ultima_actualizacion_indice.json',r)


if __name__=='__main__':main()

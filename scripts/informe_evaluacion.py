"""Recalcula juicios locales a partir de resultados guardados, sin gastar Groq."""
import argparse
from memoria_economica.evaluacion.metricas import informe
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--revision',default='baseline_v1');informe(p.parse_args().revision)

"""Prepara referencias locales sin LLM, sin descargar ni cambiar el corpus."""
import argparse
from memoria_economica.evaluacion.referencias import preparar
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--particion',choices=['desarrollo','final'],default='desarrollo');preparar(p.parse_args().particion)

"""Construcción complementaria: índice principal y observaciones no se escriben."""
import json
from memoria_economica.rag.recuperacion.modelo import ModeloE5
from memoria_economica.rag.recuperacion.explicativa import construir

if __name__=='__main__':print(json.dumps(construir(ModeloE5(hilos=8)),ensure_ascii=False,indent=2))

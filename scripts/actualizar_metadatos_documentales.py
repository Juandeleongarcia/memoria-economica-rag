"""Actualizar solo JSON/FTS auxiliar; no reconstruye SQLite ni FAISS."""
import json
from memoria_economica.rag.almacenamiento.metadatos_documentales import actualizar
from memoria_economica.evaluacion.referencias import RAIZ,guardar
if __name__=='__main__':
    result=actualizar();guardar(RAIZ/'docs/metadatos_documentales.json',result);print(json.dumps(result,ensure_ascii=False))

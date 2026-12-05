"""Verifica hashes locales y calcula cobertura real, sin solicitudes de red."""
import argparse
import json

from memoria_economica.rag.ingesta.cobertura import auditar


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revalidar", action="store_true", help="Releer todos los formatos y actualizar validaciones del manifiesto")
    args = parser.parse_args()
    informe = auditar(args.revalidar)
    print(json.dumps({k: v for k, v in informe.items() if k not in {"series", "eventos_con_documentos", "instituciones_con_descargas", "resumen_proveedores"}}, ensure_ascii=False, indent=2))

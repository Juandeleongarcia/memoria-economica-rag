"""Descarga real autorizada solo con --descargar; no es parte de la aplicación."""
import argparse
from pathlib import Path

from memoria_economica.rag.ingesta.adquisicion import RAIZ, ejecutar, validar_catalogo
import json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalogo", type=Path, default=RAIZ / "config/fuentes.json")
    parser.add_argument("--descargar", action="store_true", help="Autoriza solicitudes públicas y escritura local")
    parser.add_argument("--actualizar", action="store_true", help="Consulta otra versión sin borrar originales")
    parser.add_argument("--ids", nargs="+", help="Selección por identificadores; por defecto todo el catálogo")
    parser.add_argument("--lote", help="Seleccionar un lote curado del catálogo")
    parser.add_argument("--procesos", type=int, choices=(1,2,3), default=1)
    args = parser.parse_args()
    if not args.descargar:
        c = json.loads(args.catalogo.read_text(encoding="utf-8"))
        validar_catalogo(c)
        print(f"Catálogo válido: {len(c['fuentes'])} fuentes. No se ha accedido a la red.")
        return
    resultado = ejecutar(args.catalogo, set(args.ids) if args.ids else None, args.actualizar, args.procesos, args.lote)
    fallidas = [r for r in resultado["fuentes"] if r["estado"] != "descargada"]
    print(f"Manifiesto guardado; {len(fallidas)} fuentes pendientes. Consultar motivos y conservar evidencias.")


if __name__ == "__main__":
    main()

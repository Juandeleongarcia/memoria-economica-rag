import json
import time
import httpx
from pathlib import Path
from datetime import datetime, timezone

plan = Path("outputs/fase21/seleccion_adicional_fase21.json")
destino = Path("data/raw/wikipedia")
destino.mkdir(parents=True, exist_ok=True)

articulos = json.loads(
    plan.read_text(encoding="utf-8")
)["articulos"]

contacto = input("Correo de contacto: ").strip()
headers = {
    "User-Agent": f"MemoriaEconomicaUAX/1.0 ({contacto})"
}

correctos = 0
errores = []

with httpx.Client(headers=headers, timeout=60) as client:
    for i, articulo in enumerate(articulos, 1):
        idioma = articulo["idioma"]
        pid = articulo["pageid"]
        archivo = destino / f"{idioma}_{pid}.json"
        titulo = articulo["titulo"]

        if archivo.exists():
            correctos += 1
            continue

        try:
            r = client.get(
                f"https://{idioma}.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "pageids": pid,
                    "prop": "extracts|info|revisions|pageprops",
                    "explaintext": 1,
                    "exlimit": 1,
                    "inprop": "url",
                    "rvprop": "ids|timestamp",
                    "meta": "siteinfo",
                    "siprop": "rightsinfo",
                    "format": "json",
                    "formatversion": 2,
                    "maxlag": 5
                }
            )

            if r.status_code == 429:
                print("Limite temporal. Progreso conservado.")
                break

            r.raise_for_status()
            datos = r.json()

            if "error" in datos:
                raise RuntimeError(datos["error"])

            pagina = datos["query"]["pages"][0]
            texto = pagina.get("extract", "").strip()

            if "disambiguation" in pagina.get("pageprops", {}):
                raise ValueError("Pagina de desambiguacion")

            if len(texto) < 500:
                raise ValueError("Texto insuficiente")

            revision = pagina["revisions"][0]
            licencia = datos["query"]["rightsinfo"]

            registro = {
                "titulo": pagina["title"],
                "pageid": pid,
                "idioma": idioma,
                "fuente": "Wikipedia",
                "url": pagina["fullurl"],
                "revision_id": revision["revid"],
                "revision_fecha": revision["timestamp"],
                "url_revision": (
                    f"https://{idioma}.wikipedia.org/"
                    f"w/index.php?oldid={revision['revid']}"
                ),
                "licencia": licencia,
                "atribucion": "Colaboradores de Wikipedia",
                "fecha_descarga": datetime.now(
                    timezone.utc
                ).isoformat(),
                "temas": articulo["temas"],
                "texto": texto,
                "palabras": len(texto.split())
            }

            temporal = archivo.with_suffix(".tmp")
            temporal.write_text(
                json.dumps(registro, ensure_ascii=False, indent=2),
                encoding="utf-8"
            )
            temporal.replace(archivo)

            correctos += 1

            print(
                f"[{i}/{len(articulos)}] OK: {titulo} "
                f"({registro['palabras']} palabras)",
                flush=True
            )

        except Exception as e:
            errores.append({
                "articulo": titulo,
                "error": str(e)
            })
            print("ERROR:", titulo, str(e), flush=True)

        time.sleep(2)

Path("outputs/fase21/errores_descarga_adicional.json").write_text(
    json.dumps(errores, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("DESCARGA FINALIZADA")
print("Articulos guardados:", correctos)
print("Errores:", len(errores))
print("Carpeta:", destino)

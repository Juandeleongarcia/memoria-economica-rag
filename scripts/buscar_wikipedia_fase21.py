import json
import time
import httpx
from pathlib import Path
from urllib.parse import urlparse, parse_qs

origen = Path("outputs/fase21/seleccion_wikipedia.json")
destino = Path("outputs/fase21/candidatos_wikipedia.json")

temas = json.loads(origen.read_text(encoding="utf-8"))

resultados = (
    json.loads(destino.read_text(encoding="utf-8"))
    if destino.exists() else {}
)

contacto = input("Introduce tu correo de contacto: ").strip()

headers = {
    "User-Agent": f"MemoriaEconomicaUAX/1.0 ({contacto})"
}

with httpx.Client(headers=headers, timeout=30) as client:
    for i, tema in enumerate(temas, 1):
        clave = str(tema["id"])

        if clave in resultados:
            continue

        consulta = tema["acontecimiento"]
        sugerencia = tema.get("wikipedia", "")

        if sugerencia.startswith("http"):
            parametros = parse_qs(urlparse(sugerencia).query)
            consulta = parametros.get("search", [consulta])[0]

        try:
            r = client.get(
                "https://es.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": consulta,
                    "srnamespace": 0,
                    "srlimit": 3,
                    "format": "json"
                }
            )

            if r.status_code == 429:
                print("Limite de peticiones. Progreso guardado.")
                break

            r.raise_for_status()
            datos = r.json()

            if "error" in datos:
                raise RuntimeError(datos["error"])

            candidatos = []

            for articulo in datos["query"]["search"]:
                pid = articulo["pageid"]

                candidatos.append({
                    "titulo": articulo["title"],
                    "pageid": pid,
                    "url": f"https://es.wikipedia.org/?curid={pid}",
                    "palabras": articulo.get("wordcount", 0)
                })

            resultados[clave] = {
                "acontecimiento": tema["acontecimiento"],
                "clasificacion": tema["clasificacion"],
                "consulta": consulta,
                "candidatos": candidatos
            }

            destino.write_text(
                json.dumps(resultados, ensure_ascii=False, indent=2),
                encoding="utf-8"
            )

            print(
                f"[{i}/{len(temas)}] "
                f"{tema['acontecimiento']}: "
                f"{len(candidatos)} candidatos",
                flush=True
            )

        except Exception as e:
            print("ERROR:", consulta, str(e))

        time.sleep(2)

print("BUSQUEDA FINALIZADA")
print("Temas revisados:", len(resultados))
print("Articulos candidatos:", sum(
    len(r["candidatos"]) for r in resultados.values()
))
print("Archivo:", destino)

import json
import time
import httpx
from pathlib import Path

carpeta = Path("outputs/fase21")
pendientes = json.loads(
    (carpeta / "busquedas_adicionales.json")
    .read_text(encoding="utf-8")
)

destino = carpeta / "candidatos_adicionales.json"

resultados = (
    json.loads(destino.read_text(encoding="utf-8"))
    if destino.exists() else {}
)

descargados = {
    p.stem for p in Path("data/raw/wikipedia").glob("*.json")
}

contacto = input("Correo de contacto: ").strip()

headers = {
    "User-Agent": f"MemoriaEconomicaUAX/1.0 ({contacto})"
}

with httpx.Client(headers=headers, timeout=40) as client:
    for i, tema in enumerate(pendientes, 1):
        consulta = tema["busqueda"]

        for idioma in ["es", "en"]:
            clave = f"{tema['id']}:{consulta}:{idioma}"

            if clave in resultados:
                continue

            try:
                r = client.get(
                    f"https://{idioma}.wikipedia.org/w/api.php",
                    params={
                        "action": "query",
                        "list": "search",
                        "srsearch": consulta,
                        "srnamespace": 0,
                        "srlimit": 3,
                        "srprop": "wordcount|snippet",
                        "format": "json",
                        "maxlag": 5
                    }
                )

                if r.status_code == 429:
                    raise SystemExit(
                        "Limite temporal. Progreso guardado."
                    )

                r.raise_for_status()
                datos = r.json()

                if "error" in datos:
                    print("ERROR API:", datos["error"])
                    time.sleep(15)
                    continue

                candidatos = []

                for a in datos["query"]["search"]:
                    pid = a["pageid"]

                    candidatos.append({
                        "titulo": a["title"],
                        "pageid": pid,
                        "idioma": idioma,
                        "url": f"https://{idioma}.wikipedia.org/?curid={pid}",
                        "palabras": a.get("wordcount", 0),
                        "resumen": a.get("snippet", ""),
                        "ya_descargado": (
                            f"{idioma}_{pid}" in descargados
                        )
                    })

                resultados[clave] = {
                    "tema": tema,
                    "idioma": idioma,
                    "candidatos": candidatos
                }

                temporal = destino.with_suffix(".tmp")
                temporal.write_text(
                    json.dumps(
                        resultados,
                        ensure_ascii=False,
                        indent=2
                    ),
                    encoding="utf-8"
                )
                temporal.replace(destino)

                print(
                    f"[{i}/{len(pendientes)}] "
                    f"{idioma.upper()} | {consulta}: "
                    f"{len(candidatos)} candidatos",
                    flush=True
                )

            except Exception as e:
                print("ERROR:", consulta, str(e))

            time.sleep(2)

unicos = {
    (a["idioma"], a["pageid"])
    for r in resultados.values()
    for a in r["candidatos"]
    if not a["ya_descargado"]
}

print("\nBUSQUEDA COMPLEMENTARIA FINALIZADA")
print("Consultas completadas:", len(resultados), "/ 112")
print("Candidatos nuevos unicos:", len(unicos))
print("Archivo:", destino)

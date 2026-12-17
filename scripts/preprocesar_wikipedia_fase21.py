import json
import re
import hashlib
from pathlib import Path
from collections import Counter

origen = Path("data/raw/wikipedia")
destino = Path("outputs/fase21/preprocesado")
destino.mkdir(parents=True, exist_ok=True)

LONGITUD = 250
SOLAPAMIENTO = 40

excluir = {
    "referencias", "bibliografia", "bibliografía",
    "enlaces externos", "vease tambien", "véase también",
    "notas", "lecturas adicionales",
    "references", "bibliography", "external links",
    "see also", "further reading", "notes", "sources"
}

fragmentos = []
identificadores = set()
textos_vistos = set()
documentos = []
duplicados = 0

def secciones(texto):
    titulo = "Introduccion"
    partes = []

    for linea in texto.splitlines():
        linea = linea.strip()

        encabezado = re.match(
            r"^={2,6}\s*(.*?)\s*={2,6}$", linea
        )

        if encabezado:
            if partes:
                yield titulo, " ".join(partes)

            titulo = encabezado.group(1).strip()
            partes = []

            if titulo.casefold() in excluir:
                return

        elif linea:
            partes.append(linea)

    if partes:
        yield titulo, " ".join(partes)

for archivo in sorted(origen.glob("*.json")):
    d = json.loads(archivo.read_text(encoding="utf-8"))

    if not d.get("url_revision") or not d.get("licencia"):
        raise ValueError(f"Referencia incompleta: {archivo}")

    doc_id = f"wikipedia_{d['idioma']}_{d['pageid']}"
    cantidad = 0

    for seccion, texto in secciones(d["texto"]):
        texto = re.sub(r"\s+", " ", texto).strip()
        palabras = texto.split()

        if not palabras:
            continue

        for inicio in range(
            0, len(palabras), LONGITUD-SOLAPAMIENTO
        ):
            fin = min(inicio + LONGITUD, len(palabras))
            fragmento = " ".join(palabras[inicio:fin])

            huella_texto = hashlib.sha256(
                fragmento.casefold().encode("utf-8")
            ).hexdigest()

            if huella_texto in textos_vistos:
                duplicados += 1
            else:
                clave = (
                    f"{doc_id}|{d['revision_id']}|"
                    f"{seccion}|{inicio}|{huella_texto}"
                )

                fid = int.from_bytes(
                    hashlib.sha256(clave.encode()).digest()[:8],
                    "big"
                ) & ((1 << 63)-1)

                if fid in identificadores:
                    raise ValueError("Colision de identificadores")

                identificadores.add(fid)
                textos_vistos.add(huella_texto)

                entrada = (
                    f"Titulo: {d['titulo']}\n"
                    f"Seccion: {seccion}\n"
                    f"{fragmento}"
                )

                fragmentos.append({
                    "id": fid,
                    "documento_id": doc_id,
                    "titulo": d["titulo"],
                    "seccion": seccion,
                    "idioma": d["idioma"],
                    "texto": fragmento,
                    "entrada_qwen": entrada,
                    "temas": d.get("temas", []),
                    "palabras": len(fragmento.split()),
                    "referencia": {
                        "titulo": d["titulo"],
                        "fuente": "Wikipedia",
                        "url": d["url"],
                        "url_revision": d["url_revision"],
                        "revision_id": d["revision_id"],
                        "revision_fecha": d["revision_fecha"],
                        "licencia": d["licencia"],
                        "atribucion": d["atribucion"],
                        "seccion": seccion
                    }
                })

                cantidad += 1

            if fin == len(palabras):
                break

    documentos.append({
        "documento_id": doc_id,
        "titulo": d["titulo"],
        "idioma": d["idioma"],
        "fragmentos": cantidad,
        "licencia": d["licencia"],
        "url_revision": d["url_revision"]
    })

ruta = destino / "corpus_wikipedia.jsonl"
temporal = ruta.with_suffix(".tmp")

with temporal.open("w", encoding="utf-8") as f:
    for fila in fragmentos:
        f.write(json.dumps(fila, ensure_ascii=False) + "\n")

temporal.replace(ruta)

(destino / "documentos.json").write_text(
    json.dumps(documentos, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

resumen = {
    "documentos": len(documentos),
    "fragmentos": len(fragmentos),
    "duplicados_eliminados": duplicados,
    "dimensiones_previstas": 1024,
    "palabras_maximas": max(f["palabras"] for f in fragmentos),
    "idiomas": dict(Counter(f["idioma"] for f in fragmentos)),
    "sha256_corpus": hashlib.sha256(ruta.read_bytes()).hexdigest(),
    "estado": "preprocesado_no_vectorizado_no_activo"
}

(destino / "resumen.json").write_text(
    json.dumps(resumen, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("PREPROCESAMIENTO FINALIZADO")
print(json.dumps(resumen, ensure_ascii=False, indent=2))
print("Archivo:", ruta)
print("Indices originales intactos")

import argparse
import json
import hashlib
import sqlite3
import time
from pathlib import Path

import faiss
import numpy as np

from memoria_economica.rag.recuperacion.modelo_ollama import ModeloQwenEmbedding

parser = argparse.ArgumentParser()
parser.add_argument("--max-lotes", type=int, default=None)
args = parser.parse_args()

OUT = Path("outputs/fase21/preprocesado")
IDX = Path("indexes/qwen3_embedding06b/wikipedia_fase21")
IDX.mkdir(parents=True, exist_ok=True)

ruta = OUT / "corpus_wikipedia.jsonl"

resumen = json.loads(
    (OUT / "resumen.json").read_text(encoding="utf-8")
)

huella = hashlib.sha256(ruta.read_bytes()).hexdigest()

assert huella == resumen["sha256_corpus"], "Corpus modificado"

rows = [
    json.loads(l)
    for l in ruta.read_text(encoding="utf-8").splitlines()
    if l.strip()
]

ids = {r["id"] for r in rows}
assert len(ids) == len(rows)
assert len(rows) == resumen["fragmentos"]

for r in rows:
    assert r["entrada_qwen"].strip()
    assert r["referencia"]["url_revision"]
    assert "by-sa/4.0" in r["referencia"]["licencia"]["url"]

anterior = Path(
    "indexes/qwen3_embedding06b/experimental_fase18/corpus.faiss"
)

indice_anterior = faiss.read_index(str(anterior))
ids_anteriores = set(
    faiss.vector_to_array(indice_anterior.id_map).tolist()
)

assert not ids.intersection(ids_anteriores)
del indice_anterior

config = json.loads(
    Path("config/modelo_qwen_embedding_06b.json")
    .read_text(encoding="utf-8-sig")
)

model = ModeloQwenEmbedding(config=config)
model.comprobar()

conf = model.config
dim = conf["dimension"]

assert dim == 1024

cache = sqlite3.connect(IDX / "cache.sqlite3")

cache.execute("""
CREATE TABLE IF NOT EXISTS embeddings(
    clave TEXT PRIMARY KEY,
    vector BLOB NOT NULL,
    sha TEXT NOT NULL
)
""")

def clave(r):
    entrada = (
        conf["digest"] + "\0" +
        conf["protocolo"] + "\0" +
        r["entrada_qwen"]
    )
    return hashlib.sha256(entrada.encode()).hexdigest()

def validar(v):
    assert v.shape == (dim,)
    assert np.isfinite(v).all()
    assert np.isclose(np.linalg.norm(v), 1, atol=2e-5)

def guardar_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    tmp.replace(path)

try:
    pendientes = []
    claves_pendientes = set()
    guardados = set()

    for r in rows:
        k = clave(r)
        r["_key"] = k

        old = cache.execute(
            "SELECT vector, sha FROM embeddings WHERE clave=?",
            (k,)
        ).fetchone()

        if old:
            assert hashlib.sha256(old[0]).hexdigest() == old[1]
            validar(np.frombuffer(old[0], dtype="float32"))
            guardados.add(k)

        elif k not in claves_pendientes:
            pendientes.append(r)
            claves_pendientes.add(k)

    total = len({r["_key"] for r in rows})

    print("VECTORIZACION WIKIPEDIA")
    print("Fragmentos:", len(rows))
    print("Embeddings reutilizados:", len(guardados))
    print("Pendientes:", len(pendientes))
    print("Dimensiones:", dim, flush=True)

    for numero, inicio in enumerate(
        range(0, len(pendientes), 4)
    ):
        if args.max_lotes is not None:
            if numero >= args.max_lotes:
                break

        lote = pendientes[inicio:inicio+4]

        t = time.perf_counter()

        vectores = model.representar(
            [r["entrada_qwen"] for r in lote]
        )

        assert len(vectores) == len(lote)

        for r, v in zip(lote, vectores):
            v = np.asarray(v, dtype="float32")
            validar(v)

            data = v.tobytes()

            cache.execute(
                "INSERT INTO embeddings VALUES(?,?,?)",
                (
                    r["_key"],
                    data,
                    hashlib.sha256(data).hexdigest()
                )
            )

        cache.commit()
        guardados.update(r["_key"] for r in lote)

        segundos = time.perf_counter() - t

        print(
            f"Guardados {len(guardados)} / {total} "
            f"| ultimo lote: {segundos:.2f} s",
            flush=True
        )

    if len(guardados) != total:
        print("Checkpoint guardado. Proceso reanudable.")

    else:
        model.comprobar()

        assert hashlib.sha256(
            ruta.read_bytes()
        ).hexdigest() == huella

        index = faiss.IndexIDMap2(
            faiss.IndexFlatIP(dim)
        )

        for inicio in range(0, len(rows), 256):
            lote = rows[inicio:inicio+256]

            values = np.array([
                np.frombuffer(
                    cache.execute(
                        "SELECT vector FROM embeddings WHERE clave=?",
                        (r["_key"],)
                    ).fetchone()[0],
                    dtype="float32"
                )
                for r in lote
            ])

            index.add_with_ids(
                values,
                np.array(
                    [r["id"] for r in lote],
                    dtype="int64"
                )
            )

        target = IDX / "corpus.faiss"
        tmp = target.with_suffix(".tmp")

        faiss.write_index(index, str(tmp))

        verificado = faiss.read_index(str(tmp))

        assert verificado.ntotal == len(rows)
        assert verificado.d == dim
        assert set(
            faiss.vector_to_array(verificado.id_map).tolist()
        ) == ids

        tmp.replace(target)

        guardar_json(IDX / "corpus.json", {
            "modelo": conf,
            "vectores": len(rows),
            "dimension": dim,
            "documentos": len({
                r["documento_id"] for r in rows
            }),
            "sha256_corpus": huella,
            "sha256": hashlib.sha256(
                target.read_bytes()
            ).hexdigest(),
            "activo_produccion": False
        })

        print("VECTORIZACION FINALIZADA")
        print("Vectores:", index.ntotal)
        print("Dimensiones:", index.d)
        print("Indice:", target)
        print("Integridad: OK")
        print("Indices anteriores intactos")

finally:
    cache.close()
    model.cerrar()

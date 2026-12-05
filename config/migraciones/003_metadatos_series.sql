CREATE TABLE metadatos_series (
 serie_id INTEGER PRIMARY KEY REFERENCES series,
 metadatos_json TEXT NOT NULL CHECK(json_valid(metadatos_json))
) STRICT;
CREATE TABLE denominaciones_territorios (
 fuente_id TEXT NOT NULL REFERENCES fuentes,
 codigo_original TEXT NOT NULL,
 nombre_original TEXT NOT NULL,
 territorio_id TEXT NOT NULL REFERENCES territorios,
 PRIMARY KEY(fuente_id,codigo_original,nombre_original)
) STRICT;
PRAGMA user_version=3;

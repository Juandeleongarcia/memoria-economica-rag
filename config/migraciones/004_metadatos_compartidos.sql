-- Evita repetir bibliografías WID y cabeceras extensas por cada percentil/serie.
CREATE TABLE contenidos_metadatos (
 sha256 TEXT PRIMARY KEY CHECK(length(sha256)=64),
 contenido_json TEXT NOT NULL CHECK(json_valid(contenido_json))
) STRICT;
ALTER TABLE metadatos_series ADD COLUMN contenido_sha256 TEXT REFERENCES contenidos_metadatos;
PRAGMA user_version=4;

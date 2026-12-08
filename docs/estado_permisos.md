# Revisión individual de permisos — en curso

Punto de partida: 86be64e, 242 documentos procesados y 23 autorizados para contexto
remoto. Corpus, SQLite y FAISS se conservan. Se revisan avisos individuales y
fuentes oficiales; se separan inferencia remota, cita local y redistribución.

No se amplía autorización por disponibilidad pública, antigüedad o nombre de
institución. Se registran excepciones, límites y situaciones no resueltas. No se
emplean transformaciones para eludir restricciones ni otros modelos generativos.

Punto de control de implementación: registro v2 con 242 decisiones individuales,
106 concesiones para extractos remotos, 33 documentos adicionales con consulta
literal privada local y 103 con solo bibliografía. Cinco documentos están además
excluidos de recuperación textual por prohibición de almacenamiento o conflicto
con condiciones de caching. No se eliminan ni reconstruyen los originales/índices.

Control previo a SDK implementado: identidad/SHA, original vigente, literalidad,
atribución canónica, extensión conjunta y cuotas acumuladas persistentes para
obras con límite. Revocaciones comprobadas también en caché y reparación.
Tarjetas locales separadas de prompts e historial del modelo; API y terminal
permiten consultarlas sin que respalden la síntesis generada.

Comprobado en este punto: 99 pruebas anteriores y 20 nuevas pruebas de permisos
pasan por separado. Sin credenciales detectadas en 202 candidatos de publicación.
Pendientes: conteo de ventanas documentales, comparación real después de cambios,
documentación completa, regresión conjunta y verificación final de GitHub.

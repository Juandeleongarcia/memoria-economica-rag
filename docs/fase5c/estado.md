# Fase 5C — checkpoint de validación

Base 8a388fc. E5 Small, Qwen 3.5 4B y el índice de 79.537 vectores se conservan.
No se ha reconstruido ni ampliado el corpus ni modificado el frontend.

Implementados: cuota documental suave, selección por cobertura, búsquedas
comparativas acotadas, eliminación de consultas repetidas, ventanas literales y
compactación que reserva ambos episodios. Referencias y permisos no se relajan.
El experimento de reranking enriquecido se descarta: aumentaba el coste sin
mejorar las anclas anotadas. Se conserva la consulta original para el reranker.

129 pruebas dirigidas correctas, incluidas las de permisos y cálculos. Las dos
generaciones piloto detectaron una recomendación posterior mal situada y una
mezcla de entidades/fechas. Se conservan en outputs/fase5c/v1 y se incorporaron
regresiones y controles antes de las seis consultas restantes, en v2.

Límite global: ocho intentos generativos, registrados antes de llamar a Ollama en
outputs/fase5c/intentos_generativos.json. Las dos preguntas reservadas de desarrollo
Q0004/Q0068 no se utilizaron para ajustar las correcciones. No se usa el banco final.
La latencia piloto de 42–49 s no cumple 10–20 s; no se declara ese objetivo logrado.

Estado: validación reducida en curso. Resultados y extractos completos privados,
con checkpoints. Falta cerrar la inspección semántica, documentación y arranque local.

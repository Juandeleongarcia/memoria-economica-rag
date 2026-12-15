# Fase 5C — cierre con calidad histórica global pendiente

Base 8a388fc; checkpoint a6e4e0a sincronizado. Se conservan E5 Small, Qwen 3.5 4B,
79.537 vectores y su hash, SQLite, permisos y frontend. No se adquieren fuentes ni
modelos, ni se reconstruye el índice. Las cuatro eliminaciones ajenas no se incluyen.

Ocho generaciones reales, sin reintentos: dos pilotos v1 y seis ensayos v2. Estados
originales: cuatro parciales, una abstención y tres errores técnicos de referencias.
Los ensayos de generación ampliada no se adoptan: se restaura el contrato breve
previo y se añaden IDs enumerados y descarte seguro de referencias inválidas.
El enum final se comprueba con transporte simulado, sin un noveno intento real.

Se conservan selección por cobertura sin cuota documental dura, compactación que
reserva ambos episodios y controles de entidades/fechas, deícticos y recomendaciones.
Las revalidaciones sin LLM no sustituyen ni sobrescriben los resultados originales.
La métrica de anclas originales del muestreo no mejoró: 2/12 ranking16, 1/12 contexto.
No se declara resuelto el problema ni logrado 10–20 s.

131 pruebas dirigidas correctas en 4,392 s. PIB real español pandemia/recuperación:
ventana y fuente Eurostat explícitas, suficiente en 0,064 s y cero llamadas LLM.
Mundo/Europa/Asia: se muestra el mundo y se declara la comparación regional pendiente.
HTTP /, /api/salud y /api/openapi.json responden 200; motor preparado en localhost:8000.

Informe: informe.md. Métricas: resultados.json. Respuestas y fuentes completas:
outputs/fase5c/respuestas_completas.md, privado. Checkpoints y contador global de
ocho intentos en outputs/fase5c. No se usaron las 60 preguntas finales.
